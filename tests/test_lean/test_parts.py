"""read_parts: purpose and fallback read apart from the text's subject."""

import pytest

from advanced_prompting_engine import read_parts


def test_both_parts_stated():
    r = read_parts("Please restart the server so that the new config loads. If not, I will roll back tonight.")
    assert r["purpose"]["stated"] is True
    assert r["fallback"]["stated"] is True
    assert r["purpose"]["markers"][0]["phrase"].lower() == "so that"
    assert r["fallback"]["markers"][0]["marker"] == "negative condition"


def test_neither_part_stated():
    r = read_parts("Restart the server and check the logs.")
    assert r["purpose"]["stated"] is False
    assert r["fallback"]["stated"] is False
    assert r["line"] == "purpose: not stated; fallback: not stated"


def test_subject_does_not_move_the_parts():
    # The same acts around two unrelated subjects read the same.
    a = read_parts("Merge the database migration because the release needs it; otherwise I will wait.")
    b = read_parts("Write to your grandmother because she misses you; otherwise I will wait.")
    for part in ("purpose", "fallback"):
        assert a[part]["stated"] == b[part]["stated"] is True
        assert [m["marker"] for m in a[part]["markers"]] == [m["marker"] for m in b[part]["markers"]]


def test_a_subject_about_defaults_is_not_a_fallback():
    # Talking about default values is a subject, not a stated fallback.
    r = read_parts("Explain how default parameters work in Python functions.")
    assert r["fallback"]["stated"] is False


def test_stated_default_and_no_answer_needed():
    assert read_parts("My default is to ship on Friday.")["fallback"]["stated"] is True
    assert read_parts("For your information; no reply needed.")["fallback"]["stated"] is True
    assert read_parts("Default: keep the current plan.")["fallback"]["stated"] is True


def test_named_end_heading():
    r = read_parts("Add a retry to the upload.\nWhy: uploads fail on flaky networks.")
    assert r["purpose"]["stated"] is True
    assert r["purpose"]["markers"][0]["marker"] == "named end"


def test_markers_carry_offsets_in_order():
    text = "Unless told otherwise, do it so that we finish."
    r = read_parts(text)
    ats = [m["at"] for m in r["fallback"]["markers"]]
    assert ats == sorted(ats)
    for m in r["fallback"]["markers"] + r["purpose"]["markers"]:
        assert text[m["at"]:].lower().startswith(m["phrase"].lower()[:4])


def test_engine_version_and_bad_input():
    from advanced_prompting_engine import __version__

    assert read_parts("x")["engine"] == __version__
    with pytest.raises(ValueError):
        read_parts(None)


def test_mcp_tool_returns_the_same_reading(tmp_path):
    import asyncio
    import json

    from advanced_prompting_engine.server import create_server

    text = "Approve the release so we can ship. If no answer by noon, I will hold it."
    server = create_server(db_path=str(tmp_path / "ape.db"), measurement_path=str(tmp_path / "m.jsonl"))
    content = asyncio.run(server.call_tool("read_parts", {"text": text}))
    content = content[0] if isinstance(content, tuple) else content
    assert json.loads(content[0].text) == read_parts(text)
