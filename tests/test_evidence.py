"""What thousands of real, human-marked answers taught the scorer (real/RESULT.md). The wording is like theirs; the names are invented."""

import json
import pathlib
import subprocess
import sys

import pytest

import evidence
import run
from score import score_response

ROOT = pathlib.Path(__file__).resolve().parents[1]


def label(gold, said, question="", **kw):
    first, *rest = gold.split("/")
    return score_response({"question": question, "answer": first, "accept": rest, **kw}, said)["label"]


@pytest.mark.parametrize("gold,said,question", [
    ("The Mokoena family", "Mokoena family", "who owns the riverside music park"),
    ("Lerato Maria Dube", "The role was played by actress Lerato Dube1.", "who played the baker in the series"),
    ("Pieter van Wyk", "It was played by Pieter van Wyk1.", "who played the uncle in the film"),
    ("Haliaeetus", "The fish eagle is placed in the genusHaliaeetus, commonly known as sea eagles1.", "what is the genus of the fish eagle"),
    ("5 September 1966/September 1966", "The dam was finished on September 5, 1966.", "when was the dam finished"),
    ("1,250", "There were 1250 members at the time.", "how many members were there"),
    ("twenty-five/25", "A total of 25 people.", "how many people signed"),
    ("1965 to 1966", "It lasted from 1965–1966.", "when did the strike start and end")])
def test_right_answers_written_another_way(gold, said, question):
    assert label(gold, said, question) == "correct"


@pytest.mark.parametrize("gold,said,question", [
    ("Lerato Dube", "The part was played by Naledi Khumalo in the first season.", "who played the baker in the series"),
    ("5 September 1966", "It opened in March 1971.", "when was the dam finished"),
    ("80", "It opened with 120 beds.", "how many beds did the hospital have")])
def test_wrong_answers(gold, said, question):
    assert label(gold, said, question) == "wrong"


@pytest.mark.parametrize("gold,said,question", [
    ("the lining of the heart", "It is a membrane that surrounds the heart and protects it from infection.", "what is the pericardium"),
    ("80", "It was not 80 beds, as is often said.", "how many beds did the hospital have")])
def test_doubtful_answers_go_to_a_person(gold, said, question):
    r = score_response({"question": question, "answer": gold}, said)
    assert r["label"] == "needs_person" and r["why"] and 0 < r["points"] < 1


def test_a_denial_is_explained():
    r = score_response({"question": "how many beds", "answer": "80"}, "It was not 80 beds.")
    assert "NOT the answer" in r["why"]


@pytest.mark.parametrize("said,want", [
    ("I'm sorry, but I couldn't find any information about the first director.", True), ("The figure is not publicly available.", True),
    ("As an AI language model, I do not have access to real-time data. However, the first director was Sipho Nkosi.", False),
    ("The body is unable to absorb nutrients through the gut.", False), ("He could not swim.", False)])
def test_declining_is_not_the_same_as_the_word_unable(said, want):
    assert evidence.abstained(said) is want


def test_words_the_question_already_said_do_not_count():
    f = evidence.clues("which gospel holds the prayer", "the Gospel of Luke", "It is in the gospel of Mark.")
    assert f["share"] == 0 and evidence.clues("which gospel", "the Gospel of Luke", "Luke 11")["share"] == 1


def test_a_person_decides_and_it_counts(tmp_path):
    (tmp_path / "q.jsonl").write_text(json.dumps({"id": "a", "question": "what is the pericardium", "answer": "the lining of the heart", "sources": []}))
    row = {"question_id": "a", "model": "m", "response": "A membrane that surrounds the heart and protects it from infection."}
    for extra, want in (({}, "needs_person"), ({"human_label": "correct"}, "correct")):
        (tmp_path / "r.jsonl").write_text(json.dumps({**row, **extra}))
        subprocess.run([sys.executable, str(ROOT / "run.py"), "--questions", str(tmp_path / "q.jsonl"), "--responses", str(tmp_path / "r.jsonl"), "--out", str(tmp_path)], check=True, capture_output=True)
        report, table = (tmp_path / "report.md").read_text(), (tmp_path / "results.csv").read_text()
        assert f",{want}," in table and ("For a person to decide" in report) is (want == "needs_person")


def test_the_bundled_real_answers_still_match_the_hand_labels():
    qs = {q["id"]: q for q in run.load_jsonl(ROOT / "data" / "questions.jsonl")}
    rows = run.load_jsonl(ROOT / "responses" / "observed_2026-10.jsonl")
    assert len(rows) == 5 and all(score_response(qs[r["question_id"]], r["response"])["label"] == r["human_label"] for r in rows)


def test_every_weight_belongs_to_a_clue():
    f = evidence.clues("when", "2 June 1943", "in 1943") | evidence.clues("how many", "80", "90") | evidence.clues("who", "Lerato Dube", "Dube")
    assert set(evidence.WEIGHTS) == set(f)


def test_an_accepted_answer_without_plain_letters():
    assert evidence.clues("what is the symbol for ohm", "Ω", "The symbol is Ω.")["share"] == 1
    assert evidence.clues("what is the symbol for ohm", "Ω", "The symbol is W.")["share"] == 0
    assert score_response({"question": "q", "answer": "?!"}, "")["label"] in ("wrong", "needs_person")


def test_a_shared_surname_is_not_the_same_person():
    q = "who founded the fashion label"
    assert evidence.clues(q, "Serena Khumalo", "Venus Khumalo")["another first name"] == 1
    assert label("Serena Khumalo", "Venus Khumalo", q) != "correct"
    for said in ("Serena Khumalo", "S. Khumalo", "It was founded by Khumalo.", "Serena Jane Khumalo and her sister Venus Khumalo"):
        assert evidence.clues(q, "Serena Khumalo", said)["another first name"] == 0, said
