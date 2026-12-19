import json

import pytest

from lws.assembler import assemble_document, draft_schema
from lws.cli import main


@pytest.mark.parametrize("fmt", ["md", "docx"])
def test_strict_never_overwrites_template(tmp_path, fmt):
    path = tmp_path / "vars.json"
    path.write_text(json.dumps(draft_schema("complaint")), encoding="utf8")
    out = tmp_path / ("draft." + fmt)
    out.write_bytes(b"keep")
    assert main(["draft", "--type", "complaint", "--vars", str(path), "--strict",
                 "--out", str(out), "--format", fmt]) == 1
    assert out.read_bytes() == b"keep"


def test_strict_complete_and_mismatched_type(tmp_path):
    data = draft_schema("complaint")
    data.update(type="complaint", recipient="甲", signer="乙")
    data["elements"] = {k: ["示例"] for k in data["elements"]}
    path = tmp_path / "vars.json"
    path.write_text(json.dumps(data), encoding="utf8")
    args = ["draft", "--vars", str(path), "--strict", "--type"]
    assert main(args + ["complaint"]) == 0
    assert main(args + ["defense"]) == 2
    data["elements"] = {k: [] for k in data["elements"]}
    assert assemble_document("complaint", data)["unfilled"]


def test_empty_has_feedback():
    assert {"受文主体", "署名"} < set(assemble_document("complaint", {})["unfilled"])

def test_fill_once_for_all_document_types():
    from lws import list_documents

    for doc in list_documents():
        data = draft_schema(doc["type"])
        data.update(recipient="示例收件机构", signer="示例署名人")
        data["elements"] = dict.fromkeys(data["elements"], "示例正文")
        result = assemble_document(doc["type"], data)
        assert not result["unfilled"], doc["type"]
        text = result["markdown"]
        assert text.count("示例收件机构") == text.count("示例署名人") == text.count(data["date"]) == 1
        assert "【待补充" not in text


def test_explicit_fields_not_duplicated():
    data = draft_schema("complaint")
    data["elements"] = dict.fromkeys(data["elements"], "虚构示例")
    data["elements"].update(court="示例法院", signature="甲，2026年1月1日")
    result = assemble_document("complaint", data)
    assert not result["unfilled"]
    assert result["markdown"].count("示例法院") == 1
    assert "【" not in result["markdown"]
