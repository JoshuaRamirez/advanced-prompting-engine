"""Tests for lean readings and context expansion."""

from __future__ import annotations

import json
import sys

import pytest

from advanced_prompting_engine.graph.schema import ALL_FACES, PipelineState
from advanced_prompting_engine.lean import (
    CommandExpander,
    ContextItem,
    ExpansionError,
    JsonlContextProvider,
    StaticContextProvider,
    expand_by_retrieval,
    gather_context,
    read_lean,
    read_text,
)
from advanced_prompting_engine.lean import cli
from advanced_prompting_engine.math.semantic import GeometricBridge
from advanced_prompting_engine.pipeline.intent_parser import IntentParser, _relevance_cut

CONTEXT = [
    {"text": "The release queue is stuck because three tasks wait on a review nobody owns; unblock them so the work moves.", "source": "earlier-prompt"},
    {"text": "Purpose: every open task either moves today or says why it cannot.", "source": "task-brief"},
]


class TestReadText:
    def test_names_three_leading_and_three_neglected(self):
        lean = read_text("Design a reliable method to verify the evidence for each claim before acting on it.")
        assert len(lean.leading) == 3
        assert len(lean.neglected) == 3
        assert set(lean.faces) == set(ALL_FACES)
        assert not set(lean.leading) & {n["face"] for n in lean.neglected}

    def test_neglected_marks_least_or_unmatched(self):
        lean = read_text("Design a reliable method to verify the evidence for each claim before acting on it.")
        for n in lean.neglected:
            assert n["why"] in {"least", "unmatched"}
            if n["why"] == "unmatched":
                assert lean.faces[n["face"]].evidence == "unmatched"

    def test_short_prompt_is_thin(self):
        lean = read_text("clear unblocked work")
        assert lean.thin
        assert "thin" in lean.line

    def test_empty_text_gives_no_reading(self):
        lean = read_text("")
        assert lean.leading == []
        assert lean.known_words == 0
        assert lean.line.startswith("no reading")

    def test_line_is_one_line(self):
        lean = read_text("Explain the purpose of the plan and the duty we owe the people it affects.")
        assert "\n" not in lean.line
        assert lean.line.startswith("leans ")


class TestReadLean:
    def test_raw_mode_reads_raw_only(self):
        result = read_lean("clear unblocked work", context=CONTEXT, mode="raw")
        assert result["expanded"] is None
        assert result["shift"] is None
        assert result["line"] == result["raw"]["line"]

    def test_retrieval_reads_both_and_reports_shift(self):
        result = read_lean("clear unblocked work", context=CONTEXT, mode="retrieval")
        assert result["mode"] == "retrieval"
        assert result["expanded"] is not None
        assert result["context_items"] == 2
        assert set(result["shift"]["faces"]) == set(ALL_FACES)
        assert result["expanded"]["known_words"] > result["raw"]["known_words"]
        assert result["line"].startswith("raw: ")

    def test_no_context_falls_back_to_raw_with_note(self):
        result = read_lean("clear unblocked work", context=[], mode="retrieval")
        assert result["expanded"] is None
        assert any("no context" in n for n in result["notes"])

    def test_model_mode_without_expander_uses_retrieval(self):
        result = read_lean("clear unblocked work", context=CONTEXT, mode="model")
        assert result["mode"] == "retrieval"
        assert any("without an expander" in n for n in result["notes"])

    def test_model_mode_uses_expander_and_labels_it(self):
        class Fixed:
            def expand(self, prompt, context):
                return "Clear every task that is no longer blocked, so the purpose of the queue is served today."

        result = read_lean("clear unblocked work", context=CONTEXT, mode="model", expander=Fixed())
        assert result["mode"] == "model"
        assert result["expanded"]["variant"] == "model"

    def test_failed_expander_falls_back_and_says_so(self):
        class Broken:
            def expand(self, prompt, context):
                raise ExpansionError("down")

        result = read_lean("clear unblocked work", context=CONTEXT, mode="model", expander=Broken())
        assert result["mode"] == "retrieval"
        assert any("failed" in n for n in result["notes"])

    def test_unknown_mode_is_refused(self):
        with pytest.raises(ValueError):
            read_lean("x", mode="guess")


