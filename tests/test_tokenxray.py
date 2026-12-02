import json
from pathlib import Path

from tokenxray.analyzer import analyze_transcript, generate_compact_rules
from tokenxray.cli import main
from tokenxray.parser import estimate_tokens, load_transcript


def test_persian_and_latin_token_estimation():
    en = estimate_tokens("hello world from python")
    fa = estimate_tokens("سلام دنیا از پایتون")
    assert en > 0
    assert fa >= en  # Persian characters pack fewer chars per token


def test_claude_code_jsonl_duplicate_reads_and_retry_loops(tmp_path: Path):
    log = tmp_path / "claude.jsonl"
    rows = [
        {"type": "system", "message": {"role": "system", "content": "Follow repository conventions."}},
        {
            "type": "assistant",
            "message": {
                "role": "assistant",
                "content": [
                    {"type": "tool_use", "id": "t1", "name": "read_file", "input": {"file_path": "src/app.py"}},
                ],
            },
        },
        {
            "type": "user",
            "message": {
                "role": "user",
                "content": [
                    {"type": "tool_result", "tool_use_id": "t1", "content": "x = 1\n" * 400},
                ],
            },
        },
        {
            "type": "assistant",
            "message": {
                "role": "assistant",
                "content": [
                    {"type": "tool_use", "id": "t2", "name": "read_file", "input": {"file_path": "src/app.py"}},
                ],
            },
        },
        {
            "type": "user",
            "message": {
                "role": "user",
                "content": [
                    {"type": "tool_result", "tool_use_id": "t2", "content": "x = 1\n" * 400},
                ],
            },
        },
        # 3 consecutive failing bash calls -> retry loop
        {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "tool_use", "id": "e1", "name": "bash", "input": {"cmd": "pytest"}}]}},
        {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "e1", "is_error": True, "content": "Error: test failed"}]}},
        {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "tool_use", "id": "e2", "name": "bash", "input": {"cmd": "pytest"}}]}},
        {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "e2", "is_error": True, "content": "Error: test failed"}]}},
        {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "tool_use", "id": "e3", "name": "bash", "input": {"cmd": "pytest"}}]}},
        {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "e3", "is_error": True, "content": "Error: test failed"}]}},
    ]
    log.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")

    report = analyze_transcript(str(log), window=3000)
    assert report["format"] == "claude_code_jsonl"
    assert len(report["waste"]["duplicate_reads"]) == 1
    assert report["waste"]["duplicate_reads"][0]["path"] == "src/app.py"
    assert len(report["waste"]["retry_loops"]) == 1
    assert report["waste"]["retry_loops"][0]["count"] == 3
    assert report["context_rot"]["status"] in ("warning", "severe")


def test_openai_codex_and_gemini_json_and_cli(tmp_path: Path, capsys):
    codex = tmp_path / "codex.jsonl"
    codex_rows = [
        {"role": "user", "content": "Inspect package-lock.json"},
        {"role": "assistant", "tool_calls": [{"id": "c1", "function": {"name": "read_file", "arguments": "{\"path\":\"package-lock.json\"}"}}]},
        {"role": "tool", "tool_call_id": "c1", "content": "{}\n" * 6000},
        {"role": "assistant", "content": "Done.\n```python\nprint('ok')\n```", "usage": {"prompt_tokens": 300, "completion_tokens": 50}},
    ]
    codex.write_text("\n".join(json.dumps(r) for r in codex_rows), encoding="utf-8")

    gemini = tmp_path / "gemini.json"
    gemini.write_text(
        json.dumps(
            {
                "systemInstruction": "You are concise.",
                "tools": [{"name": "search"}],
                "messages": [
                    {"role": "user", "parts": [{"text": "No, that failed, try again"}]},
                    {"role": "model", "parts": [{"text": "Retrying."}]},
                ],
            }
        ),
        encoding="utf-8",
    )

    assert load_transcript(gemini)["format"] == "gemini_or_chat_json"

    html_out = tmp_path / "report.html"
    assert main(["analyze", str(codex), "--window", "10000", "--json", "--html", str(html_out)]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["estimation"]["exact_events"] >= 1
    assert len(out["waste"]["bloated_outputs"]) >= 1
    assert html_out.exists() and "tokenxray" in html_out.read_text(encoding="utf-8")

    rules = generate_compact_rules(str(codex), window=10000)
    assert "package-lock.json" in rules["ignore_patterns"]
    assert main(["compact-rules", str(codex), "--json"]) == 0


def test_malformed_jsonl_line_is_skipped_and_reported(tmp_path: Path, capsys):
    log = tmp_path / "broken.jsonl"
    log.write_text(
        "\n".join(
            [
                json.dumps({"role": "user", "content": "Fix the build"}),
                '{"role": "assistant", "content": "trunc',
                json.dumps({"role": "assistant", "content": "Done."}),
            ]
        ),
        encoding="utf-8",
    )
    assert main(["analyze", str(log), "--json"]) == 0
    captured = capsys.readouterr()
    out = json.loads(captured.out)
    assert out["turns"] == 2 and out["skipped_lines"] == [2]
    assert "line 2" in captured.err
