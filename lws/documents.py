"""文书类型：加载要素模型、生成写作大纲、校验文书要素。

规则写在 data/documents/*.yaml，本模块只负责读取、校验与使用。
新增一类文书不需要改代码，放一个 YAML 文件即可。
"""

from __future__ import annotations

import json
import pathlib
import re

try:
    import yaml

    _YAML_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
except ImportError:  # pragma: no cover - 零依赖运行时
    yaml = None
    _YAML_LOADER = None

from .laws import BUNDLE_FILE, DOCUMENTS_DIR, cited_law_articles, load_laws, unknown_law_articles, verify_references

_DOC_CACHE: dict[tuple[str, int], dict] = {}
_DOCS_LIST_CACHE: list[dict] | None = None
_DOCS_MAP_CACHE: dict[str, dict] | None = None

REQUIRED_TOP = ("type", "label")
REQUIRED_ELEMENT = ("id", "label")


class DocumentError(ValueError):
    """文书类型定义不合法。"""


def _read(path: pathlib.Path) -> dict:
    resolved = path.resolve()
    mtime = resolved.stat().st_mtime_ns
    key = (str(resolved), mtime)
    cached = _DOC_CACHE.get(key)
    if cached is not None:
        return cached
    with resolved.open(encoding="utf-8") as fh:
        doc = yaml.load(fh, Loader=_YAML_LOADER)
    if not isinstance(doc, dict):
        raise DocumentError(f"{path.name} 内容必须是映射")
    _DOC_CACHE[key] = doc
    return doc


def _iter_basis(node) -> list[str]:
    """递归收集文档中所有 basis 引用。"""
    found: list[str] = []
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "basis" and isinstance(value, list):
                found.extend(str(v) for v in value)
            else:
                found.extend(_iter_basis(value))
    elif isinstance(node, list):
        for item in node:
            found.extend(_iter_basis(item))
    return found


def _validate(doc: dict, path: pathlib.Path, law_index: dict) -> None:
    missing = [k for k in REQUIRED_TOP if not doc.get(k)]
    if missing:
        raise DocumentError(f"{path.name} 缺少必要字段: {', '.join(missing)}")

    elements = doc.get("elements")
    if not isinstance(elements, list) or not elements:
        raise DocumentError(f"{path.name} 的 elements 必须是非空列表")

    seen: set[str] = set()
    for element in elements:
        lack = [k for k in REQUIRED_ELEMENT if not element.get(k)]
        if lack:
            raise DocumentError(f"{path.name} 中有一条要素缺少 {', '.join(lack)}: {element}")
        if element["id"] in seen:
            raise DocumentError(f"{path.name} 中要素 id 重复: {element['id']}")
        seen.add(element["id"])
        if not element.get("keywords"):
            raise DocumentError(f"{path.name} 的要素「{element['label']}」缺少 keywords，无法校验")

    if not any(e.get("required") for e in elements):
        raise DocumentError(f"{path.name} 没有任何必备要素")

    unknown = verify_references(_iter_basis(doc), law_index)
    if unknown:
        raise DocumentError(f"{path.name} 引用了未核验的法条: {', '.join(sorted(set(unknown)))}")


def clear_cache() -> None:
    global _DOCS_LIST_CACHE, _DOCS_MAP_CACHE
    _DOCS_LIST_CACHE = None
    _DOCS_MAP_CACHE = None
    _DOC_CACHE.clear()


def list_documents() -> list[dict]:
    """列出全部文书类型，按 type 排序（进程内常驻缓存）。"""
    global _DOCS_LIST_CACHE, _DOCS_MAP_CACHE
    if _DOCS_LIST_CACHE is not None:
        return _DOCS_LIST_CACHE
    docs: list[dict] = []
    if BUNDLE_FILE.is_file():
        bundle = json.loads(BUNDLE_FILE.read_text(encoding="utf-8"))
        docs = list((bundle.get("documents") or {}).values())
    else:
        for path in sorted(DOCUMENTS_DIR.glob("*.yaml")):
            doc = _read(path)
            doc["_file"] = path.name
            docs.append(doc)
    docs.sort(key=lambda d: d.get("type", ""))
    _DOCS_LIST_CACHE = docs
    _DOCS_MAP_CACHE = {d["type"]: d for d in docs if "type" in d}
    return docs


