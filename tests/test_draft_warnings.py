import pytest

from lws import check_document
from lws.cli import main
from lws.report import format_check, render_check, render_check_html

HEADINGS = "原告 被告 诉讼请求 事实与理由 证据 此致 具状人"


def test_structural_compatibility_and_review_flag():
    result = check_document("complaint", HEADINGS)
    assert result["complete"] and result["needs_review"]
    for render in (format_check, render_check, render_check_html):
        assert "未识别到具体内容" in render(result)


@pytest.mark.parametrize("marker", ["尚未详述", "【待补充：诉讼请求】", "日期未填", "___"])
def test_draft_markers_fail_cli(marker, tmp_path):
    path = tmp_path / "draft.md"
    path.write_text(HEADINGS + " 原告提供了示例证据。" + marker, encoding="utf8")
    assert main(["check", "--type", "complaint", "--file", str(path)]) == 1


def test_placeholder_is_not_positive_evidence():
    result = check_document("complaint", "【待补充：诉讼请求】")
    assert not result["present"] and result["draft_warnings"]

def test_signature_needs_date():
    text = HEADINGS + " 甲，示例请求正文。"
    result = check_document("complaint", text)
    assert any("完整日期" in w for w in result["draft_warnings"])
    assert not check_document("complaint", text + "二〇二六年八月一日")["draft_warnings"]

def test_redacted_teaching_sample_and_external_draft(tmp_path, capsys):
    from lws import load_sample
    assert main(["check", "--sample", "02"]) == 0
    assert "核对落款" in capsys.readouterr().out
    sample = load_sample("02")
    path = tmp_path / "masked.md"
    path.write_text(sample["_body"], encoding="utf8")
    assert main(["check", "--type", sample["type"], "--file", str(path)]) == 1
