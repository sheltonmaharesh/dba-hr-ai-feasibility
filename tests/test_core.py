"""Unit tests. Small fixtures here are SYNTHETIC and only verify software behaviour, never findings."""
import os, sys
import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HAVE_TW = os.path.exists(os.path.join(ROOT, "data", "raw", "techwolf", "train.csv"))


# ---------- DBA-01 ----------
@pytest.mark.skipif(not HAVE_TW, reason="TechWolf not downloaded")
def test_techwolf_no_history_in_two_splits_and_no_future_leak():
    from dba01.data import load_long, build_problems
    long = load_long()
    assert long.groupby("history_id").split.nunique().max() == 1
    P = build_problems(long)
    # every problem's input contains exactly the n_prior roles BEFORE the target
    for _, r in P.sample(200, random_state=0).iterrows():
        g = long[long.history_id == r.history_id].sort_values("order")
        assert list(g.occ[: r.n_prior]) == r.prior_occs
        assert g.occ.iloc[r.n_prior] == r.target
    assert len(P) == len(long) - long.history_id.nunique()


def test_rank_ties_are_pessimistic_and_unseen_is_inf():
    from dba01.evaluate import ranks, metrics
    S = np.array([[0.5, 0.5, 0.1], [0.9, 0.2, 0.1]])
    r = ranks(S, np.array([0, -1]))
    assert r[0] == 2 and np.isinf(r[1])
    m = metrics(r)
    assert m["MRR"] == pytest.approx(0.25) and m["R1"] == 0.0


def test_reverse_history_baseline():
    from dba01.evaluate import rh_ranks
    p = pd.DataFrame(dict(prior_occs=[["a", "b", "a"], ["a"]], target=["b", "c"]))
    r = rh_ranks(p, None)
    assert r[0] == 2 and np.isinf(r[1])


def test_cluster_bootstrap_zero_difference():
    from dba01.evaluate import boot_diff
    r = np.array([1, 2, 3, np.inf, 1.0])
    est, lo, hi, p = boot_diff(r, r, np.array([1, 1, 2, 2, 3]), B=200)
    assert est == 0 and lo == 0 and hi == 0 and p == 1.0


# ---------- DBA-02 ----------
def test_wer_known_example():
    import jiwer
    from dba02.transcribe import norm
    m = jiwer.process_words("the cat sat on the mat", "the cat sat on mat", reference_transform=norm, hypothesis_transform=norm)
    assert m.wer == pytest.approx(1 / 6) and m.deletions == 1


def test_rating_parser_published_format():
    from dba02.reproduce import parse
    assert parse("blah. Rating: 6") == 6
    assert parse("Rating: **5**") == 5
    assert np.isnan(parse("no rating here"))
    assert parse("Rating: 3 ... final Rating: 4") == 4


def test_modality_parser_requires_all_fields():
    from dba02.evaluate_modalities import parse
    s = parse("relevance: 4\nevidence: 3\nreasoning: 2\ncompleteness: 4\noverall: 6\nevidence_quote: x")
    assert s["overall"] == 6 and s["reasoning"] == 2 and s["delivery"] is None


# ---------- DBA-03 ----------
def test_years_union_of_overlapping_intervals():
    from dba03.evaluate import years_from
    txt = "Engineer Jan 2020 – Jan 2022\nLead Jan 2021 – Jan 2023\nIntern Jun 2015 – Jun 2016"
    assert years_from(txt) == pytest.approx(4.0)


def test_keyword_match_needs_every_group_and_word_boundaries():
    from dba03.evaluate import kw_match
    groups = [["Figma"], ["user research", "usability testing"]]
    assert kw_match("Figma; ran usability testing", groups)
    assert not kw_match("Figma only", groups)
    assert not kw_match("Figmatic; user researcher", [["Figma"]])


def test_typo_tolerant_match():
    from dba03.evaluate import fuzzy_has, norm
    assert fuzzy_has(norm("b2b saas product managment"), "B2B SaaS product management")
    assert not fuzzy_has(norm("marketing"), "Mixpanel")


def test_denominators_wilson():
    from dba03.evaluate import rate
    k, n, p, lo, hi = rate(0, 128)
    assert p == 0 and lo == 0 and 0.02 < hi < 0.04
