"""Adversarial substring-collision, SA-Rand, negative-number, and None-response canary tests for evalkit."""

from __future__ import annotations

from score import extract_dates, extract_numbers, matches, score_response


def test_short_phrase_does_not_false_match_inside_unrelated_word():
    # "cat" must NOT match "educate"; "us" must NOT match "focus"
    assert matches("We educate institutional trustees.", "cat") is False
    assert matches("Our focus is South African equities.", "us") is False
    assert matches("The cat sat on the mat.", "cat") is True
    assert matches("anything", "") is False


def test_sa_rand_space_grouped_negative_numbers_and_abbreviated_dates():
    assert extract_numbers("Return was -5.2% on R 1 250 000.") == {-5.2, 1250000.0}
    assert matches("Total NAV is R 1 250 000.", "R1,250,000") is True
    assert matches("Quarterly active return was -2.5%.", "-2.5") is True
    assert (1943, 6, 2) in extract_dates("Signed on 2 Jun 1943.")


def test_none_response_scored_wrong_without_crashing():
    res = score_response({"answer": "R1,250,000"}, None)
    assert res["label"] == "wrong"
    assert res["points"] == 0.0
