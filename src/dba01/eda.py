"""DBA-01 EDA: schema, counts, missingness, ordering checks, stay/switch base rates. Writes tables + figures."""
import os, sys, json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dba01.data import load_long, build_problems, ROOT

T = os.path.join(ROOT, "results", "tables"); F = os.path.join(ROOT, "results", "figures")

long = load_long()
probs = build_problems(long)
out = {}
out["histories_by_split"] = long.groupby("split").history_id.nunique().to_dict()
out["experiences_by_split"] = long.groupby("split").size().to_dict()
out["problems_by_split"] = probs.groupby("split").size().to_dict()
out["n_industries"] = int(long.industry.nunique())
out["n_distinct_occ"] = int(long.occ.nunique())
out["n_distinct_target_occ_test_unseen_in_train"] = int(len(set(probs[probs.split == "test"].target) - set(long[long.split == "train"].occ)))
out["share_test_targets_unseen_in_train"] = float((~probs[probs.split == "test"].target.isin(set(long[long.split == "train"].occ))).mean())
out["missing_start"] = float(long.start.isna().mean())
out["missing_end_excl_current"] = float((long.end.isna() & ~long.is_current).mean())
out["current_roles"] = int(long.is_current.sum())
out["empty_description"] = float((long.description.str.strip() == "").mean())
out["description_words_median"] = float(long.description.str.split().str.len().median())
# chronological ordering check: is start non-decreasing within history?
srt = long.sort_values(["history_id", "order"])
dif = srt.groupby("history_id").start.diff()
out["share_start_decreasing_vs_previous_role"] = float((dif < 0).mean())
out["share_overlapping_roles"] = float(((srt.start - srt.groupby("history_id").end.shift()) < 0).mean())
out["year_min"] = float(long.start.min()); out["year_max"] = float(long.start.max())
out["dup_identifier_across_splits"] = int(long.groupby("history_id").split.nunique().gt(1).sum())
# exact duplicate descriptions across splits (leakage risk)
tr = set(long[long.split == "train"].description.str.strip()); te = long[long.split == "test"].description.str.strip()
out["test_descriptions_exactly_in_train"] = float(te[te != ""].isin(tr).mean())
# base rates on test problems
tp = probs[probs.split == "test"]
out["test_target_equals_last_occ"] = float(tp.target_is_last.mean())
out["test_target_in_history_any"] = float(tp.target_in_history.mean())
out["test_target_new_occ"] = float((~tp.target_in_history).mean())
out["tenure_last_years_median"] = float(probs.tenure_last.median())
out["gap_before_target_years_median_EDA_ONLY"] = float(probs.gap_before_target.median())
out["share_gaps_gt_6mo_EDA_ONLY"] = float((probs.gap_before_target > 0.5).mean())
json.dump(out, open(os.path.join(T, "dba01_eda_summary.json"), "w"), indent=2)
print(json.dumps(out, indent=2))

ind = long.groupby(["industry"]).history_id.nunique().sort_values()
ind.to_csv(os.path.join(T, "dba01_histories_by_industry.csv"))
fig, ax = plt.subplots(1, 3, figsize=(15, 4))
long.groupby("history_id").size().value_counts().sort_index().plot.bar(ax=ax[0], color="#4C72B0")
ax[0].set_xlabel("experiences per history"); ax[0].set_ylabel("histories (n=%d)" % long.history_id.nunique())
probs.tenure_last.clip(upper=15).plot.hist(bins=30, ax=ax[1], color="#4C72B0")
ax[1].set_xlabel("tenure in last prior role (years, clipped at 15)"); ax[1].set_ylabel("prediction problems (n=%d)" % len(probs))
rates = probs.groupby("n_prior").agg(stay=("target_is_last", "mean"), n=("target", "size"))
rates = rates[rates.n >= 30]
ax[2].plot(rates.index, rates.stay, marker="o", color="#4C72B0")
ax[2].set_xlabel("number of prior roles (groups with n>=30)"); ax[2].set_ylabel("share next occ = last occ")
ax[2].set_ylim(0, 1)
plt.tight_layout(); plt.savefig(os.path.join(F, "dba01_eda.png"), dpi=130)
