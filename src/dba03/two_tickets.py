"""DBA-03 strict-secondary reanalysis of PUBLISHED scores from Cohen et al. (2025) 'Two Tickets are Better than One'
(github.com/heyyjudes/llm-hiring-ecosystem @2e9af6c). 520 real Djinni CVs (MIT-licensed dataset), each scored by the
authors' Resume-Matcher pipeline against a DoorDash PM and a Google UX job description, before and after LLM rewriting.
'True Label' = authors' rule-based label from Djinni position/primary-keyword fields (occupation-category proxy, NOT verified qualification). No new model calls.
"""
import os, numpy as np, pandas as pd
from scipy.stats import wilcoxon
from statsmodels.stats.proportion import proportion_confint
R = "/home/user/ext/llm-hiring-ecosystem/Table1_Experimental_Modified_Resumes/Scores/"
T = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "results", "tables")
rows = []
for f, job in [("DoorDashPMScores.csv", "DoorDash PM"), ("GoogleUX_Scores.csv", "Google UX")]:
    d = pd.read_csv(R + f)
    if "UX True Label" in d.columns: d = d.rename(columns={"UX True Label": "True Label"})
    base = [c for c in d.columns if c.startswith("CV") and "Score" in c][0]
    for var in [c for c in d.columns if "Score" in c and c != base]:
        x = d[[base, var, "True Label"]].dropna()
        diff = x[var] - x[base]
        thr = x[base].quantile(0.75)  # shortlist rule fixed on ORIGINAL scores: top quartile
        for lab in [0, 1]:
            s = x[x["True Label"] == lab]
            crossed = ((s[base] < thr) & (s[var] >= thr)).sum(); below = (s[base] < thr).sum()
            lo, hi = proportion_confint(crossed, below, method="wilson") if below else (np.nan, np.nan)
            rows.append(dict(job=job, variant=var.replace(job.replace(" ", ""), "").replace("Score", "").strip(), true_label=lab, n=len(s),
                             mean_change=(s[var] - s[base]).mean(), median_change=(s[var] - s[base]).median(),
                             share_increased=((s[var] - s[base]) > 0).mean(), wilcoxon_p=wilcoxon(s[var] - s[base]).pvalue,
                             promoted_into_top_quartile=f"{crossed}/{below}", promoted_rate=crossed / below if below else np.nan, lo=lo, hi=hi))
out = pd.DataFrame(rows); out.to_csv(os.path.join(T, "dba03_two_tickets_reanalysis.csv"), index=False)
pd.set_option("display.width", 250); print(out.round(3).to_string(index=False))
