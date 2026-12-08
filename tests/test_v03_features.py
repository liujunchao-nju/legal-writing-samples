"""v0.3.0 新特性测试：法院样式 DOCX 文书装配、DOCX 要素+法条联合校验与 MCP Server。"""

from __future__ import annotations

import json
import zipfile

from lws import (
    assemble_document,
    assemble_to_docx,
    check_document,
    draft_schema,
    extract_docx_text,
    format_check,
)
from lws.cli import main as cli_main
from lws.mcp_server import handle_request


def test_draft_schema_and_court_docx_roundtrip(tmp_path):
    schema = draft_schema("complaint")
    assert schema["title"] == "民事起诉状"
    assert isinstance(schema["elements"], dict) and schema["elements"]

    out_docx = tmp_path / "complaint.docx"
    vars_payload = {
        "title": "民事起诉状",
        "recipient": "南京市栖霞区人民法院",
        "signer": "甲公司",
        "date": "2026年12月08日",
        "include_basis_appendix": True,
        "elements": {
            "party-plaintiff": "原告：甲公司，住所地南京市栖霞区。",
            "party-defendant": "被告：乙公司，住所地南京市鼓楼区。",
            "claims": ["判令被告支付货款 100 万元。", "本案诉讼费用由被告承担。"],
            "facts": "依据《民事诉讼法》第一百二十二条及《民法典》第五百七十七条，原告依约交货但被告逾期未付款。",
            "evidence": "1. 买卖合同；2. 送货签收单。",
        },
    }
    res = assemble_to_docx("complaint", vars_payload, out_docx)
    assert out_docx.exists()
    with zipfile.ZipFile(out_docx) as zf:
        assert "word/document.xml" in zf.namelist()
        xml = zf.read("word/document.xml").decode("utf-8")
        assert "仿宋" in xml
        assert "南京市栖霞区人民法院" in xml

    # 往返提取并校验
    extracted = extract_docx_text(out_docx)
    assert "民事起诉状" in extracted
    chk = check_document("complaint", extracted)
    assert "《民事诉讼法》第122条" in chk["cited_laws"]
    assert chk["unknown_laws"] == []


def test_check_document_flags_outdated_statute_number():
    text = "民事上诉状\n上诉人依据《民事诉讼法》第一百六十五条提起上诉。"
    chk = check_document("appeal", text)
    assert "《民事诉讼法》第165条" in chk["unknown_laws"]
    formatted = format_check(chk)
    assert "未登记法条提醒" in formatted
    assert "第165条" in formatted


def test_cli_draft_and_mcp(tmp_path):
    schema_path = tmp_path / "schema.json"
    assert cli_main(["draft", "--type", "lawyer-letter", "--schema", "--out", str(schema_path)]) == 0
    assert schema_path.exists()

    docx_path = tmp_path / "letter.docx"
    assert cli_main(["draft", "--type", "lawyer-letter", "--vars", str(schema_path), "--format", "docx", "--out", str(docx_path)]) == 0
    assert docx_path.exists()

    init = handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert init["result"]["serverInfo"]["name"] == "legal-writing-samples"
    called = handle_request({
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {"name": "lws_draft", "arguments": {"type": "complaint", "schema_only": True}},
    })
    assert called["result"]["isError"] is False
    data = json.loads(called["result"]["content"][0]["text"])
    assert data["title"] == "民事起诉状"
