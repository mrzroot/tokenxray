"""Token spend breakdown, waste detection, context-rot scoring, and compaction rules."""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, List

from .parser import TurnEvent, load_transcript

CATEGORIES = (
    "system",
    "tool_schemas",
    "file_reads",
    "tool_outputs",
    "assistant_code",
    "assistant_prose",
    "user_prompts",
)


def _is_write_tool(name: str | None) -> bool:
    low = (name or "").lower()
    return any(k in low for k in ("write", "edit", "patch", "replace", "create"))


def analyze_transcript(path: str, window: int = 200_000) -> Dict[str, Any]:
    loaded = load_transcript(path)
    events: List[TurnEvent] = loaded["events"]

    by_category: Dict[str, int] = {c: 0 for c in CATEGORIES}
    total_tokens = 0
    estimated_events = 0

    # Waste tracking
    reads_since_edit: Dict[str, List[TurnEvent]] = defaultdict(list)
    duplicate_reads: List[Dict[str, Any]] = []
    bloated_outputs: List[Dict[str, Any]] = []
    retry_loops: List[Dict[str, Any]] = []

    consecutive_errors: List[TurnEvent] = []
    timeline: List[Dict[str, Any]] = []

    rot_onset_index: int | None = None
    rot_score = 0

    for ev in events:
        total_tokens += ev.tokens
        if ev.estimated:
            estimated_events += 1
        by_category[ev.category] = by_category.get(ev.category, 0) + ev.tokens

        # Duplicate file read detection (read multiple times with no intervening edit)
        if ev.category == "file_reads" and ev.target_path:
            reads_since_edit[ev.target_path].append(ev)
        elif ev.target_path and _is_write_tool(ev.tool_name):
            reads_since_edit.pop(ev.target_path, None)

        # Bloated tool output (>15% of window OR >12,000 tokens in one call)
        if ev.category in ("tool_outputs", "file_reads") and (
            ev.tokens >= int(window * 0.15) or ev.tokens >= 12_000
        ):
            bloated_outputs.append(
                {
                    "turn": ev.index,
                    "tool": ev.tool_name or "tool",
                    "path": ev.target_path,
                    "tokens": ev.tokens,
                    "pct_window": round((ev.tokens / max(1, window)) * 100, 2),
                }
            )

        # Error retry loop detection (3+ consecutive failing tool calls)
        if ev.is_error:
            consecutive_errors.append(ev)
        elif ev.role == "tool" or ev.category == "user_prompts":
            if len(consecutive_errors) >= 3:
                retry_loops.append(
                    {
                        "start_turn": consecutive_errors[0].index,
                        "end_turn": consecutive_errors[-1].index,
                        "count": len(consecutive_errors),
                        "wasted_tokens": sum(e.tokens for e in consecutive_errors),
                        "tools": sorted({e.tool_name or "tool" for e in consecutive_errors}),
                    }
                )
            consecutive_errors = []

        utilization = total_tokens / max(1, window)
        if rot_onset_index is None and utilization >= 0.60 and (ev.is_error or ev.is_correction):
            rot_onset_index = ev.index

        timeline.append(
            {
                "turn": ev.index,
                "role": ev.role,
                "category": ev.category,
                "tokens": ev.tokens,
                "cumulative_tokens": total_tokens,
                "utilization_pct": round(utilization * 100, 2),
                "is_error": ev.is_error,
                "is_correction": ev.is_correction,
                "tool": ev.tool_name,
                "path": ev.target_path,
            }
        )

    if len(consecutive_errors) >= 3:
        retry_loops.append(
            {
                "start_turn": consecutive_errors[0].index,
                "end_turn": consecutive_errors[-1].index,
                "count": len(consecutive_errors),
                "wasted_tokens": sum(e.tokens for e in consecutive_errors),
                "tools": sorted({e.tool_name or "tool" for e in consecutive_errors}),
            }
        )

    for fpath, ev_list in sorted(reads_since_edit.items()):
        if len(ev_list) >= 2:
            wasted = sum(e.tokens for e in ev_list[1:])
            duplicate_reads.append(
                {
                    "path": fpath,
                    "read_count": len(ev_list),
                    "turns": [e.index for e in ev_list],
                    "wasted_tokens": wasted,
                }
            )

    wasted_tokens = (
        sum(d["wasted_tokens"] for d in duplicate_reads)
        + sum(r["wasted_tokens"] for r in retry_loops)
        + sum(int(b["tokens"] * 0.5) for b in bloated_outputs)
    )

    utilization_pct = round((total_tokens / max(1, window)) * 100, 2)
    late_errors = sum(
        1
        for t in timeline
        if t["utilization_pct"] >= 60.0 and (t["is_error"] or t["is_correction"])
    )
    rot_score = min(
        100,
        int(
            (max(0.0, utilization_pct - 50.0) * 0.9)
            + (len(retry_loops) * 22)
            + (len(duplicate_reads) * 10)
            + (late_errors * 7)
        ),
    )

    rot_status = "healthy"
    if rot_score >= 60 or utilization_pct >= 85:
        rot_status = "severe"
    elif rot_score >= 30 or utilization_pct >= 60:
        rot_status = "warning"

    return {
        "format": loaded["format"],
        "skipped_lines": loaded["skipped_lines"],
        "window": window,
        "turns": len(events),
        "total_tokens": total_tokens,
        "utilization_pct": utilization_pct,
        "estimation": {
            "exact_events": len(events) - estimated_events,
            "estimated_events": estimated_events,
        },
        "by_category": by_category,
        "waste": {
            "total_wasted_tokens": wasted_tokens,
            "duplicate_reads": duplicate_reads,
            "retry_loops": retry_loops,
            "bloated_outputs": bloated_outputs,
        },
        "context_rot": {
            "status": rot_status,
            "score": rot_score,
            "onset_turn": rot_onset_index,
        },
        "timeline": timeline,
    }


