"""零第三方依赖的 Word (.docx) 法律文书读写通道（法院排版级）。

1. ``extract_docx_text``: 从 ``.docx`` 提取正文段落与表格文本，供 ``lws check`` 直接校验；
2. ``write_court_docx``: 按《人民法院诉讼文书样式》规范生成标准 A4 排版 ``.docx`` 文书
   （含 ``styles.xml`` / ``fontTable.xml`` / ``settings.xml`` / ``footer1.xml`` 「第 X 页 共 Y 页」页码域、
   原生 ``**加粗**`` run 与 Markdown 表格 → Word ``<w:tbl>`` 渲染，适合要素式起诉状与证据清单）；
3. ``check_filing_math``: 轻量核验诉讼请求/赔偿金额分项与「合计/共计」加总一致性。
"""

from __future__ import annotations

import pathlib
import re
import zipfile
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

__all__ = ["DocxError", "extract_docx_text", "write_court_docx", "check_filing_math"]

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
W = "{%s}" % W_NS

_INLINE_BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
_ITEM_AMOUNT_RE = re.compile(r"(?:本金|利息|违约金|损失|货款|租金|工资|补偿金|费用)[^\d]{0,8}(\d+(?:,\d{3})*(?:\.\d+)?)\s*(万)?元")
_TOTAL_AMOUNT_RE = re.compile(r"(?:合计|共计|总计|总额)[^\d]{0,8}(\d+(?:,\d{3})*(?:\.\d+)?)\s*(万)?元")


class DocxError(RuntimeError):
    """DOCX 读写失败。"""


def extract_docx_text(path: str | pathlib.Path) -> str:
    """提取 .docx 正文与表格内的非空段落，按行拼接返回。"""
    src = pathlib.Path(path)
    with zipfile.ZipFile(src) as zf:
        if "word/document.xml" not in zf.namelist():
            raise DocxError(f"{src.name} 不是有效的 .docx 文件（缺少 word/document.xml）")
        root = ET.fromstring(zf.read("word/document.xml"))
    body = root.find(f"{W}body")
    if body is None:
        return ""
    lines: list[str] = []
    for p in body.iter(f"{W}p"):
        text = "".join(t.text or "" for t in p.iter(f"{W}t")).strip()
        if text:
            lines.append(text)
    return "\n".join(lines)


def _to_yuan(num_str: str, wan: str | None) -> float:
    val = float(num_str.replace(",", ""))
    return val * 10000.0 if wan else val


def check_filing_math(text: str) -> dict:
    """核验文书中常见金额分项与「合计/共计」是否一致（误差阈值 0.01 元）。"""
    items = [_to_yuan(m.group(1), m.group(2)) for m in _ITEM_AMOUNT_RE.finditer(text)]
    totals = [_to_yuan(m.group(1), m.group(2)) for m in _TOTAL_AMOUNT_RE.finditer(text)]
    if len(items) < 2 or not totals:
        return {"checked": False, "ok": True, "items_sum": round(sum(items), 2), "stated_total": totals[0] if totals else None, "note": "未检测到可比对的多项金额与合计"}
    s = round(sum(items), 2)
    stated = round(totals[0], 2)
    ok = abs(s - stated) <= 0.01
    return {
        "checked": True,
        "ok": ok,
        "items_sum": s,
        "stated_total": stated,
        "diff": round(stated - s, 2),
        "note": "分项与合计一致" if ok else f"金额不一致：分项合计 {s:.2f} 元，文书合计 {stated:.2f} 元",
    }


