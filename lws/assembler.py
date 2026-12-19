"""结构化法律文书装配引擎（对标 Docassemble，零第三方重依赖）。

按 15 类文书的 YAML 要素模型自动生成可填变量 Schema，并接收用户传入的结构化 JSON 变量，
自动装配出要素齐全、条号可追溯的规范法律文书（Markdown 或标准 A4 法院样式 `.docx`）。
"""

from __future__ import annotations

import datetime
import pathlib
from typing import Any

from .docio import write_court_docx
from .documents import check_document, load_document
from .laws import format_law, load_laws

__all__ = ["draft_schema", "assemble_document", "assemble_to_docx"]


def draft_schema(doc_type: str) -> dict[str, Any]:
    """返回指定文书类型的变量填充模板（可直接保存为 JSON 填完后传给 `lws draft`）。"""
    doc = load_document(doc_type)
    fields: dict[str, Any] = {
        "title": doc["label"],
        "recipient": "【受诉法院 / 仲裁机构 / 收函主体全称】",
        "signer": "【具状人 / 申请人 / 律师姓名或名称】",
        "date": datetime.date.today().strftime("%Y年%m月%d日"),
    }
    elements_payload: dict[str, str] = {}
    for elem in doc["elements"]:
        req = "必填" if elem.get("required") else "可选"
        hint = " ".join(str(elem.get("note") or elem.get("guidance") or "").split())
        elements_payload[elem["id"]] = f"【{elem['label']}（{req}）：{hint[:60]}】"
    fields["elements"] = elements_payload
    return fields


def _unfinished(value: object) -> bool:
    if isinstance(value, list):
        return not value or any(_unfinished(entry) for entry in value)
    text = "" if value is None else str(value).strip()
    return not text or "【待补充" in text or (text.startswith("【") and text.endswith("】"))


def assemble_document(
    doc_type: str,
    variables: dict[str, Any],
    party: str | None = None,
) -> dict[str, Any]:
    """根据文书要素模型与结构化变量装配完整文书，并自动运行一次要素与条号自检。"""
    doc = load_document(doc_type)
    laws = load_laws()
    elem_values = variables.get("elements") if isinstance(variables.get("elements"), dict) else {}

    title = str(variables.get("title") or doc["label"]).strip()
    recipient = str(variables.get("recipient") or "").strip()
    signer = str(variables.get("signer") or "").strip()
    date_str = str(variables.get("date") or datetime.date.today().strftime("%Y年%m月%d日")).strip()

    lines: list[str] = [f"# {title}", ""]
    unfilled = [
        label for label, value in (
            ("标题", title), ("受文主体", recipient), ("署名", signer), ("日期", date_str)
        ) if _unfinished(value)
    ]

    for elem in doc["elements"]:
        eid = elem["id"]
        val = elem_values.get(eid) if eid in elem_values else variables.get(eid)
        if _unfinished(val) and (elem.get("required") or str(val or "").strip()):
            unfilled.append(elem["label"])
        if val is None or str(val).strip() == "":
            if not elem.get("required"):
                continue
            val = f"【待补充：{elem['label']}】"
        lines.append(f"## {elem['label']}")
        lines.append("")
        if isinstance(val, list):
            for idx, item in enumerate(val, 1):
                lines.append(f"{idx}. {item}")
        else:
            lines.append(str(val).strip())
        lines.append("")

    # 若文书定义含主要法条依据，且用户正文尚未引用，附上参考依据说明块（可选）
    if variables.get("include_basis_appendix"):
        basis = doc.get("legal_basis") or []
        if basis:
            lines.append("## 法律依据清单")
            lines.append("")
            for key in basis:
                if key in laws:
                    lines.append(f"- {format_law(key, laws)}")
            lines.append("")

    if recipient:
        lines.append("此致")
        lines.append(recipient)
        lines.append("")
    if signer:
        lines.append(f"具状人：{signer}")
    lines.append(f"日期：{date_str}")
    lines.append("")
    lines.append("> 注：本文书由 lws 结构化装配引擎生成，正式提交前请核对全部事实、金额、管辖与现行法条。")

    markdown = "\n".join(lines) + "\n"
    audit = check_document(doc_type, markdown, party=party)
    return {
        "type": doc["type"],
        "label": doc["label"],
        "title": title,
        "markdown": markdown,
        "unfilled": unfilled,
        "check": audit,
    }


def assemble_to_docx(
    doc_type: str,
    variables: dict[str, Any],
    out_path: str | pathlib.Path,
    party: str | None = None,
) -> dict[str, Any]:
    """装配文书并直接导出规范 A4 法院样式 `.docx`。"""
    result = assemble_document(doc_type, variables, party=party)
    written = write_court_docx(result["title"], result["markdown"], out_path)
    result["out_path"] = str(written)
    return result
