import argparse
import csv
import json
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PAGES_DIR = REPO_ROOT / ".github" / "pages" / "src"
DEFAULT_OUTPUT = PAGES_DIR / "assets" / "performance-chart.svg"
PAGES_COMPONENT_TS = PAGES_DIR / "app" / "app.component.ts"
PAGES_EN_JSON = PAGES_DIR / "assets" / "i18n" / "en_US.json"
PAGES_PT_JSON = PAGES_DIR / "assets" / "i18n" / "pt_BR.json"

DEFAULT_METRICS = {
    "clients": 100,
    "requests": 5000,
    "failures": 0,
    "rps": 936.47,
    "min_ms": 4,
    "avg_ms": 68,
    "med_ms": 68,
    "p75_ms": 78,
    "p90_ms": 85,
    "p95_ms": 91,
    "p99_ms": 120,
    "max_ms": 260,
}


def _load_from_locust_csv(prefix: str) -> dict:
    """Parse Aggregated metrics from Locust's <prefix>_stats.csv."""
    stats_file = Path(f"{prefix}_stats.csv")
    with stats_file.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("Name") == "Aggregated":
                reqs = int(float(row["Request Count"]))
                fails = int(float(row["Failure Count"]))
                return {
                    "clients": 100,
                    "requests": reqs,
                    "failures": fails,
                    "rps": float(row["Requests/s"]),
                    "min_ms": round(float(row["Min Response Time"])),
                    "avg_ms": round(float(row["Average Response Time"])),
                    "med_ms": round(float(row["Median Response Time"])),
                    "p75_ms": round(float(row["75%"])),
                    "p90_ms": round(float(row["90%"])),
                    "p95_ms": round(float(row["95%"])),
                    "p99_ms": round(float(row["99%"])),
                    "max_ms": round(float(row["Max Response Time"])),
                }
    raise ValueError(f"No Aggregated row found in {stats_file}")


def render_svg(m: dict) -> str:
    """Render a crisp, self-contained SVG performance chart."""
    w, h = 920, 440
    success_rate = ((m["requests"] - m["failures"]) / m["requests"] * 100.0) if m["requests"] else 0.0

    bars = [
        ("Min", m["min_ms"], "#10b981"),
        ("p50 (Med)", m["med_ms"], "#3b82f6"),
        ("Avg", m["avg_ms"], "#3b82f6"),
        ("p75", m["p75_ms"], "#6366f1"),
        ("p90", m["p90_ms"], "#6366f1"),
        ("p95", m["p95_ms"], "#8b5cf6"),
        ("p99", m["p99_ms"], "#f59e0b"),
        ("Max", m["max_ms"], "#ef4444"),
    ]

    chart_x, chart_y = 72, 165
    chart_w, chart_h = 808, 215
    max_val = max(300, int(max(v for _, v, _ in bars) * 1.15))

    grid_lines = []
    for i in range(5):
        val = round(max_val * i / 4)
        y = chart_y + chart_h - (chart_h * i / 4)
        grid_lines.append(
            f'<line x1="{chart_x}" y1="{y:.1f}" x2="{chart_x + chart_w}" y2="{y:.1f}" '
            f'stroke="#e2e8f0" stroke-width="1" stroke-dasharray="4 4"/>'
            f'<text x="{chart_x - 10}" y="{y + 4:.1f}" text-anchor="end" '
            f'font-size="11" fill="#64748b">{val} ms</text>'
        )

    bar_elems = []
    slot_w = chart_w / len(bars)
    bar_w = 54
    for idx, (label, val, color) in enumerate(bars):
        bh = (val / max_val) * chart_h
        bx = chart_x + idx * slot_w + (slot_w - bar_w) / 2
        by = chart_y + chart_h - bh
        cx = bx + bar_w / 2
        bar_elems.append(
            f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w}" height="{bh:.1f}" '
            f'rx="6" fill="{color}" opacity="0.9"/>'
            f'<text x="{cx:.1f}" y="{by - 8:.1f}" text-anchor="middle" '
            f'font-size="12" font-weight="600" fill="#0f172a">{val} ms</text>'
            f'<text x="{cx:.1f}" y="{chart_y + chart_h + 22}" text-anchor="middle" '
            f'font-size="12" fill="#475569">{label}</text>'
        )

    cards = [
        ("Throughput", f"{m['rps']:.2f} req/s", "#2563eb"),
        ("Median / Avg", f"{m['med_ms']} ms / {m['avg_ms']} ms", "#0ea5e9"),
        ("p95 / p99 Latency", f"{m['p95_ms']} ms / {m['p99_ms']} ms", "#7c3aed"),
        ("Success Rate", f"{success_rate:.2f}% ({m['requests']:,})", "#059669"),
    ]
    card_elems = []
    card_w = 192
    gap = 16
    for idx, (title, value, accent) in enumerate(cards):
        cx = 52 + idx * (card_w + gap)
        card_elems.append(
            f'<rect x="{cx}" y="66" width="{card_w}" height="66" rx="10" '
            f'fill="#f8fafc" stroke="#e2e8f0" stroke-width="1"/>'
            f'<rect x="{cx}" y="66" width="4" height="66" rx="2" fill="{accent}"/>'
            f'<text x="{cx + 16}" y="90" font-size="11" font-weight="600" fill="#64748b">{title}</text>'
            f'<text x="{cx + 16}" y="116" font-size="17" font-weight="700" fill="#0f172a">{value}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="IPXA Load Test Performance Chart">
  <style>
    text {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }}
  </style>
  <rect width="{w}" height="{h}" rx="14" fill="#ffffff" stroke="#e2e8f0" stroke-width="1.5"/>
  <text x="52" y="34" font-size="18" font-weight="700" fill="#0f172a">IPXA API Load Test — GET /ipxa/api/ip/info/{{ip}}</text>
  <text x="52" y="53" font-size="12" fill="#64748b">{m['clients']} concurrent clients • {m['requests']:,} total requests • FireHOL Level 1 feed (PyTricia + Gunicorn CoW)</text>
  {''.join(card_elems)}
  {''.join(grid_lines)}
  <line x1="{chart_x}" y1="{chart_y + chart_h}" x2="{chart_x + chart_w}" y2="{chart_y + chart_h}" stroke="#cbd5e1" stroke-width="1.5"/>
  {''.join(bar_elems)}
  <text x="{w - 40}" y="{h - 14}" text-anchor="end" font-size="11" fill="#94a3b8">Generated from Locust benchmark</text>
