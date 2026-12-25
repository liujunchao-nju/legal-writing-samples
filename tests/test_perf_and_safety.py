"""性能、零依赖、法院排版级 DOCX（页码/表格/粗体）、金额加总核验与 MCP 回归测试。"""

from __future__ import annotations

import json
import time
import zipfile

from lws.docio import check_filing_math, extract_docx_text, write_court_docx
from lws.documents import list_documents
from lws.laws import load_laws, load_unified_laws
from lws.mcp_server import handle_request
from lws.samples import list_samples


def test_zero_dep_bundle_cache_and_unified_laws():
    assert len(load_laws()) == 47
    assert len(load_unified_laws()) >= 106
    assert len(list_documents()) == 15
    assert len(list_samples()) == 15
    t0 = time.perf_counter()
    for _ in range(50):
        list_samples()
    assert (time.perf_counter() - t0) * 1000 < 20


def test_court_docx_styles_footer_table_and_bold(tmp_path):
    out = tmp_path / "filing.docx"
    md = (
        "## 诉讼请求\n"
        "请求判令被告支付**本金 10000 元**。\n\n"
        "| 序号 | 证据名称 | 证明目的 |\n"
        "| --- | --- | --- |\n"
        "| 1 | 买卖合同 | 证明合同关系成立 |\n"
    )
    write_court_docx("民事起诉状", md, out)
    with zipfile.ZipFile(out) as zf:
        names = set(zf.namelist())
        assert {"word/styles.xml", "word/settings.xml", "word/fontTable.xml", "word/footer1.xml"} <= names
        doc = zf.read("word/document.xml").decode("utf-8")
        assert "<w:tbl>" in doc
        assert "<w:b/>" in doc
        ftr = zf.read("word/footer1.xml").decode("utf-8")
        assert "PAGE" in ftr and "NUMPAGES" in ftr
    extracted = extract_docx_text(out)
    assert "买卖合同" in extracted and "**" not in extracted


def test_check_filing_math():
    ok = check_filing_math("本金 10000 元，利息 500 元，合计 10500 元。")
    assert ok["checked"] is True and ok["ok"] is True
    bad = check_filing_math("本金 10000 元，利息 500 元，合计 12000 元。")
    assert bad["checked"] is True and bad["ok"] is False and bad["diff"] == 1500.0


def test_lws_mcp_resources_compact_json():
    init = handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}})
    assert init["result"]["protocolVersion"] == "2025-03-26"
    rr = handle_request({"jsonrpc": "2.0", "id": 2, "method": "resources/read", "params": {"uri": "lws://laws"}})
    txt = rr["result"]["contents"][0]["text"]
    assert "\n  " not in txt
    assert json.loads(txt)["count"] >= 106
