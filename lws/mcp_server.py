"""零第三方依赖的 Model Context Protocol (MCP) Server（JSON-RPC 2.0 over stdio）。

启动方式：
    lws mcp

支持：UTF-8 Windows stdio、紧凑 JSON（节省 LLM Token）、Resources、Prompts、
JSON-RPC Batch 请求与基础参数校验。
"""

from __future__ import annotations

import json
import sys
from typing import Any

from .assembler import assemble_document, draft_schema
from .docio import check_filing_math
from .documents import check_document, list_documents
from .laws import load_laws, load_unified_laws, look_up
from .report import render_outline, render_sample
from .samples import list_samples, load_sample

__all__ = ["TOOLS", "RESOURCES", "PROMPTS", "handle_request", "serve_stdio"]

PROTOCOL_VERSION = "2024-11-05"
SUPPORTED_VERSIONS = ("2025-03-26", "2024-11-05")

TOOLS: list[dict[str, Any]] = [
    {
        "name": "lws_list",
        "description": "列出全部 15 类中文法律文书类型与 15 篇范文索引。",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "lws_outline",
        "description": "生成指定法律文书类型的写作大纲（支持按立场翻转提示）。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "type": {"type": "string", "description": "文书类型，如 complaint / defense / appeal / legal-opinion"},
                "party": {"type": "string", "description": "可选立场，如 原告 / 被告 / 上诉人 / 辩护人"},
            },
            "required": ["type"],
        },
    },
    {
        "name": "lws_check",
        "description": "校验法律文书草稿的必备要素完整性、现行法条白名单与金额分项加总一致性。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "type": {"type": "string", "description": "文书类型"},
                "text": {"type": "string", "description": "文书正文"},
                "party": {"type": "string"},
            },
            "required": ["type", "text"],
        },
    },
    {
        "name": "lws_draft",
        "description": "按文书要素模型与结构化变量自动装配完整法律文书，或获取指定文书的变量模板（schema_only=true）。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "type": {"type": "string", "description": "文书类型"},
                "variables": {"type": "object", "description": "填充变量字典"},
                "schema_only": {"type": "boolean", "default": False},
                "party": {"type": "string"},
            },
            "required": ["type"],
        },
    },
    {
        "name": "lws_show_sample",
        "description": "读取指定序号或标识的公开案例改写范文全文（含参照案号与裁判要点）。",
        "inputSchema": {
            "type": "object",
            "properties": {"sample": {"type": "string", "description": "范文序号或文件名，如 01 / 06"}},
            "required": ["sample"],
        },
    },
    {
        "name": "lws_lookup_law",
        "description": "查询经核验的诉讼法与实体法白名单条文原文（含 2023 修正民诉法最新条号与跨仓统一库）。",
        "inputSchema": {
            "type": "object",
            "properties": {"key": {"type": "string", "description": "可选法条键名，如 民事诉讼法第172条"}},
        },
    },
]

RESOURCES: list[dict[str, Any]] = [
    {"uri": "lws://documents", "name": "15类文书要素模型索引", "mimeType": "application/json"},
    {"uri": "lws://samples", "name": "15篇公开案例范文索引", "mimeType": "application/json"},
    {"uri": "lws://laws", "name": "统一核验法条白名单（106+条）", "mimeType": "application/json"},
]

PROMPTS: list[dict[str, Any]] = [
    {
        "name": "draft_filing",
        "description": "按法院排版与要素模型起草并校验中文法律文书",
        "arguments": [{"name": "type", "description": "文书类型", "required": False}],
    }
]


