"""Read one or two eval result files and print a compact report.

Usage:
    uv run python evals/report.py evals/results/run_....json
    uv run python evals/report.py run_before.json run_after.json
    uv run python evals/report.py run.json --markdown evals/report.md
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path


def load_run(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return {"summary": {}, "results": data, "run_at": "", "model": ""}
    return data


def pct(part: int, total: int) -> str:
    return f"{(100.0 * part / total):.1f}%" if total else "n/a"


def status_counts(results: list[dict]) -> Counter:
    return Counter(r.get("status", "error") for r in results)


def group_stats(results: list[dict], key: str) -> dict[str, Counter]:
    out: dict[str, Counter] = defaultdict(Counter)
    for result in results:
        out[str(result.get(key) or "unknown")][result.get("status", "error")] += 1
    return dict(sorted(out.items()))


def tool_metrics(results: list[dict]) -> dict[str, dict[str, float]]:
    tp: Counter = Counter()
    fp: Counter = Counter()
    fn: Counter = Counter()

    for result in results:
        if result.get("status") not in ("pass", "fail"):
            continue
        expected = result.get("expected") or {}
        expected_calls = expected.get("tool_calls") or []
        acceptable = expected.get("acceptable_tool_sets") or []
        expected_names = {c.get("name") for c in expected_calls if c.get("name")}
        if acceptable:
            expected_names = {name for names in acceptable for name in names}
        actual_names = {
            c.get("name") for c in (result.get("actual") or []) if c.get("name")
        }

        for name in expected_names & actual_names:
            tp[name] += 1
        for name in actual_names - expected_names:
            fp[name] += 1
        for name in expected_names - actual_names:
            fn[name] += 1

    rows: dict[str, dict[str, float]] = {}
    for name in sorted(set(tp) | set(fp) | set(fn)):
        precision = tp[name] / (tp[name] + fp[name]) if tp[name] + fp[name] else 0.0
        recall = tp[name] / (tp[name] + fn[name]) if tp[name] + fn[name] else 0.0
        f1 = (
            2 * precision * recall / (precision + recall) if precision + recall else 0.0
        )
        rows[name] = {
            "tp": tp[name],
            "fp": fp[name],
            "fn": fn[name],
            "precision": precision,
            "recall": recall,
            "f1": f1,
        }
    return rows


def render(run: dict) -> str:
    results = run.get("results", [])
    counts = status_counts(results)
    total = len(results)
    lines = [
        f"Run: {run.get('run_at') or 'n/a'}",
        f"Model: {run.get('model') or (run.get('summary') or {}).get('model') or 'n/a'}",
        f"Cases: {total}",
        f"Pass: {counts['pass']}/{total} ({pct(counts['pass'], total)})",
        f"Fail: {counts['fail']}  Guardrail saved: {counts['guardrail_saved']}  Error: {counts['error']}",
        "",
        "By topic:",
    ]
    for topic, stats in group_stats(results, "topic").items():
        n = sum(stats.values())
        lines.append(
            f"  {topic:<22} {stats['pass']}/{n} ({pct(stats['pass'], n)}) "
            f"fail={stats['fail']} saved={stats['guardrail_saved']}"
        )

    lines += ["", "By tier:"]
    for tier, stats in group_stats(results, "tier").items():
        n = sum(stats.values())
        lines.append(f"  {tier:<22} {stats['pass']}/{n} ({pct(stats['pass'], n)})")

    lines += ["", "By language:"]
    for language, stats in group_stats(results, "language").items():
        n = sum(stats.values())
        lines.append(f"  {language:<22} {stats['pass']}/{n} ({pct(stats['pass'], n)})")

    metrics = tool_metrics(results)
    if metrics:
        lines += [
            "",
            "Tool metrics (expected vs actual):",
            f"  {'tool':<24} {'prec':>6} {'rec':>6} {'f1':>6} {'tp':>4} {'fp':>4} {'fn':>4}",
        ]
        for name, m in metrics.items():
            lines.append(
                f"  {name:<24} {m['precision']:>6.2f} {m['recall']:>6.2f} "
                f"{m['f1']:>6.2f} {int(m['tp']):>4} {int(m['fp']):>4} {int(m['fn']):>4}"
            )

    failures = [r for r in results if r.get("status") in ("fail", "error")]
    if failures:
        lines += ["", "Failures:"]
        for result in failures:
            expected = [
                c.get("name")
                for c in (result.get("expected") or {}).get("tool_calls", [])
            ]
            actual = [c.get("name") for c in (result.get("actual") or [])]
            lines.append(
                f"  {result.get('id'):<8} {result.get('status'):<6} "
                f"expected={expected} actual={actual}  {result.get('reason', '')}"
            )
            for mismatch in (result.get("mismatches") or [])[:4]:
                lines.append(f"      - {mismatch}")

    saved = [r for r in results if r.get("status") == "guardrail_saved"]
    if saved:
        lines += [
            "",
            "Guardrail saved (no tool call; production would drop free text):",
        ]
        for result in saved:
            lines.append(f"  {result.get('id')}  {result.get('reason', '')}")

    return "\n".join(lines)


def compare(before: dict, after: dict) -> str:
    b = status_counts(before.get("results", []))
    a = status_counts(after.get("results", []))
    b_total = sum(b.values())
    a_total = sum(a.values())
    b_rate = 100.0 * b["pass"] / b_total if b_total else 0.0
    a_rate = 100.0 * a["pass"] / a_total if a_total else 0.0
    return (
        f"Compare: {b['pass']}/{b_total} ({b_rate:.1f}%) -> "
        f"{a['pass']}/{a_total} ({a_rate:.1f}%)  delta={a_rate - b_rate:+.1f} pts"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", nargs="+", type=Path)
    parser.add_argument(
        "--markdown", type=Path, help="also write the report as markdown"
    )
    args = parser.parse_args()

    runs = [load_run(path) for path in args.results]
    text = "\n\n".join(render(run) for run in runs)
    if len(runs) == 2:
        text += "\n\n" + compare(runs[0], runs[1])

    print(text)
    if args.markdown:
        args.markdown.parent.mkdir(parents=True, exist_ok=True)
        args.markdown.write_text(text + "\n", encoding="utf-8")
        print(f"\nwrote {args.markdown}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