</svg>
"""


def update_pages_metric_card(m: dict) -> None:
    """Update the Response Capacity quick metric card in .github/pages."""
    rps_label = f"{round(m['rps'])} req/s"
    err_pct = (m["failures"] / m["requests"] * 100.0) if m["requests"] else 0.0

    if PAGES_COMPONENT_TS.exists():
        ts_text = PAGES_COMPONENT_TS.read_text(encoding="utf-8")
        ts_updated = re.sub(
            r"(\{\s*labelKey:\s*'METRICS\.LATENCY\.LABEL',\s*value:\s*')[^']*(')",
            rf"\g<1>{rps_label}\g<2>",
            ts_text,
        )
        PAGES_COMPONENT_TS.write_text(ts_updated, encoding="utf-8")

    en_caption = f"{m['clients']} concurrent users in ~{m['avg_ms']}ms with {err_pct:.0f}% errors"
    pt_caption = f"{m['clients']} usuários simultâneos em ~{m['avg_ms']}ms ({err_pct:.0f}% falhas)"

    for path, caption in ((PAGES_EN_JSON, en_caption), (PAGES_PT_JSON, pt_caption)):
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            latency = data.get("METRICS", {}).get("LATENCY")
            if isinstance(latency, dict):
                latency["VALUE"] = rps_label
                latency["CAPTION"] = caption
                path.write_text(
                    json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8",
                )


def update_all_perf_assets(m: dict, out_path: Path = DEFAULT_OUTPUT) -> None:
    """Write the performance SVG chart and sync the .github/pages metric card."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_svg(m), encoding="utf-8")
    update_pages_metric_card(m)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate IPXA performance SVG chart.")
    parser.add_argument("--csv", help="Optional Locust CSV prefix (e.g. load_stats).")
    parser.add_argument("--out", default=str(DEFAULT_OUTPUT), help="Output SVG path.")
    args = parser.parse_args()

    metrics = _load_from_locust_csv(args.csv) if args.csv else DEFAULT_METRICS
    out_path = Path(args.out)
    update_all_perf_assets(metrics, out_path)
    print(f"Updated {out_path} and .github/pages metric card")


if __name__ == "__main__":
    main()
