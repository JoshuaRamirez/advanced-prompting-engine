"""read_parts: purpose and fallback read apart from the text's subject."""

import time

import pytest

from advanced_prompting_engine import read_parts
from advanced_prompting_engine.lean.deontic import read_permission, read_release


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


def test_a_negative_condition_with_any_subject_is_a_fallback():
    # A condition on failure or absence names a fallback whatever its subject.
    for text in (
        "Use the cloud model, or the local one if the network is down.",
        "Write the summary; if the source file is missing, say which one.",
        "Try the new parser, and if the language lacks a rule for it, file a ticket.",
    ):
        r = read_parts(text)
        assert r["fallback"]["stated"] is True, text
        assert r["fallback"]["markers"][0]["marker"] == "negative condition"


def test_an_exception_is_not_a_fallback():
    # "unless" that names an exception says nothing about what happens on no answer.
    assert read_parts("Releases go out once an hour unless critical.")["fallback"]["stated"] is False
    assert read_parts("Keep the title short unless the page has a better name.")["fallback"]["stated"] is False
    # "unless" before someone's word or decision is a default until they answer.
    assert read_parts("We demo the parser on Friday, unless she names another topic.")["fallback"]["stated"] is True
    assert read_parts("Unless told otherwise, keep going.")["fallback"]["stated"] is True


def test_a_setting_described_by_default_is_not_a_fallback():
    assert read_parts("Logging is off by default.")["fallback"]["stated"] is False
    assert read_parts("The greeting goes out after 10 s by default.")["fallback"]["stated"] is False
    assert read_parts("By default, I will keep the current plan.")["fallback"]["stated"] is True


def test_a_required_failure_behaviour_is_a_fallback():
    # What must happen when the main course fails, stated as a rule rather than an if-clause.
    for text in (
        "Build the image first; a build that fails the smoke test is refused.",
        "Run the migration. Any other blocking failure stops the run.",
        "Never work around a guard: a script that refuses is a stop, reported.",
        "When the feed is empty, show an error message instead of a blank chart.",
        "Restore the backup, and clean up the temporary files even on failure.",
    ):
        r = read_parts(text)
        assert r["fallback"]["stated"] is True, text


def test_reporting_what_could_not_be_done_is_a_fallback():
    for text in (
        "Test every endpoint and say plainly anything you could not test and why.",
        "Fix the flaky test; if the test checks something wrong, change it.",
        "If anything goes wrong during the upgrade, stop and write it down.",
    ):
        assert read_parts(text)["fallback"]["stated"] is True, text


def test_failure_words_without_a_failure_course_are_not_a_fallback():
    # Failures that are the subject, not a course for when the work fails.
    for text in (
        "Find the cause, fix it, and show the refusals stop.",
        "The report lists the failures by week.",
        "Use a red label instead of a blue one.",
        "We could not have done it without you.",
    ):
        assert read_parts(text)["fallback"]["stated"] is False, text


def test_an_ask_that_says_what_happens_without_an_answer_states_a_fallback():
    for text in (
        "Should we add a second reviewer? The merge waits for your answer.",
        "The migration is finished and checked. Nothing needs you.",
        "I have filed the report; it needs nothing from you.",
        "The audit ran clean, so there is nothing for you to do.",
        "Should the check scan every file? Until it is made, every nightly run ends red.",
        "Shall I trim the deck? Otherwise it stays on hold.",
    ):
        assert read_parts(text)["fallback"]["stated"] is True, text


def test_an_option_described_as_changing_nothing_is_not_a_fallback():
    # A labelled option's effect, or an action said to be harmless, is not what
    # happens without an answer.
    for text in (
        "Pick one. Keep: leave the checker as it is (safe: nothing changes). Trim: limit what it reads.",
        "Merge the cleanup branch; it changes nothing at run time.",
        "Should I close the old ticket? safe: changes nothing; easy: one line.",
    ):
        assert read_parts(text)["fallback"]["stated"] is False, text
    assert read_parts("If you say no, nothing changes.")["fallback"]["stated"] is True
    assert read_parts("Leave it for now and nothing happens until Monday.")["fallback"]["stated"] is True