def generate_compact_rules(path: str, window: int = 200_000) -> Dict[str, Any]:
    report = analyze_transcript(path, window=window)
    ignore_suggestions: List[str] = []
    command_suggestions: List[str] = []
    workflow_suggestions: List[str] = []

    noisy_patterns = ("lock.json", "yarn.lock", "pnpm-lock", "dist/", "build/", "node_modules/", ".min.")
    for item in report["waste"]["bloated_outputs"]:
        p = item.get("path") or ""
        if p and any(pat in p for pat in noisy_patterns):
            ignore_suggestions.append(p)
        elif p:
            command_suggestions.append(
                f"Read targeted line ranges for `{p}` ({item['tokens']} tokens in turn {item['turn']})."
            )
        else:
            command_suggestions.append(
                f"Pipe or tail `{item['tool']}` output in turn {item['turn']} ({item['tokens']} tokens)."
            )

    for dup in report["waste"]["duplicate_reads"]:
        workflow_suggestions.append(
            f"Pin `{dup['path']}` into a short summary note instead of re-reading {dup['read_count']}x (~{dup['wasted_tokens']} wasted tokens)."
        )

    for loop in report["waste"]["retry_loops"]:
        workflow_suggestions.append(
            f"Break retry loop on {', '.join(loop['tools'])} (turns {loop['start_turn']}-{loop['end_turn']}, {loop['count']} failures) with `/compact` or a targeted check."
        )

    if report["utilization_pct"] >= 60:
        workflow_suggestions.append(
            f"Context reached {report['utilization_pct']}% of {window:,} tokens; trigger compaction before 60% to avoid context rot."
        )

    return {
        "ignore_patterns": sorted(set(ignore_suggestions)),
        "command_rules": command_suggestions,
        "workflow_rules": workflow_suggestions,
        "estimated_recoverable_tokens": report["waste"]["total_wasted_tokens"],
        "skipped_lines": report["skipped_lines"],
    }
