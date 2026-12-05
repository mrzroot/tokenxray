<p align="center"><a href="https://mrzroot.github.io/showcase/tokenxray/"><picture><source media="(prefers-color-scheme: dark)" srcset=".github/assets/mrz-banner-dark.svg"><img src=".github/assets/mrz-banner-light.svg" alt="tokenxray (توکن‌اکس‌ری): Context-window profiler" width="100%"></picture></a></p>

<p align="center">
  <a href="https://github.com/mrzroot/tokenxray/releases"><img alt="Latest release" src="https://img.shields.io/github/v/release/mrzroot/tokenxray?style=flat-square"></a>
  <a href="LICENSE"><img alt="License" src="https://img.shields.io/github/license/mrzroot/tokenxray?style=flat-square"></a>
  <img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-3776ab?style=flat-square">
  <img alt="No dependencies" src="https://img.shields.io/badge/dependencies-none-brightgreen?style=flat-square">
  <a href="https://github.com/mrzroot/tokenxray/commits"><img alt="Last commit" src="https://img.shields.io/github/last-commit/mrzroot/tokenxray?style=flat-square"></a>
</p>

<p align="center"><a href="https://mrzroot.github.io/tokenxray/">Website</a> · <a href="README.fa.md">فارسی</a> · <a href="CHANGELOG.md">Changelog</a> · <a href="LICENSE">License</a></p>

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
