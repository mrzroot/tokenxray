"""Transcript parsers and deterministic token estimator for AI coding agent logs."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

_NON_LATIN_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u4E00-\u9FFF\u3040-\u30FF]")
_CODE_FENCE_RE = re.compile(r"```[\s\S]*?```")


@dataclass
class TurnEvent:
    index: int
    role: str
    category: str
    text: str
    tokens: int
    estimated: bool
    tool_name: Optional[str] = None
    target_path: Optional[str] = None
    is_error: bool = False
    is_correction: bool = False
    raw_usage: Optional[Dict[str, Any]] = field(default=None)


def estimate_tokens(text: str) -> int:
    """Deterministic script-aware token estimate (Latin ~4 chars/tok, Persian/CJK ~1.8 chars/tok)."""
    if not text:
        return 0
    non_latin = len(_NON_LATIN_RE.findall(text))
    latin_or_other = max(0, len(text) - non_latin)
    est = (latin_or_other / 4.0) + (non_latin / 1.8)
    return max(1, int(round(est)))


def _flatten_content(content: Any) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: List[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                if "text" in item and isinstance(item["text"], str):
                    parts.append(item["text"])
                elif "content" in item:
                    parts.append(_flatten_content(item["content"]))
                elif "input" in item:
                    parts.append(json.dumps(item["input"], ensure_ascii=False))
                else:
                    parts.append(json.dumps(item, ensure_ascii=False))
        return "\n".join(p for p in parts if p)
    if isinstance(content, dict):
        if "text" in content and isinstance(content["text"], str):
            return content["text"]
        return json.dumps(content, ensure_ascii=False)
    return str(content)


def _extract_path(args: Any) -> Optional[str]:
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except ValueError:
            return None
    if not isinstance(args, dict):
        return None
    for key in ("file_path", "path", "target_file", "filename", "file"):
        val = args.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return None


def _looks_like_correction(text: str) -> bool:
    low = text.lower()
    markers = (
        "no, ", "wrong", "instead", "don't ", "do not ", "revert", "still broken",
        "didn't work", "failed", "try again", "اشتباه", "نشد", "عوض کن", "دوباره",
    )
    return any(m in low for m in markers)


def _classify_tool(name: str, is_output: bool) -> str:
    low = (name or "").lower()
    if any(k in low for k in ("read", "view", "cat", "open_file", "get_file")):
        return "file_reads" if is_output else "tool_schemas"
    return "tool_outputs" if is_output else "assistant_code"


def _parse_usage_tokens(usage: Any) -> Optional[int]:
    if not isinstance(usage, dict):
        return None
    for key in ("total_tokens", "totalTokens"):
        if isinstance(usage.get(key), int):
            return usage[key]
    inp = usage.get("input_tokens") or usage.get("prompt_tokens") or usage.get("promptTokenCount")
    out = usage.get("output_tokens") or usage.get("completion_tokens") or usage.get("candidatesTokenCount")
    if isinstance(inp, int) or isinstance(out, int):
        return int(inp or 0) + int(out or 0)
    return None


def _normalize_records(raw_records: List[Dict[str, Any]]) -> List[TurnEvent]:
    events: List[TurnEvent] = []
    tool_id_to_name: Dict[str, str] = {}
    tool_id_to_path: Dict[str, Optional[str]] = {}

    def push_event(
        role: str,
        category: str,
        text: str,
        tokens: Optional[int] = None,
        tool_name: Optional[str] = None,
        target_path: Optional[str] = None,
        is_error: bool = False,
        is_correction: bool = False,
        raw_usage: Optional[Dict[str, Any]] = None,
    ) -> None:
        estimated = tokens is None
        tok = tokens if tokens is not None else estimate_tokens(text)
        events.append(
            TurnEvent(
                index=len(events) + 1,
                role=role,
                category=category,
                text=text,
                tokens=tok,
                estimated=estimated,
                tool_name=tool_name,
                target_path=target_path,
                is_error=is_error,
                is_correction=is_correction,
                raw_usage=raw_usage,
            )
        )

    for rec in raw_records:
        # Handle tool schemas block if present
        if isinstance(rec.get("tools"), list) and rec.get("role") is None and rec.get("type") is None:
            schema_txt = json.dumps(rec["tools"], ensure_ascii=False)
            push_event("system", "tool_schemas", schema_txt)
            continue

        # Claude Code JSONL shape: {"type": "assistant"|"user"|"system", "message": {"role": ..., "content": [...], "usage": ...}}
        msg = rec.get("message") if isinstance(rec.get("message"), dict) else rec
        role = str(msg.get("role") or rec.get("type") or "user").lower()
        usage = msg.get("usage") or rec.get("usage") or rec.get("usageMetadata")
        content = msg.get("content") if "content" in msg else msg.get("parts") or msg.get("text") or ""

        # Tool schemas embedded on request/session
        if isinstance(rec.get("tools"), list):
            push_event("system", "tool_schemas", json.dumps(rec["tools"], ensure_ascii=False))

        # Structured blocks (Claude Code / Anthropic / Gemini parts)
        if isinstance(content, list):
            for block in content:
                if not isinstance(block, dict):
                    txt = str(block)
                    cat = "system" if role == "system" else ("user_prompts" if role == "user" else "assistant_prose")
                    push_event(role, cat, txt, is_correction=(role == "user" and _looks_like_correction(txt)))
                    continue

                btype = str(block.get("type") or "")
                if btype == "tool_use" or "functionCall" in block:
                    fc = block.get("functionCall") or block
                    tname = str(fc.get("name") or "tool")
                    tid = str(block.get("id") or tname)
                    targs = fc.get("input") or fc.get("args") or {}
                    tpath = _extract_path(targs)
                    tool_id_to_name[tid] = tname
                    tool_id_to_path[tid] = tpath
                    txt = f"{tname}({json.dumps(targs, ensure_ascii=False)})"
                    push_event("assistant", "assistant_code", txt, tool_name=tname, target_path=tpath)
                elif btype == "tool_result" or "functionResponse" in block:
                    fr = block.get("functionResponse") or block
                    tid = str(block.get("tool_use_id") or fr.get("name") or "")
                    tname = tool_id_to_name.get(tid) or str(fr.get("name") or "tool")
                    tpath = tool_id_to_path.get(tid)
                    out_txt = _flatten_content(block.get("content") if "content" in block else fr.get("response"))
                    is_err = bool(block.get("is_error")) or ("error:" in out_txt.lower() or "traceback" in out_txt.lower())
                    cat = _classify_tool(tname, is_output=True)
                    push_event("tool", cat, out_txt, tool_name=tname, target_path=tpath, is_error=is_err)
                else:
                    txt = _flatten_content(block)
                    if role == "system":
                        cat = "system"
                    elif role in ("assistant", "model"):
                        cat = "assistant_code" if _CODE_FENCE_RE.search(txt) else "assistant_prose"
                    else:
                        cat = "user_prompts"
                    push_event(
                        role,
                        cat,
                        txt,
                        is_correction=(role == "user" and _looks_like_correction(txt)),
                    )
            continue

        # OpenAI / Codex shape with tool_calls
        tool_calls = msg.get("tool_calls") or []
        txt = _flatten_content(content)
        if txt:
            if role == "system":
                cat = "system"
            elif role in ("tool", "function"):
                tid = str(msg.get("tool_call_id") or "")
                tname = str(msg.get("name") or tool_id_to_name.get(tid) or "tool")
                tpath = tool_id_to_path.get(tid)
                is_err = bool(msg.get("is_error")) or (
                    "error:" in txt.lower() or "exit code 1" in txt.lower() or "traceback" in txt.lower()
                )
                cat = _classify_tool(tname, is_output=True)
                push_event("tool", cat, txt, tool_name=tname, target_path=tpath, is_error=is_err)
                txt = ""
            elif role in ("assistant", "model"):
                cat = "assistant_code" if _CODE_FENCE_RE.search(txt) else "assistant_prose"
                tok = _parse_usage_tokens(usage)
                push_event(role, cat, txt, tokens=tok, raw_usage=usage)
                txt = ""
            else:
                cat = "user_prompts"
                push_event(role, cat, txt, is_correction=_looks_like_correction(txt))
                txt = ""

        for tc in tool_calls:
            if not isinstance(tc, dict):
                continue
            fn = tc.get("function") if isinstance(tc.get("function"), dict) else tc
            tname = str(fn.get("name") or "tool")
            tid = str(tc.get("id") or tname)
            targs = fn.get("arguments") or fn.get("input") or {}
            tpath = _extract_path(targs)
            tool_id_to_name[tid] = tname
            tool_id_to_path[tid] = tpath
            push_event(
                "assistant",
                "assistant_code",
                f"{tname}({targs if isinstance(targs, str) else json.dumps(targs, ensure_ascii=False)})",
                tool_name=tname,
                target_path=tpath,
            )

    return events


def load_transcript(path: str | Path) -> Dict[str, Any]:
    """Load Claude Code JSONL, OpenAI/Codex JSONL, Gemini CLI JSON, or generic JSONL transcript."""
    p = Path(path)
    text = p.read_text(encoding="utf-8-sig")
    raw_text = text.strip()
    if not raw_text:
        return {"format": "empty", "events": [], "skipped_lines": []}

    detected_format = "jsonl"
    records: List[Dict[str, Any]] = []

    if raw_text.startswith("{") or raw_text.startswith("["):
        try:
            parsed = json.loads(raw_text)
            if isinstance(parsed, dict):
                if "messages" in parsed and isinstance(parsed["messages"], list):
                    detected_format = "gemini_or_chat_json"
                    if isinstance(parsed.get("systemInstruction"), (str, dict)):
                        records.append({"role": "system", "content": _flatten_content(parsed["systemInstruction"])})
                    if isinstance(parsed.get("tools"), list):
                        records.append({"tools": parsed["tools"]})
                    records.extend(r for r in parsed["messages"] if isinstance(r, dict))
                elif "history" in parsed and isinstance(parsed["history"], list):
                    detected_format = "gemini_history_json"
                    records.extend(r for r in parsed["history"] if isinstance(r, dict))
                else:
                    records.append(parsed)
            elif isinstance(parsed, list):
                detected_format = "json_array"
                records.extend(r for r in parsed if isinstance(r, dict))
        except json.JSONDecodeError:
            records = []

    skipped_lines: List[int] = []
    if not records:
        for lineno, line in enumerate(text.splitlines(), 1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                skipped_lines.append(lineno)
                continue
            if isinstance(obj, dict):
                if "type" in obj and isinstance(obj.get("message"), dict):
                    detected_format = "claude_code_jsonl"
                elif "tool_calls" in obj:
                    detected_format = "openai_codex_jsonl"
                records.append(obj)

    events = _normalize_records(records)
    return {"format": detected_format, "events": events, "skipped_lines": skipped_lines}
