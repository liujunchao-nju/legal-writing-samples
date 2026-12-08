"""零第三方依赖的 Word (.docx) 法律文书读写通道。

1. `extract_docx_text`: 从 `.docx` 提取正文段落与表格文本，供 `lws check` 直接校验；
2. `write_court_docx`: 按《人民法院诉讼文书样式》规范生成标准 A4 排版 `.docx` 文书
   （标题居中加粗、正文首行缩进两字符、1.5 倍行距、落款右对齐），无需安装 python-docx 或 Word。
"""

from __future__ import annotations

import pathlib
import zipfile
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

__all__ = ["DocxError", "extract_docx_text", "write_court_docx"]

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W = "{%s}" % W_NS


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


def _para_xml(text: str, *, align: str = "both", bold: bool = False, size_half_pt: int = 28, first_indent: int = 0) -> str:
    jc = f'<w:jc w:val="{align}"/>'
    ind = f'<w:ind w:firstLineChars="{first_indent}"/>' if first_indent else ""
    spacing = '<w:spacing w:line="360" w:lineRule="auto" w:after="120"/>'
    b_tag = "<w:b/>" if bold else ""
    font = '<w:rFonts w:ascii="FangSong" w:eastAsia="仿宋" w:hAnsi="FangSong"/>'
    rpr = f'<w:rPr>{font}{b_tag}<w:sz w:val="{size_half_pt}"/><w:szCs w:val="{size_half_pt}"/></w:rPr>'
    return (
        f"<w:p><w:pPr>{jc}{ind}{spacing}</w:pPr>"
        f'<w:r>{rpr}<w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'
    )


def write_court_docx(title: str, markdown_body: str, out_path: str | pathlib.Path) -> pathlib.Path:
    """将文书 Markdown 内容排版输出为规范 A4 法院文书样式 `.docx`。"""
    dst = pathlib.Path(out_path)
    dst.parent.mkdir(parents=True, exist_ok=True)

    paragraphs: list[str] = [_para_xml(title, align="center", bold=True, size_half_pt=40)]
    for raw in markdown_body.splitlines():
        line = raw.strip()
        if not line or line.startswith("# "):
            continue
        if line.startswith("## ") or line.startswith("### "):
            heading = line.lstrip("#").strip()
            paragraphs.append(_para_xml(heading, align="left", bold=True, size_half_pt=30))
        elif line.startswith("具状人：") or line.startswith("申请人：") or line.startswith("答辩人：") or line.startswith("上诉人：") or line.startswith("辩护人：") or line.startswith("日期：") or line.startswith("律师事务所："):
            paragraphs.append(_para_xml(line, align="right", bold=False, size_half_pt=28))
        elif line.startswith("此致"):
            paragraphs.append(_para_xml(line, align="left", bold=False, size_half_pt=28, first_indent=200))
        elif line.startswith(">"):
            paragraphs.append(_para_xml(line.lstrip(">").strip(), align="left", bold=False, size_half_pt=24))
        else:
            clean = line.replace("**", "")
            paragraphs.append(_para_xml(clean, align="both", bold=False, size_half_pt=28, first_indent=200))

    # A4 纸张（11906 x 16838 twips），上下 3.7cm/3.5cm，左右 2.8cm/2.6cm（党政机关/法院公文规范）
    sect_pr = (
        '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="2098" w:right="1474" w:bottom="1984" w:left="1588" w:header="851" w:footer="992" w:gutter="0"/>'
        "</w:sectPr>"
    )
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
        f'<w:document xmlns:w="{W_NS}"><w:body>{"".join(paragraphs)}{sect_pr}</w:body></w:document>'
    )
    ct_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        "</Types>"
    )
    rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="word/document.xml"/>'
        "</Relationships>"
    )

    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", ct_xml)
        zf.writestr("_rels/.rels", rels_xml)
        zf.writestr("word/document.xml", doc_xml)
    return dst
