# Changelog

All notable changes to `tokenxray` are documented in this file.

## [1.0.0] - 2026-11-26

### Added
- Transcript parsers for Claude Code JSONL, OpenAI/Codex JSONL, Gemini CLI JSON, and generic chat JSONL.
- Script-aware token estimation (Latin + Persian/CJK) alongside exact `usage` token counts when present.
- Waste detectors: duplicate file reads without edits, 3+ consecutive error retry loops, and bloated tool outputs.
- Context-rot scoring (`healthy` / `warning` / `severe`) with rot onset turn detection.
- `tokenxray analyze` (`--window`, `--json`, `--html`) and `tokenxray compact-rules` (`--json`).
- Interactive bilingual (EN / فارسی) browser transcript profiler on GitHub Pages.