def _dump(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def _validate_required(tool_name: str, args: dict[str, Any]) -> None:
    if not isinstance(args, dict):
        raise ValueError("arguments must be an object")
    schema = next((t["inputSchema"] for t in TOOLS if t["name"] == tool_name), None)
    if schema:
        missing = [k for k in schema.get("required") or [] if k not in args]
        if missing:
            raise ValueError(f"Missing required argument(s) for {tool_name}: {', '.join(missing)}")


def _call_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    _validate_required(name, args)
    if name == "lws_list":
        return {
            "documents": [{"type": d["type"], "label": d["label"], "category": d.get("category", "")} for d in list_documents()],
            "samples": [{"slug": s["_slug"], "type": s["type"], "title": s.get("title", "")} for s in list_samples()],
        }
    if name == "lws_outline":
        return {"type": args["type"], "outline": render_outline(args["type"], args.get("party"))}
    if name == "lws_check":
        res = check_document(args["type"], args["text"], party=args.get("party"))
        res["math_check"] = check_filing_math(args["text"])
        return res
    if name == "lws_draft":
        if args.get("schema_only"):
            return draft_schema(args["type"])
        return assemble_document(args["type"], args.get("variables") or {}, party=args.get("party"))
    if name == "lws_show_sample":
        sample = load_sample(args["sample"])
        return {"slug": sample["_slug"], "content": render_sample(sample)}
    if name == "lws_lookup_law":
        if args.get("key"):
            return look_up(args["key"])
        return {"laws": sorted(load_laws().keys()), "unified_count": len(load_unified_laws())}
    raise KeyError(f"Unknown tool: {name}")


def _read_resource(uri: str) -> dict[str, Any]:
    if uri == "lws://documents":
        return {"documents": [{"type": d["type"], "label": d["label"]} for d in list_documents()]}
    if uri == "lws://samples":
        return {"samples": [{"slug": s["_slug"], "title": s.get("title", "")} for s in list_samples()]}
    if uri == "lws://laws":
        laws = load_unified_laws()
        return {"count": len(laws), "laws": laws}
    raise KeyError(f"Unknown resource URI: {uri}")


def handle_request(req: dict[str, Any] | list[dict[str, Any]]) -> dict[str, Any] | list[dict[str, Any]] | None:
    if isinstance(req, list):
        replies = [r for item in req if (r := handle_request(item)) is not None]
        return replies or None

    method = req.get("method", "")
    req_id = req.get("id")
    params = req.get("params") or {}

    if method == "notifications/initialized":
        return None
    if method == "initialize":
        client_ver = params.get("protocolVersion")
        ver = client_ver if client_ver in SUPPORTED_VERSIONS else PROTOCOL_VERSION
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": ver,
                "capabilities": {"tools": {}, "resources": {}, "prompts": {}},
                "serverInfo": {"name": "legal-writing-samples", "version": "0.4.0"},
            },
        }
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "resources/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"resources": RESOURCES}}
    if method == "resources/read":
        uri = params.get("uri", "")
        try:
            data = _read_resource(uri)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"contents": [{"uri": uri, "mimeType": "application/json", "text": _dump(data)}]},
            }
        except Exception as exc:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32002, "message": str(exc)}}
    if method == "prompts/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"prompts": PROMPTS}}
    if method == "prompts/get":
        name = params.get("name", "")
        args = params.get("arguments") or {}
        if name != "draft_filing":
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": f"Unknown prompt: {name}"}}
        doc_t = args.get("type") or "complaint"
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "description": "按法院排版与要素模型起草并校验中文法律文书",
                "messages": [
                    {
                        "role": "user",
                        "content": {
                            "type": "text",
                            "text": f"请先调用 lws_draft（type='{doc_t}', schema_only=true）获取变量模板，装配后用 lws_check 核验要素完整性、法条白名单与金额合计一致性。",
                        },
                    }
                ],
            },
        }
    if method == "tools/call":
        try:
            payload = _call_tool(params.get("name", ""), params.get("arguments") or {})
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": _dump(payload)}],
                    "isError": False,
                },
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"Error: {exc}"}],
                    "isError": True,
                },
            }
    if req_id is None:
        return None
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def _ensure_utf8_stdio() -> None:
    for stream in (sys.stdin, sys.stdout):
        reconf = getattr(stream, "reconfigure", None)
        if callable(reconf):
            try:
                reconf(encoding="utf-8", errors="replace")
            except Exception:
                pass


def serve_stdio() -> int:
    _ensure_utf8_stdio()
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as exc:
            sys.stdout.write(
                _dump({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}}) + "\n"
            )
            sys.stdout.flush()
            continue
        resp = handle_request(req)
        if resp is not None:
            sys.stdout.write(_dump(resp) + "\n")
            sys.stdout.flush()
    return 0
