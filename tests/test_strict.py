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