@pytest.mark.parametrize(
    "text, kind",
    [
        ("The draft is ready. I will confirm the figures at six.", "commitment"),
        ("The site will go down when the tests finish.", "commitment"),
        ("Both fixes are in; the build is running now.", "under way"),
        ("Stage 3 is complete. Stage 4 starting.", "under way"),
        ("Tomorrow: deploy the fix after the build passes.", "scheduled"),
        ("The change is merged and goes live with the next release.", "scheduled"),
        ("Two faults remain. Both are filed for repair.", "queued"),
        ("The review passed. I merge once the tests pass.", "commitment"),
        ("Nothing has changed since noon. Next report in two hours.", "scheduled"),
        ("Round 27 starts the final count.", "scheduled"),
    ],
)
def test_a_course_that_goes_on_without_the_reader_is_a_next_step(text, kind):
    r = read_parts(text)
    assert [m["marker"] for m in r["next_step"]["markers"]] == [kind]
    assert "next step: stated" in r["line"]
    # It is not a fallback: nothing here is conditional on failure or silence.
    assert r["fallback"]["stated"] is False


@pytest.mark.parametrize(
    "text",
    [
        "If you agree, I will merge it.",
        "Say yes and I will start the migration.",
        "After your answer I will paint the rest.",
        "Shall we rerun it? We will need a machine?",
        "I will not touch the live site.",
        "yes: I will play a session on the new route",
        "later: I will add the items myself",
        "No build is running.",
        "Tell me what is running.",
        "Merged and tested.",
        "Restart the server and check the logs.",
    ],
)
def test_an_offer_a_refusal_an_option_or_a_finished_act_is_not_a_next_step(text):
    r = read_parts(text)
    assert r["next_step"] == {"stated": False, "markers": []}
    assert "next step" not in r["line"]


def test_an_option_note_does_not_state_a_fallback():
    # The bracketed note of an answer option describes that option, not what happens without an answer.
    assert read_parts("yes: rerun it   [safe: the old one holds until then]")["fallback"]["stated"] is False
    assert read_parts("keep it: no change   [safe: nothing changes]")["fallback"]["stated"] is False
    assert read_parts("The old one holds until then.")["fallback"]["stated"] is True


def test_otherwise_as_an_adverb_is_not_a_fallback():
    assert read_parts("The plan claims a gain, but the evidence says otherwise.")["fallback"]["stated"] is False
    assert read_parts("It is an otherwise sound plan.")["fallback"]["stated"] is False
    assert read_parts("Correct this reading if the source says otherwise.")["fallback"]["stated"] is True
    assert read_parts("Send it by noon; otherwise I will wait.")["fallback"]["stated"] is True


@pytest.mark.parametrize(
    "text, kind",
    [
        ("Audience: new volunteers.\nDescribe the opening routine.", "named audience"),
        ("A short leaflet on bread, aimed at beginners.", "named audience"),
        ("Tell a bedtime story about a fox. Make it suitable for a child.", "named audience"),
        ("Write a summary of the outage for the board.", "made for readers"),
        ("Write a children's story about a lighthouse.", "made for readers"),
        ("Write a polite letter to my landlord about the heating.", "addressed to"),
        ("Explain the rules of chess to a novice.", "addressed to"),
        ("Explain tides like I am five.", "reader described"),
        ("I am new to physics. What is a field?", "reader described"),
        ("Rewrite the steps so that new staff can follow them.", "reader outcome"),
    ],
)
def test_a_text_that_says_who_it_is_for_states_an_audience(text, kind):
    r = read_parts(text)
    assert kind in [m["marker"] for m in r["audience"]["markers"]]
    assert "audience: stated" in r["line"]


@pytest.mark.parametrize(
    "text",
    [
        "Why do teenagers sleep late?",
        "Write a poem about rain.",
        "Explain gravity to me.",
        "What is the best dog for someone who works all day?",
        "Find a place to visit that is suitable for children.",
        "How can I teach my children to swim?",
        "Explain why some employers feel superior to their employees.",
        "Reply to the following message.",
        "Help me find a present for my wife.",
    ],
)
def test_people_as_subject_or_user_are_not_an_audience(text):
    r = read_parts(text)
    assert r["audience"] == {"stated": False, "markers": []}
    assert "audience" not in r["line"]


