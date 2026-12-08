"""零第三方依赖的 Model Context Protocol (MCP) Server（JSON-RPC 2.0 over stdio）。

启动方式：
    lws mcp
"""

from __future__ import annotations

import json
import sys
from typing import Any

from .assembler import assemble_document, draft_schema
from .documents import check_document, list_documents, load_document
from .laws import load_laws, look_up
from .report import render_outline, render_sample
from .samples import list_samples, load_sample

__all__ = ["TOOLS", "handle_request", "serve_stdio"]

PROTOCOL_VERSION = "2024-11-05"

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
        "description": "校验法律文书草稿的必备要素完整性，并自动核验正文引用的法律条号是否在现行白名单内。",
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
        "description": "查询经核验的诉讼法与实体法白名单条文原文（含 2023 修正民诉法最新条号）。",
        "inputSchema": {
            "type": "object",
            "properties": {"key": {"type": "string", "description": "可选法条键名，如 民事诉讼法第172条"}},
        },
    },
]


def _call_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    if name == "lws_list":
        return {
            "documents": [{"type": d["type"], "label": d["label"], "category": d.get("category", "")} for d in list_documents()],
            "samples": [{"slug": s["_slug"], "type": s["type"], "title": s.get("title", "")} for s in list_samples()],
        }
    if name == "lws_outline":
        return {"type": args["type"], "outline": render_outline(args["type"], args.get("party"))}
    if name == "lws_check":
        return check_document(args["type"], args["text"], party=args.get("party"))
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
        return {"laws": sorted(load_laws().keys())}
    raise KeyError(f"Unknown tool: {name}")


def handle_request(req: dict[str, Any]) -> dict[str, Any] | None:
    method = req.get("method", "")
    req_id = req.get("id")
    params = req.get("params") or {}

    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "legal-writing-samples", "version": "0.3.0"},
            },
        }
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        try:
            payload = _call_tool(params.get("name", ""), params.get("arguments") or {})
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False, indent=2)}],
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


def serve_stdio() -> int:
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as exc:
            sys.stdout.write(
                json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}}) + "\n"
            )
            sys.stdout.flush()
            continue
        resp = handle_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0
