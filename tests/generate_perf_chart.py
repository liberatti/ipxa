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
README_MD = REPO_ROOT / "README.md"

DEFAULT_METRICS = {
    "clients": 100,
    "requests": 56295,
    "failures": 0,
    "rps": 1865.17,
    "min_ms": 2,
    "avg_ms": 48,
    "med_ms": 45,
    "p75_ms": 58,
    "p90_ms": 74,
    "p95_ms": 86,
    "p99_ms": 120,
    "max_ms": 293,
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
    """Render a crisp, self-contained horizontal bar SVG performance chart."""
    w, h = 920, 336
    success_rate = ((m["requests"] - m["failures"]) / m["requests"] * 100.0) if m["requests"] else 0.0

    rows = [
        ("Min", m["min_ms"], "Fastest (cached)", "#10b981"),
        ("Avg", m["avg_ms"], "Overall average", "#3b82f6"),
        ("p95", m["p95_ms"], "95% of requests under", "#8b5cf6"),
    ]

    max_val = max(100, int(max(v for _, v, _, _ in rows) * 1.15))
    track_x, track_w = 135, 585
    bar_h = 28
    start_y, row_gap = 166, 48

    row_elems = []
    for idx, (label, val, note, color) in enumerate(rows):
        y = start_y + idx * row_gap
        fill_w = max(8.0, (val / max_val) * track_w)
        text_y = y + 19
        row_elems.append(
            f'<text x="52" y="{text_y}" font-size="14" font-weight="700" fill="#0f172a">{label}</text>'
            f'<rect x="{track_x}" y="{y}" width="{track_w}" height="{bar_h}" rx="8" fill="#f1f5f9"/>'
            f'<rect x="{track_x}" y="{y}" width="{fill_w:.1f}" height="{bar_h}" rx="8" fill="{color}" opacity="0.9"/>'
            f'<text x="{track_x + track_w + 16}" y="{text_y}" font-size="14" font-weight="700" fill="#0f172a">{val} ms</text>'
            f'<text x="{track_x + track_w + 76}" y="{text_y}" font-size="12" fill="#64748b">{note}</text>'
        )

    cards = [
        ("Throughput", f"{m['rps']:.2f} req/s", "#2563eb"),
        ("Avg Latency", f"{m['avg_ms']} ms", "#0ea5e9"),
        ("p95 Latency", f"{m['p95_ms']} ms", "#7c3aed"),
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
  {''.join(row_elems)}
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


def update_readme_benchmark(m: dict) -> None:
    """Update the summary line in README.md's Performance & Load Benchmark section."""
    if not README_MD.exists():
        return
    success_rate = ((m["requests"] - m["failures"]) / m["requests"] * 100.0) if m["requests"] else 0.0
    summary = (
        f"Tested with **{m['clients']} simultaneous users** ({m['requests']:,} requests): "
        f"**{round(m['rps']):,} req/s** throughput, **{m['med_ms']} ms** typical response time, "
        f"and **{success_rate:.2f}%** success rate."
    )
    text = README_MD.read_text(encoding="utf-8")
    updated = re.sub(
        r"(<!-- PERF_SUMMARY_START -->\n).*?(\n<!-- PERF_SUMMARY_END -->)",
        rf"\g<1>{summary}\g<2>",
        text,
        flags=re.DOTALL,
    )
    if updated != text:
        README_MD.write_text(updated, encoding="utf-8")


def update_all_perf_assets(m: dict, out_path: Path = DEFAULT_OUTPUT) -> None:
    """Write the performance SVG chart and sync the .github/pages metric card and README."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_svg(m), encoding="utf-8")
    update_pages_metric_card(m)
    update_readme_benchmark(m)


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
