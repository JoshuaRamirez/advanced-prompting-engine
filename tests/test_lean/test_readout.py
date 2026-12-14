"""Readout: a prompt's lean with stance, its focus, control mix and missing foundations, from one call."""

from __future__ import annotations

import json

import pytest

from advanced_prompting_engine import read_readout
from advanced_prompting_engine.graph.schema import ALL_FACES, FACE_CONTROL_TYPE, FACE_DEFINITIONS
from advanced_prompting_engine.lean.core import read_text
from advanced_prompting_engine.lean.readout import FOCUS_Z, readout_of, stance

CODE = "Refactor this function to remove the duplicated parsing, then add a unit test for the empty-input case."
DUTY = (
    "Write a short guide for new nurses on when it is right to refuse an order from a doctor: "
    "what they owe the patient, what they owe the doctor, and how to decide."
)
SCENE = (
    "Describe the feeling of walking into an empty theatre at dawn: the light, the dust, the silence, "
    "and what it means to you."
)
UNLIKE = [CODE, DUTY, SCENE]


@pytest.mark.parametrize("prompt", UNLIKE)
def test_every_part_traces_to_the_reading_it_came_from(prompt):
    r = read_readout(prompt)
    faces = r["reading"]["faces"]
    assert [e["face"] for e in r["lean"]] == r["reading"]["leading"]
    for e in r["lean"]:
        assert e["weight"] == faces[e["face"]]["weight"]
        assert e["relevance_z"] == faces[e["face"]]["relevance_z"]
        pos = faces[e["face"]]["position"]
        if pos is None:
            assert e["stance"] is None
        else:
            assert e["stance"]["x"]["position"] == pos["x"]
            assert e["stance"]["y"]["position"] == pos["y"]
    assert r["focus"]["faces"] == sorted(
        (f for f in ALL_FACES if faces[f]["relevance_z"] >= FOCUS_Z), key=lambda f: -faces[f]["relevance_z"]
    )
    for m in r["missing"]:
        assert m["relevance_z"] == faces[m["face"]]["relevance_z"]


@pytest.mark.parametrize("prompt", UNLIKE)
def test_unplaced_faces_are_reported_as_unplaced_not_as_a_weight(prompt):
    r = read_readout(prompt)
    faces = r["reading"]["faces"]
    unplaced = {f for f in ALL_FACES if faces[f]["evidence"] == "unmatched"}
    assert {m["face"] for m in r["missing"] if m["why"] == "unplaced"} == unplaced
    for m in r["missing"]:
        assert "weight" not in m
        if m["why"] == "low":
            assert faces[m["face"]]["evidence"] == "intent"
            assert faces[m["face"]]["relevance_z"] <= -FOCUS_Z
    for f in unplaced:
        assert f"{f} (unplaced)" in r["line"]


def test_a_face_at_the_floor_but_not_low_is_not_called_missing():
    # The one-line lean names three neglected faces in every prompt; the readout
    # names only faces that are unplaced or clearly low.
    for prompt in UNLIKE:
        reading = read_text(prompt)
        r = readout_of(reading)
        missing = {m["face"] for m in r["missing"]}
        for n in reading.neglected:
            face = reading.faces[n["face"]]
            if face.evidence == "intent" and face.relevance_z > -FOCUS_Z:
                assert n["face"] not in missing


def test_unlike_prompts_get_unlike_readouts():
    code, duty, scene = (read_readout(p) for p in UNLIKE)
    assert code["control"]["dominant_control_type"] == "structural"
    assert duty["control"]["dominant_control_type"] == "bias"
    assert "ethics" in duty["focus"]["faces"]
    assert "phenomenology" in scene["focus"]["faces"]
    assert len({code["line"], duty["line"], scene["line"]}) == 3


def test_control_shares_count_placed_faces_only():
    reading = read_text(DUTY)
    r = readout_of(reading)
    placed = [f for f in ALL_FACES if reading.faces[f].evidence == "intent"]
    total = sum(reading.faces[f].weight for f in placed)
    structural = sum(reading.faces[f].weight for f in placed if FACE_CONTROL_TYPE[f] == "structural")
    assert r["control"]["structural_share"] == pytest.approx(structural / total, abs=1e-3)


@pytest.mark.parametrize(
    "pos,word",
    [(0, "low"), (3, "low"), (4, "slightly low"), (5, "centre"), (6, "centre"), (7, "slightly high"), (8, "high"),
     (11, "high")],
)
def test_stance_names_the_pole_a_position_leans_to(pos, word):
    d = FACE_DEFINITIONS["ethics"]
    expected = {
        "low": d["x_axis_low"], "slightly low": f"slightly {d['x_axis_low']}", "centre": "centre",
        "slightly high": f"slightly {d['x_axis_high']}", "high": d["x_axis_high"],
    }[word]
    assert stance("ethics", {"x": pos, "y": 5})["x"]["toward"] == expected
    assert stance("ethics", None) is None


def test_no_known_words_gives_no_reading():
    r = read_readout("zzqx vvbn")
    assert r["lean"] == [] and r["missing"] == []
    assert r["line"].startswith("no reading")


def test_readout_is_json_ready():
    json.dumps(read_readout(CODE))
