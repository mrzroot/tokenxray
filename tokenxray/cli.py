"""CLI entrypoint for tokenxray."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from . import __version__
from .analyzer import analyze_transcript, generate_compact_rules
from .html_report import render_html_report


def _format_analyze_text(report: dict) -> str:
    rot = report["context_rot"]
    waste = report["waste"]
    lines = [
        f"tokenxray v{__version__} · format={report['format']} · turns={report['turns']}",
        f"Total Tokens: {report['total_tokens']:,} / {report['window']:,} ({report['utilization_pct']}%)",
        f"Context Rot:  {rot['status'].upper()} (score={rot['score']}/100, onset_turn={rot['onset_turn'] or '-'})",
        f"Est. Waste:   {waste['total_wasted_tokens']:,} tokens",
        "",
        "Category Breakdown:",
    ]
    total = max(1, report["total_tokens"])
    for cat, val in report["by_category"].items():
        pct = (val / total) * 100
        lines.append(f"  {cat:<16} {val:>8,} ({pct:5.1f}%)")

    if waste["duplicate_reads"]:
        lines.append("\nDuplicate File Reads:")
        for d in waste["duplicate_reads"]:
            lines.append(f"  - {d['path']} read {d['read_count']}x (wasted ~{d['wasted_tokens']:,} tok)")
    if waste["retry_loops"]:
        lines.append("\nRetry Loops:")
        for r in waste["retry_loops"]:
            lines.append(
                f"  - turns {r['start_turn']}-{r['end_turn']} ({r['count']} consecutive errors, ~{r['wasted_tokens']:,} tok)"
            )
    if waste["bloated_outputs"]:
        lines.append("\nBloated Tool Outputs:")
        for b in waste["bloated_outputs"]:
            lines.append(f"  - turn {b['turn']} [{b['tool']}] {b['tokens']:,} tok ({b['pct_window']}% of window)")
    return "\n".join(lines) + "\n"


def _warn_skipped(lines: List[int]) -> None:
    if lines:
        sys.stderr.write(f"tokenxray: skipped malformed JSON at line {', '.join(map(str, lines))}\n")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tokenxray",
        description="Context-window profiler and context-rot detector for AI coding agent transcripts.",
    )
    parser.add_argument("-v", "--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_analyze = sub.add_parser("analyze", help="Analyze an agent session transcript (JSONL/JSON).")
    p_analyze.add_argument("path", help="Path to transcript file")
    p_analyze.add_argument("--window", type=int, default=200_000, help="Target context window size")
    p_analyze.add_argument("--json", action="store_true", help="Emit JSON output")
    p_analyze.add_argument("--html", help="Write self-contained HTML report to path")

    p_compact = sub.add_parser("compact-rules", help="Suggest ignore/pruning rules to reduce token waste.")
    p_compact.add_argument("path", help="Path to transcript file")
    p_compact.add_argument("--window", type=int, default=200_000, help="Target context window size")
    p_compact.add_argument("--json", action="store_true", help="Emit JSON output")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "analyze":
        report = analyze_transcript(args.path, window=args.window)
        _warn_skipped(report["skipped_lines"])
        if args.html:
            Path(args.html).write_text(render_html_report(report), encoding="utf-8")
        if args.json:
            sys.stdout.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        else:
            sys.stdout.write(_format_analyze_text(report))
        return 0

    if args.command == "compact-rules":
        rules = generate_compact_rules(args.path, window=args.window)
        _warn_skipped(rules["skipped_lines"])
        if args.json:
            sys.stdout.write(json.dumps(rules, ensure_ascii=False, indent=2) + "\n")
        else:
            sys.stdout.write(
                f"Estimated recoverable tokens: {rules['estimated_recoverable_tokens']:,}\n"
            )
            if rules["ignore_patterns"]:
                sys.stdout.write("\nAdd to .claudeignore / .cursorignore:\n")
                for pat in rules["ignore_patterns"]:
                    sys.stdout.write(f"  {pat}\n")
            if rules["command_rules"]:
                sys.stdout.write("\nCommand / Read Hygiene:\n")
                for r in rules["command_rules"]:
                    sys.stdout.write(f"  - {r}\n")
            if rules["workflow_rules"]:
                sys.stdout.write("\nWorkflow Advice:\n")
                for r in rules["workflow_rules"]:
                    sys.stdout.write(f"  - {r}\n")
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
