"""The measurement store through the MCP server: store_measure and store_trajectory."""

import asyncio
import json

import pytest

pytest.importorskip("mcp.server.fastmcp")

from advanced_prompting_engine import read_trajectory
from advanced_prompting_engine.server import create_server, measurement_store_path

ETHICS = [
    "What do we owe a stranger who asks for help, and is it wrong to refuse when helping costs us little?",
    "Is it fair to keep a promise that harms someone, or does the duty to prevent harm come first?",
    "When honesty would hurt a friend, what does the right thing ask of us, and why?",
]


def _call(server, name, args):
    result = asyncio.run(server.call_tool(name, args))
    content = result[0] if isinstance(result, tuple) else result
    return json.loads(content[0].text)


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    folder = tmp_path_factory.mktemp("ape")
    return create_server(db_path=str(folder / "ape.db"))


def test_the_store_sits_beside_the_database_unless_named(tmp_path, monkeypatch):
    monkeypatch.delenv("APE_MEASUREMENT_STORE", raising=False)
    db = str(tmp_path / "ape.db")
    assert measurement_store_path(db) == str(tmp_path / "measurements.jsonl")
    assert measurement_store_path(db, str(tmp_path / "m.jsonl")) == str(tmp_path / "m.jsonl")
    monkeypatch.setenv("APE_MEASUREMENT_STORE", str(tmp_path / "env.jsonl"))
    assert measurement_store_path(db) == str(tmp_path / "env.jsonl")


def test_a_kept_thread_reads_as_read_trajectory_reads_the_same_texts(server):
    for i, text in enumerate(ETHICS):
        out = _call(server, "store_measure", {"text": text, "thread": "ethics"})
        assert out["thread"] == "ethics" and out["steps"] == i + 1
        assert out["record"]["step"] == i
        assert "text" not in out["record"]
    kept = _call(server, "store_trajectory", {"thread": "ethics"})
    direct = read_trajectory(ETHICS)
    assert kept["thread"] == "ethics"
    assert kept["signature"] == direct["signature"]
    assert [s["drift_from_signature"] for s in kept["steps"]] == [
        s["drift_from_signature"] for s in direct["steps"]
    ]
    assert kept["rising"] == direct["rising"] and kept["falling"] == direct["falling"]


def test_without_a_thread_it_lists_the_threads(server):
    _call(server, "store_measure", {"text": ETHICS[0], "thread": "other"})
    listed = _call(server, "store_trajectory", {})
    counts = {t["thread"]: t["steps"] for t in listed["threads"]}
    assert counts["other"] == 1 and counts["ethics"] >= 3


def test_an_unknown_or_empty_thread_is_an_error(server):
    assert _call(server, "store_trajectory", {"thread": "nope"})["status"] == "error"
    assert _call(server, "store_measure", {"text": ETHICS[0], "thread": "  "})["status"] == "error"
