"""DBA-01 data loading: TechWolf anonymous working histories -> long format + prediction problems.

Prediction problem (follows Decorte et al., 2023): for history (ex_1..ex_N), each ex_i (i>=2) gives one problem:
predict ESCO occupation of ex_i from ex_1..ex_{i-1} only. Nothing from ex_i or later enters the input.
"""
import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(ROOT, "data", "raw", "techwolf")
MAXEXP = 17


def parse_mmyyyy(s):
    """'10/2004' -> 2004 + 9/12 (decimal years). 'current' / NaN -> NaN (we do NOT impute)."""
    if not isinstance(s, str) or "/" not in s:
        return np.nan
    m, y = s.split("/")
    return int(y) + (int(m) - 1) / 12.0


def load_long():
    frames = []
    for split in ["train", "validation", "test"]:
        d = pd.read_csv(os.path.join(RAW, f"{split}.csv"))
        d["split"] = split
        frames.append(d)
    wide = pd.concat(frames, ignore_index=True)
    rows = []
    for _, r in wide.iterrows():
        for i in range(MAXEXP):
            if pd.isna(r.get(f"ESCO_uri_{i}")):
                continue
            rows.append(dict(history_id=str(r.identifier), split=r.split, industry=r.industry, order=i,
                             title=str(r[f"title_{i}"]) if pd.notna(r[f"title_{i}"]) else "",
                             description=str(r[f"description_{i}"]) if pd.notna(r[f"description_{i}"]) else "",
                             start_raw=r[f"start_{i}"], end_raw=r[f"end_{i}"],
                             start=parse_mmyyyy(r[f"start_{i}"]), end=parse_mmyyyy(r[f"end_{i}"]),
                             is_current=(str(r[f"end_{i}"]).strip().lower() == "current"),
                             occ=r[f"ESCO_uri_{i}"], occ_title=r[f"ESCO_title_{i}"]))
    long = pd.DataFrame(rows)
    long["order"] = long.groupby("history_id")["order"].rank(method="first").astype(int) - 1
    return long


def build_problems(long):
    """One row per (history, target position >= 1). Returns list of dicts with the prior experiences."""
    probs = []
    for hid, g in long.sort_values(["history_id", "order"]).groupby("history_id", sort=False):
        g = g.reset_index(drop=True)
        for i in range(1, len(g)):
            prior = g.iloc[:i]
            tgt = g.iloc[i]
            last = prior.iloc[-1]
            tenure_last = (last.end - last.start) if pd.notna(last.end) and pd.notna(last.start) else np.nan
            gap = (tgt.start - last.end) if pd.notna(tgt.start) and pd.notna(last.end) else np.nan
            first_start = prior.start.min()
            career_years = (last.end if pd.notna(last.end) else last.start) - first_start if pd.notna(first_start) else np.nan
            probs.append(dict(history_id=hid, split=g.split[0], industry=g.industry[0], target_pos=i,
                              target=tgt.occ, prior_occs=list(prior.occ), prior_titles=list(prior.title),
                              prior_desc=list(prior.description), n_prior=i,
                              tenure_last=tenure_last, gap_before_target=gap, career_years=career_years,
                              target_is_last=(tgt.occ == last.occ),
                              target_in_history=(tgt.occ in set(prior.occ))))
    return pd.DataFrame(probs)
