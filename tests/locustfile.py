import ipaddress
import itertools
import json
import os
import sys
import threading
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import gevent
import requests
from locust import FastHttpUser, constant, events, task
from locust.exception import StopUser
from locust.runners import WorkerRunner

from tests.generate_perf_chart import update_all_perf_assets
DEFAULT_FEED_CONFIG = REPO_ROOT / "config" / "feed-firehol_level1-network.json"

FEED_CONFIG_PATH = Path(os.environ.get("IPXA_FEED_CONFIG", str(DEFAULT_FEED_CONFIG)))
API_KEY = os.environ.get("IPXA_API_KEY", "dev_api_key")
APP_CONTEXT = os.environ.get("IPXA_APP_CONTEXT", "/ipxa").rstrip("/")
REQUESTS_PER_CLIENT = int(os.environ.get("IPXA_LOAD_REQUESTS_PER_CLIENT", "0"))
BLOCK_THRESHOLD = int(os.environ.get("IPXA_BLOCK_THRESHOLD", "1"))
UPDATE_PERF_ASSETS = os.environ.get("IPXA_UPDATE_PERF_ASSETS", "true").lower() == "true"

_feed_ips: list[str] = []
_feed_lock = threading.Lock()
_user_counter = itertools.count()
_stats_lock = threading.Lock()
_custom_stats = {
    "ok": 0,
    "blocked": 0,
    "finished_users": 0,
    "cache": Counter(),
    "statuses": Counter(),
}


def _load_feed_ips(config_path: Path, timeout: float = 30.0) -> tuple[str, list[str]]:
    """Download the feed defined in config_path and extract unique IP addresses."""
    feed_cfg = json.loads(config_path.read_text(encoding="utf-8"))
    source_url = feed_cfg["source"]

    resp = requests.get(source_url, timeout=timeout)
    resp.raise_for_status()

    seen: set[str] = set()
    ips: list[str] = []
    for raw_line in resp.text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith(("#", ";")):
            continue
        token = line.split()[0]
        try:
            network = ipaddress.ip_network(token, strict=False)
        except ValueError:
            continue
        ip_str = str(network.network_address)
        if ip_str not in seen:
            seen.add(ip_str)
            ips.append(ip_str)

    return source_url, ips


def _extract_risk_score(response) -> int | None:
    """Extract risk_score from response header or JSON payload."""
    header_val = response.headers.get("x-risk-score")
    if header_val is not None:
        try:
            return int(header_val)
        except ValueError:
            pass
    try:
        return int(json.loads(response.text)["security"]["risk_score"])
    except (ValueError, KeyError, TypeError):
        return None


def _ensure_feed_loaded() -> None:
    """Load feed IPs once per process (supports both single and --processes mode)."""
    global _feed_ips
    if _feed_ips:
        return
    with _feed_lock:
        if _feed_ips:
            return
        source_url, ips = _load_feed_ips(FEED_CONFIG_PATH)
        if not ips:
            raise RuntimeError(f"No valid IP/CIDR entries parsed from {source_url}")
        _feed_ips = ips
        print(f"[IPXA Load] Loaded {len(_feed_ips)} unique IPs from {source_url}")


@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """Reset custom counters and preload feed IPs before the test starts."""
    global _user_counter
    _ensure_feed_loaded()
    _user_counter = itertools.count()
    with _stats_lock:
        _custom_stats["ok"] = 0
        _custom_stats["blocked"] = 0
        _custom_stats["finished_users"] = 0
        _custom_stats["cache"].clear()
        _custom_stats["statuses"].clear()


@events.report_to_master.add_listener
def on_report_to_master(client_id, data):
    """Send worker custom metrics delta to master and reset local counters."""
    with _stats_lock:
        data["ipxa_custom"] = {
            "ok": _custom_stats["ok"],
            "blocked": _custom_stats["blocked"],
            "cache": dict(_custom_stats["cache"]),
            "statuses": dict(_custom_stats["statuses"]),
        }
        _custom_stats["ok"] = 0
        _custom_stats["blocked"] = 0
        _custom_stats["cache"].clear()
        _custom_stats["statuses"].clear()


@events.worker_report.add_listener
def on_worker_report(client_id, data):
    """Aggregate worker custom metrics into master counters."""
    payload = data.get("ipxa_custom")
    if not payload:
        return
    with _stats_lock:
        _custom_stats["ok"] += payload["ok"]
        _custom_stats["blocked"] += payload["blocked"]
        _custom_stats["cache"].update(payload["cache"])
        _custom_stats["statuses"].update(payload["statuses"])