class TestContext:
    def test_gather_dedupes_across_caller_and_providers(self):
        provider = StaticContextProvider([ContextItem("Same  text", "p")])
        items = gather_context("q", context=["same text", "other"], providers=[provider])
        assert [i.text for i in items] == ["same text", "other"]

    def test_retrieval_keeps_prompt_whole_and_first(self):
        items = [ContextItem("a" * 50), ContextItem("b" * 50)]
        text = expand_by_retrieval("the prompt", items, max_chars=60)
        assert text.startswith("the prompt\n\n")
        assert text.count("a") == 50
        assert text.count("b") == 10

    def test_jsonl_provider_keeps_related_lines(self, tmp_path):
        path = tmp_path / "ctx.jsonl"
        path.write_text(
            json.dumps({"text": "the release queue is stuck", "source": "s1"}) + "\n"
            + "not json\n"
            + json.dumps({"text": "lunch menu for friday", "source": "s2"}) + "\n"
        )
        items = JsonlContextProvider(path).provide("unblock the release queue")
        assert [i.source for i in items] == ["s1"]

    def test_jsonl_provider_missing_file_is_empty(self, tmp_path):
        assert JsonlContextProvider(tmp_path / "none.jsonl").provide("x") == []

    def test_command_expander_runs_command(self):
        expander = CommandExpander([sys.executable, "-c", "import sys; sys.stdout.write('EXPANDED ' + str(len(sys.stdin.read())))"])
        assert expander.expand("p", [ContextItem("c")]).startswith("EXPANDED ")

    def test_command_expander_failure_raises(self):
        with pytest.raises(ExpansionError):
            CommandExpander([sys.executable, "-c", "import sys; sys.exit(3)"]).expand("p", [])

    def test_item_from_value_rejects_other_types(self):
        with pytest.raises(TypeError):
            ContextItem.from_value(3)


class TestCli:
    def test_text_line(self, capsys):
        assert cli.main(["--text", "clear unblocked work", "--mode", "raw", "--line"]) == 0
        assert capsys.readouterr().out.startswith("leans ")

    def test_stdin_json(self, monkeypatch, capsys):
        monkeypatch.setattr(sys, "stdin", _Stdin(json.dumps({"prompt": "clear unblocked work", "context": CONTEXT})))
        assert cli.main([]) == 0
        out = json.loads(capsys.readouterr().out)
        assert out["mode"] == "retrieval"
        assert out["expanded"] is not None

    def test_bad_stdin_exits_2(self, monkeypatch, capsys):
        monkeypatch.setattr(sys, "stdin", _Stdin("{not json"))
        assert cli.main([]) == 2


class _Stdin:
    def __init__(self, text):
        self._text = text

    def read(self):
        return self._text


class TestParserFixes:
    """Regressions for the 0.10.0 intent-parser fixes."""

    def test_relevance_cut_is_spread_relative(self):
        # Long texts compress scores toward zero; a mid-pack face must not be cut.
        scores = {f: 0.0 for f in ALL_FACES}
        scores.update({"ontology": 0.008, "ethics": -0.011, "teleology": -0.0005})
        cut = _relevance_cut(scores)
        assert scores["teleology"] > cut
        assert scores["ethics"] < cut

    def test_relevance_cut_never_above_zero(self):
        scores = {f: 0.01 for f in ALL_FACES}
        scores["ethics"] = 0.02
        assert _relevance_cut(scores) <= 0.0

    def test_phase_modulation_never_raises_a_face_above_its_unmodulated_rank_floor(self):
        bridge = GeometricBridge()
        bridge.load()
        if not bridge.is_loaded:
            pytest.skip("bridge artifacts not present")
        parser = IntentParser(bridge)
        state = PipelineState(raw_input="Design a reliable method to verify the evidence for each claim.")
        parser.execute(state)
        weights = [e["weight"] for e in state.partial_coordinate.values() if e is not None]
        assert min(weights) >= 0.1
        assert max(weights) <= 1.0
