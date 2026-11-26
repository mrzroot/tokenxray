# tokenxray

> **Context-window profiler, waste analyzer, and context-rot detector for AI coding agent transcripts.**

[فارسی](README.fa.md) · [Interactive Profiler & Docs](https://mrzroot.github.io/tokenxray/)

Long AI coding sessions degrade silently before hitting the hard context limit: duplicate file reads, retry loops on failing commands, and huge lockfile/log dumps fill the window and trigger **context rot**.

`tokenxray` inspects Claude Code, Codex/OpenAI, Gemini CLI, and generic JSONL session transcripts completely offline, shows exactly where tokens went, pinpoints the turn where context rot begins, and emits actionable `.claudeignore`/`.cursorignore` compaction rules.

## Features

- **Zero runtime dependencies** (Python 3.9+ standard library only).
- **Multi-format parsing**: Claude Code JSONL, OpenAI/Codex JSONL, Gemini CLI JSON, and generic chat JSONL.
- **Transparent accounting**: uses exact `usage` fields when present and a script-aware heuristic (Latin + Persian/CJK) when absent, reporting `exact_events` vs `estimated_events`.
- **Waste detectors**:
  - Duplicate file reads (same path read repeatedly with no intervening edit)
  - Retry loops (3+ consecutive failing tool calls)
  - Bloated outputs (>15% of context window or >12k tokens in a single call)
- **Self-contained HTML flamebar & timeline** (`--html report.html`) plus `--json` for CI pipelines.

## Install

```bash
pip install .
# or run directly:
python -m tokenxray.cli --help
```

## Quick Start

```bash
# Profile a session against a 200k context window and emit an HTML report
tokenxray analyze session.jsonl --window 200000 --html report.html

# Emit JSON for automated dashboards
tokenxray analyze session.jsonl --json

# Generate ignore & compaction rules
tokenxray compact-rules session.jsonl
```

## Running Tests

```bash
python -m pytest
```

## License

[MIT](LICENSE)