def load_document(doc_type: str) -> dict:
    """按 type 加载一类文书。"""
    if _DOCS_MAP_CACHE is None:
        list_documents()
    if _DOCS_MAP_CACHE and doc_type in _DOCS_MAP_CACHE:
        return _DOCS_MAP_CACHE[doc_type]
    available = ", ".join(d.get("type", "?") for d in list_documents())
    raise KeyError(f"未知的文书类型: {doc_type}；可用: {available}")


def validate_all() -> list[str]:
    """校验全部文书类型定义，返回类型名列表。"""
    law_index = load_laws()
    names: list[str] = []
    for path in sorted(DOCUMENTS_DIR.glob("*.yaml")):
        doc = _read(path)
        _validate(doc, path, law_index)
        names.append(doc["type"])
    if not names:
        raise DocumentError(f"没有找到任何文书类型: {DOCUMENTS_DIR}")
    return names


def _normalize(text: str) -> str:
    """去掉空白字符，避免换行与空格造成漏配。"""
    return "".join(text.split())


# Shared by the CLI, the assembler and the browser. Do not guess whether
# a person's name or a court is genuine from its spelling.
DRAFT_MARKERS = r"【待(?:补充|填写|核实)[^】\n]*】|【[^】\n]*（(?:必填|可选)）[^】\n]*】|尚未详述|日期未填|待填写|待补充|待完善|_{3,}"


def draft_warnings(doc, text):
    warnings = []
    if re.search(DRAFT_MARKERS, text):
        warnings.append("检测到占位符或未完成提示，请补全后复核。")
    terms = {doc["label"]}
    for element in doc["elements"]:
        terms.update([element["label"], *element["keywords"]])
    rest = _normalize(re.sub(DRAFT_MARKERS, "", text))
    for term in sorted(terms, key=lambda t: (-len(t), t)):
        rest = rest.replace(_normalize(term), "")
    if text.strip() and not re.search(r"[a-zA-Z0-9一-鿿]", rest):
        warnings.append("只识别到标题或要素名称，未识别到具体内容。")
    if any("日期" in e["label"] for e in doc["elements"]) and re.search(
        r"具状人|签名|署名|申请人|答辩人|上诉人", text
    ) and not re.search(r"(?:[0-9〇零一二三四五六七八九]{4})\s*(?:年|[-./])\s*[0-9一二三四五六七八九十]{1,3}\s*(?:月|[-./])\s*[0-9一二三四五六七八九十]{1,3}", text):
        warnings.append("未识别到完整日期，请人工核对落款。")
    return warnings


def check_document(doc_type: str, text: str, party: str | None = None) -> dict:
    """对照要素模型校验一份文书，返回齐备与缺失情况。

    party 为可选立场（如 原告 / 被告），用于在结果中附带该立场的提示。
    """
    doc = load_document(doc_type)
    warnings = draft_warnings(doc, text)
    body = _normalize(re.sub(DRAFT_MARKERS, "", text))

    present: list[dict] = []
    missing_required: list[dict] = []
    missing_optional: list[dict] = []
    for element in doc["elements"]:
        hit = [kw for kw in element["keywords"] if _normalize(kw) in body]
        if hit:
            present.append({**element, "matched": hit})
        elif element.get("required"):
            missing_required.append(element)
        else:
            missing_optional.append(element)

    total_required = sum(1 for e in doc["elements"] if e.get("required"))
    hit_required = total_required - len(missing_required)
    coverage = round(hit_required / total_required * 100, 1) if total_required else 0.0

    notes = doc.get("party_notes") or {}
    party_note = notes.get(party) if party else None

    cited = sorted(f"《{law}》第{num}条" for law, num in cited_law_articles(text))
    unverified_laws = unknown_law_articles(text)

    return {
        "type": doc["type"],
        "label": doc["label"],
        "party": party,
        "party_note": party_note,
        "total_required": total_required,
        "present": present,
        "missing_required": missing_required,
        "missing_optional": missing_optional,
        "coverage": coverage,
        "complete": not missing_required,
        "draft_warnings": warnings,
        "needs_review": bool(missing_required or warnings or unverified_laws),
        "cited_laws": cited,
        "unknown_laws": unverified_laws,
    }