@pytest.mark.parametrize(
    "text, kind",
    [
        ("Explain tides in 200 words.", "amount"),
        ("Give me five ideas for a garden.", "amount"),
        ("Write a short story about a lighthouse.", "amount"),
        ("Compare the two engines in a table.", "form"),
        ("Tell me step by step how to bake bread.", "form"),
        ("Describe the plot. Do not mention the ending.", "exclusion"),
        ("Sort the list without using a loop.", "exclusion"),
        ("Write a poem about rain. It must rhyme.", "requirement"),
        ("Write a verse and make sure that every line ends in a question.", "requirement"),
        ("Identify this bolt. The only tool I have is a ruler.", "requirement"),
    ],
)
def test_a_bound_on_the_answer_is_a_limit(text, kind):
    r = read_parts(text)
    assert kind in [m["marker"] for m in r["limits"]["markers"]]
    assert "limits: stated" in r["line"]


@pytest.mark.parametrize(
    "text",
    [
        "Why do cats not like water?",
        "What must a pilot know?",
        "Write a poem about rain.",
        "I have 3 children and a dog. Where should we go?",
        "I am planning a short story. Is the setting plausible?",
        "Write a script that deletes files older than 30 days.",
    ],
)
def test_a_number_a_must_or_a_not_in_the_subject_is_not_a_limit(text):
    r = read_parts(text)
    assert r["limits"] == {"stated": False, "markers": []}
    assert "limits" not in r["line"]


@pytest.mark.parametrize(
    "text, kind",
    [
        ("I have two dogs and a small flat. Which breed should I add?", "situation"),
        ("My code fails with error 404. What should I check?", "situation"),
        ("I'm giving a talk tomorrow. Suggest an opening.", "situation"),
        ("Explain this function:\n```\nreturn a + b\n```", "material"),
        ("Remove the duplicates from this list: apples, grapes, bananas, apples", "material"),
        ("Given the numbers 3, 8 and 12, find the mean.", "material"),
        ("The library is closed on Sundays. When should we return the books?", "background"),
        ("Find a gift for a colleague. She is in her thirties and likes hiking.", "background"),
    ],
)
def test_what_the_answer_is_to_work_from_is_context(text, kind):
    r = read_parts(text)
    assert kind in [m["marker"] for m in r["context"]["markers"]]
    assert "context: stated" in r["line"]


@pytest.mark.parametrize(
    "text",
    [
        "How do I sort a list in Python?",
        "What should I do if I have a cold?",
        "I want to learn French. How should I begin?",
        "I need a recipe for bread.",
        "You are a pirate. Tell me about the sea.",
        "Write a story about a baker. The baker is old and has a secret.",
        "Write an essay on tides. The essay should be formal.",
        "The library is closed on Sundays.",
    ],
)
def test_a_bare_request_or_the_piece_s_own_contents_are_not_context(text):
    r = read_parts(text)
    assert r["context"] == {"stated": False, "markers": []}
    assert "context" not in r["line"]


def _says_what_happens(text):
    r = read_parts(text)
    return r["fallback"]["stated"] or r["next_step"]["stated"]


@pytest.mark.parametrize(
    "text",
    [
        "Shall we renew the lease? Doing nothing keeps the old rent for a year.",
        "May I add the plugin? If you skip it, the site still works for current members.",
        "The roof leak remains until the repair crew comes.",
        "On hold since Tuesday: the move to the new office.",
        "The audit is finished. Nothing is asked of you.",
        "The question is withdrawn. Nothing to answer.",
        "FYI the venue changed its opening hours.",
        "My plan, already under way: one draft, one review.",
        "I'm having the contract checked now. Do you approve the price?",
        "The first two chapters are edited. Next session: chapter three.",
        "Two faults are left, and each has its own ticket.",
        "Yes, there is a remedy for each fault. I will send the figures on Friday.",
    ],
)
def test_what_follows_without_an_answer_is_read(text):
    assert _says_what_happens(text)


@pytest.mark.parametrize(
    "text",
    [
        "Which frame do you prefer, oak or brass? The painting stays as it is in either case.",
        "**Should I run the survey once the office is open?** It takes an hour.",
        'The clerk wrote: "no form was attached, so nothing happens". Who should call her?',
        "The script refuses unless file names match the list.",
        "Which colour?\nblue: paint it blue [cheap]\ngrey: leave it grey until you decide [free, but dull]",
        "ok: the list is fine, I will add the items myself [easy: one word]",
        "The complaint filed for case 12 was read.",
    ],
)
def test_an_offered_answer_a_quotation_or_a_question_is_not_what_follows(text):
    assert not _says_what_happens(text)