def _runs_xml(text: str, *, bold: bool = False, size_half_pt: int = 28) -> str:
    font = '<w:rFonts w:ascii="FangSong" w:eastAsia="仿宋" w:hAnsi="FangSong"/>'
    segments: list[tuple[str, bool]] = []
    pos = 0
    for m in _INLINE_BOLD_RE.finditer(text):
        if m.start() > pos:
            segments.append((text[pos : m.start()], bold))
        segments.append((m.group(1), True))
        pos = m.end()
    if pos < len(text) or not segments:
        segments.append((text[pos:], bold))
    out: list[str] = []
    for seg_txt, is_b in segments:
        b_tag = "<w:b/>" if is_b else ""
        rpr = f'<w:rPr>{font}{b_tag}<w:sz w:val="{size_half_pt}"/><w:szCs w:val="{size_half_pt}"/></w:rPr>'
        out.append(f'<w:r>{rpr}<w:t xml:space="preserve">{escape(seg_txt)}</w:t></w:r>')
    return "".join(out)


def _para_xml(text: str, *, align: str = "both", bold: bool = False, size_half_pt: int = 28, first_indent: int = 0) -> str:
    jc = f'<w:jc w:val="{align}"/>'
    ind = f'<w:ind w:firstLineChars="{first_indent}"/>' if first_indent else ""
    spacing = '<w:spacing w:line="360" w:lineRule="auto" w:after="120"/>'
    return f"<w:p><w:pPr>{jc}{ind}{spacing}</w:pPr>{_runs_xml(text, bold=bold, size_half_pt=size_half_pt)}</w:p>"


def _table_xml(rows: list[list[str]]) -> str:
    borders = (
        '<w:tblBorders>'
        '<w:top w:val="single" w:sz="6" w:color="333333"/>'
        '<w:left w:val="single" w:sz="6" w:color="333333"/>'
        '<w:bottom w:val="single" w:sz="6" w:color="333333"/>'
        '<w:right w:val="single" w:sz="6" w:color="333333"/>'
        '<w:insideH w:val="single" w:sz="4" w:color="666666"/>'
        '<w:insideV w:val="single" w:sz="4" w:color="666666"/>'
        '</w:tblBorders>'
    )
    tbl_pr = f'<w:tblPr><w:tblW w:w="8844" w:type="dxa"/>{borders}</w:tblPr>'
    tr_xml: list[str] = []
    for r_idx, cells in enumerate(rows):
        tc_xml = []
        for cell in cells:
            p = _para_xml(cell.strip(), align="left", bold=(r_idx == 0), size_half_pt=21)
            tc_xml.append(f"<w:tc><w:tcPr><w:tcMar><w:top w:w=\"60\" w:type=\"dxa\"/><w:bottom w:w=\"60\" w:type=\"dxa\"/><w:left w:w=\"100\" w:type=\"dxa\"/><w:right w:w=\"100\" w:type=\"dxa\"/></w:tcMar></w:tcPr>{p}</w:tc>")
        tr_xml.append(f"<w:tr>{''.join(tc_xml)}</w:tr>")
    return f"<w:tbl>{tbl_pr}{''.join(tr_xml)}</w:tbl>"