@events.quitting.add_listener
def on_quitting(environment, **kwargs):
    """Print final aggregated custom metrics and update perf assets after all workers stop."""
    if isinstance(environment.runner, WorkerRunner):
        return
    with _stats_lock:
        ok = _custom_stats["ok"]
        blocked = _custom_stats["blocked"]
        cache_counts = dict(_custom_stats["cache"])
        status_counts = dict(_custom_stats["statuses"])

    total = sum(status_counts.values())
    block_rate = (blocked / ok * 100.0) if ok else 0.0
    cache_hits = cache_counts.get("hit", 0)
    cache_hit_rate = (cache_hits / ok * 100.0) if ok else 0.0

    print(
        "\n--- IPXA Custom Metrics ---\n"
        f"Total responses: {total} | Status codes: {status_counts}\n"
        f"Block rate (risk_score >= {BLOCK_THRESHOLD}): {block_rate:.2f}% ({blocked}/{ok})\n"
        f"Cache: {cache_counts} | Cache hit rate: {cache_hit_rate:.2f}%"
    )

    total_stats = environment.stats.total
    if UPDATE_PERF_ASSETS and total_stats.num_requests > 0:
        clients = (
            getattr(environment.parsed_options, "num_users", None)
            or getattr(environment.runner, "target_user_count", None)
            or 100
        )
        metrics = {
            "clients": clients,
            "requests": total_stats.num_requests,
            "failures": total_stats.num_failures,
            "rps": total_stats.total_rps,
            "min_ms": round(total_stats.min_response_time or 0),
            "avg_ms": round(total_stats.avg_response_time or 0),
            "med_ms": round(total_stats.median_response_time or 0),
            "p75_ms": round(total_stats.get_response_time_percentile(0.75) or 0),
            "p90_ms": round(total_stats.get_response_time_percentile(0.90) or 0),
            "p95_ms": round(total_stats.get_response_time_percentile(0.95) or 0),
            "p99_ms": round(total_stats.get_response_time_percentile(0.99) or 0),
            "max_ms": round(total_stats.max_response_time or 0),
        }
        update_all_perf_assets(metrics)
        print("[IPXA Load] Updated .github/pages/src/assets/performance-chart.svg and metric card.")


class IpxaApiUser(FastHttpUser):
    """Simulated client querying /api/ip/info/<ip> with x-api-key."""

    host = os.environ.get("IPXA_HOST", "http://localhost:5000")
    wait_time = constant(0)

    def on_start(self):
        _ensure_feed_loaded()
        user_idx = next(_user_counter)
        num_users = max(1, getattr(self.environment.runner, "target_user_count", 100))
        shard = _feed_ips[user_idx % num_users :: num_users] or [
            _feed_ips[user_idx % len(_feed_ips)]
        ]
        self._ip_cycle = itertools.cycle(shard)
        self._sent = 0
        self._headers = {
            "Accept": "application/json",
            "x-api-key": API_KEY,
        }

    @task
    def get_ip_info(self):
        if REQUESTS_PER_CLIENT > 0 and self._sent >= REQUESTS_PER_CLIENT:
            with _stats_lock:
                _custom_stats["finished_users"] += 1
                finished = _custom_stats["finished_users"]
            target = getattr(self.environment.runner, "target_user_count", 0)
            if target and finished >= target:
                gevent.spawn(self.environment.runner.quit)
            raise StopUser()

        ip = next(self._ip_cycle)
        self._sent += 1
        path = f"{APP_CONTEXT}/api/ip/info/{ip}"

        with self.client.get(
            path,
            headers=self._headers,
            name=f"{APP_CONTEXT}/api/ip/info/[ip]",
            catch_response=True,
        ) as resp:
            status = resp.status_code
            if status == 200:
                resp.success()
                risk_score = _extract_risk_score(resp)
                cache_status = (resp.headers.get("x-cache") or "unknown").lower()
                with _stats_lock:
                    _custom_stats["statuses"][status] += 1
                    _custom_stats["ok"] += 1
                    if risk_score is not None and risk_score >= BLOCK_THRESHOLD:
                        _custom_stats["blocked"] += 1
                    _custom_stats["cache"][cache_status] += 1
            else:
                resp.failure(f"HTTP {status}")
                with _stats_lock:
                    _custom_stats["statuses"][status] += 1