@pytest.mark.parametrize(
    "text, kind",
    [
        ("Name the villain. You can use any language you like.", "may"),
        ("If the names are missing, you may invent them.", "may"),
        ("Plan a picnic (add a game if needed).", "left open"),
        ("Write me a toast, and feel free to be rude.", "invitation"),
        ("Roughly how tall is it? It is okay to guess.", "impersonal leave"),
        ("List ten rivers. Any order is fine.", "impersonal leave"),
        ("Draw a floor plan. A rough sketch will do.", "impersonal leave"),
        ("Plan the route. The stops are up to you.", "free choice"),
        ("Give me a recipe with whatever you prefer.", "free choice"),
        ("I don't mind if it is long.", "free choice"),
        ("Add an animal to the story. You pick which one.", "free choice"),
        ("I have no preference for the colour.", "free choice"),
        ("Do not hesitate to ask.", "invitation"),
    ],
)
def test_what_the_reader_is_left_free_to_do_is_a_permission(text, kind):
    part = read_parts(text)["permission"]
    assert part["stated"], text
    assert kind in {m["marker"] for m in part["markers"]}
    assert all(text[m["at"] :].startswith(m["phrase"]) for m in part["markers"])


@pytest.mark.parametrize(
    "text, kind",
    [
        ("Write a song. It doesn't have to rhyme.", "no duty"),
        ("You don't need to cite anything.", "no duty"),
        ("Summarise it. No need to explain.", "no duty"),
        ("The order does not matter.", "no duty"),
        ("It is fine if you can't find all of them.", "no duty"),
        ("Don't worry about the spelling.", "worry lifted"),
        ("Never mind, I found it.", "withdrawn"),
        ("Forget my last question.", "withdrawn"),
        ("Leave the tests for now.", "withdrawn"),
        ("Thanks, that will be all.", "enough"),
        ("No, I do not have any other questions.", "enough"),
        ("I have nothing else to add.", "enough"),
        ("We don't have to use words, moves are enough.", "no duty"),
    ],
)
def test_what_the_reader_is_freed_from_is_a_release(text, kind):
    part = read_parts(text)["release"]
    assert part["stated"], text
    assert kind in {m["marker"] for m in part["markers"]}
    assert all(text[m["at"] :].startswith(m["phrase"]) for m in part["markers"])


@pytest.mark.parametrize(
    "text",
    [
        "Can you write a poem?",  # a request
        "Am I allowed to park here?",  # the subject
        "Staff may leave at five.",  # someone else's freedom
        "Do I have to pay tax on a gift?",
        "Do not use jargon.",  # a prohibition takes freedom away
        "You may not use emojis.",
        "You can speak French, right?",  # ability
        "You may be confused.",  # likelihood
        "If you want to find the chords, you can use an app.",  # advice on a means
        "Explain it so you can check the sum.",  # a subordinate clause
        "You don't have to be so rude.",  # a reproach
        'Translate "you can sit anywhere" into Dutch.',  # a quotation
        "Pack gloves, a scarf, batteries if needed.",  # a list of things
    ],
)
def test_ability_a_question_a_ban_or_another_s_freedom_is_neither(text):
    r = read_parts(text)
    assert not r["permission"]["stated"], r["permission"]
    assert not r["release"]["stated"], r["release"]
    assert "permission" not in r["line"] and "release" not in r["line"]


def test_a_denied_possibility_and_a_denied_necessity_are_told_apart():
    ban = read_parts("You may not cite sources.")
    freed = read_parts("You need not cite sources.")
    assert not ban["permission"]["stated"] and not ban["release"]["stated"]
    assert freed["release"]["stated"] and not freed["permission"]["stated"]
    assert freed["line"].endswith('release: stated ("You need not")')


@pytest.mark.parametrize("text", ["and then ok well so " * 3000, "x " * 20000, "the " * 5000 + "is fine"])
def test_a_long_run_without_a_break_is_read_quickly(text):
    started = time.perf_counter()
    read_permission(text)
    read_release(text)
    assert time.perf_counter() - started < 2