def _flush_table(blocks: list[str], table_buf: list[str]) -> None:
    if not table_buf:
        return
    rows: list[list[str]] = []
    for raw in table_buf:
        parts = [c.strip() for c in raw.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-+:?", p) for p in parts if p):
            continue
        rows.append(parts)
    if rows:
        blocks.append(_table_xml(rows))
    table_buf.clear()


def write_court_docx(title: str, markdown_body: str, out_path: str | pathlib.Path) -> pathlib.Path:
    """将文书 Markdown 内容排版输出为规范 A4 法院文书样式 `.docx`（含页码域、样式表与表格）。"""
    dst = pathlib.Path(out_path)
    dst.parent.mkdir(parents=True, exist_ok=True)

    blocks: list[str] = [_para_xml(title, align="center", bold=True, size_half_pt=40)]
    table_buf: list[str] = []

    for raw in markdown_body.splitlines():
        line = raw.strip()
        if line.startswith("|") and line.endswith("|"):
            table_buf.append(line)
            continue
        _flush_table(blocks, table_buf)

        if not line or line.startswith("# "):
            continue
        if line.startswith("## ") or line.startswith("### "):
            heading = line.lstrip("#").strip()
            blocks.append(_para_xml(heading, align="left", bold=True, size_half_pt=30))
        elif line.startswith(("具状人：", "申请人：", "答辩人：", "上诉人：", "辩护人：", "日期：", "律师事务所：")):
            blocks.append(_para_xml(line, align="right", bold=False, size_half_pt=28))
        elif line.startswith("此致"):
            blocks.append(_para_xml(line, align="left", bold=False, size_half_pt=28, first_indent=200))
        elif line.startswith(">"):
            blocks.append(_para_xml(line.lstrip(">").strip(), align="left", bold=False, size_half_pt=24))
        else:
            blocks.append(_para_xml(line, align="both", bold=False, size_half_pt=28, first_indent=200))
    _flush_table(blocks, table_buf)

    sect_pr = (
        '<w:sectPr>'
        '<w:footerReference w:type="default" r:id="rId2"/>'
        '<w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="2098" w:right="1474" w:bottom="1984" w:left="1588" w:header="851" w:footer="992" w:gutter="0"/>'
        '</w:sectPr>'
    )
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
        f'<w:document xmlns:w="{W_NS}" xmlns:r="{R_NS}"><w:body>{"".join(blocks)}{sect_pr}</w:body></w:document>'
    )
    footer_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
        f'<w:ftr xmlns:w="{W_NS}"><w:p><w:pPr><w:jc w:val="center"/></w:pPr>'
        '<w:r><w:rPr><w:sz w:val="20"/></w:rPr><w:t xml:space="preserve">第 </w:t></w:r>'
        '<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
        '<w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
        '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
        '<w:r><w:rPr><w:sz w:val="20"/></w:rPr><w:t>1</w:t></w:r>'
        '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
        '<w:r><w:rPr><w:sz w:val="20"/></w:rPr><w:t xml:space="preserve"> 页 共 </w:t></w:r>'
        '<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
        '<w:r><w:instrText xml:space="preserve"> NUMPAGES </w:instrText></w:r>'
        '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
        '<w:r><w:rPr><w:sz w:val="20"/></w:rPr><w:t>1</w:t></w:r>'
        '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
        '<w:r><w:rPr><w:sz w:val="20"/></w:rPr><w:t xml:space="preserve"> 页</w:t></w:r>'
        '</w:p></w:ftr>'
    )
    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
        f'<w:styles xmlns:w="{W_NS}">'
        '<w:docDefaults><w:rPrDefault><w:rPr>'
        '<w:rFonts w:ascii="FangSong" w:eastAsia="仿宋" w:hAnsi="FangSong"/>'
        '<w:sz w:val="28"/><w:szCs w:val="28"/>'
        '</w:rPr></w:rPrDefault></w:docDefaults>'
        '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
        '</w:styles>'
    )
    settings_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
        f'<w:settings xmlns:w="{W_NS}"><w:updateFields w:val="true"/></w:settings>'
    )
    font_table_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
        f'<w:fonts xmlns:w="{W_NS}"><w:font w:name="仿宋"/><w:font w:name="FangSong"/></w:fonts>'
    )
    ct_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
        '<Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>'
        '<Override PartName="/word/fontTable.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.fontTable+xml"/>'
        '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>'
        '</Types>'
    )
    rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        '</Relationships>'
    )
    doc_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>'
        '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>'
        '<Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/fontTable" Target="fontTable.xml"/>'
        '</Relationships>'
    )

    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", ct_xml)
        zf.writestr("_rels/.rels", rels_xml)
        zf.writestr("word/_rels/document.xml.rels", doc_rels_xml)
        zf.writestr("word/document.xml", doc_xml)
        zf.writestr("word/styles.xml", styles_xml)
        zf.writestr("word/settings.xml", settings_xml)
        zf.writestr("word/fontTable.xml", font_table_xml)
        zf.writestr("word/footer1.xml", footer_xml)
    return dst
