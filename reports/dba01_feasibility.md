# DBA-01 Feasibility Report: Temporal career evidence and next-role matching

**Status:** pilot executed 18 Dec 2026. Exploratory, pre-proposal feasibility work, not approved dissertation data.

## 1. Business problem and population
Talent-matching and internal-mobility tools rank occupations or roles for a person from their career history. The claim to be tested was that *order* and *timing* (recency, tenure, gaps) add evidence beyond *which* roles a person held. Population: résumé-derived career histories in two public corpora. TechWolf is English-language, 24 industries, provenance not documented beyond "extracted from resumes". JobHop v2 covers Flemish VDAB jobseekers. Neither corpus is representative of any employer's workforce.

## 2. Literature evidence and gap
- Decorte et al. (2023, RecSys in HR, CEUR 3490) define the task on TechWolf. They state that they "left out the period and duration of work experiences … interesting to include in future work". That was the original gap.
- **The gap is now largely closed.** Johary, Bied, Mara & De Bie (2026), *STEP* (arXiv 2607.11722), model time intervals between jobs (time-decay GRU) on JobHop/JobHop v2 and four benchmarks. Their own ablation removing time-decay changes R@10 by only −0.16 pp (41.24 → 41.08) on JobHop v2.
- Remaining open area: decision governance for HR (evidence traceability, uncertainty, career switchers). This is a framing gap, not an empirical modelling gap.

## 3. Data
See `reports/dataset_audit.csv`.
- **TechWolf:** 2,164 histories, 9,919 experiences, 7,755 prediction problems (published split: 6,192 / 740 / 823). Dates exist for all roles. 1,707 roles are "current". 12.0% of roles overlap the previous one. One start date is 1753 (data error). There are no skill labels, so **H2 (evidence-linked skill attribution) cannot be tested without a manufactured ground truth**. It was not tested.
- **JobHop v2:** 355k trajectories with codes and quarter dates, no text. 3.7% of rows lack a start date and were dropped. 6.9% of codes are "unknown" (kept in history, never a target). The column names in the dataset card differ from those in the files.
- Base rates (TechWolf test): the next occupation equals the last one in 17.0% of problems and appears anywhere in the history in 26.5%. **73.5% of problems are moves to an occupation never held before.**

## 4. Hypotheses, design and measures
- H1₀: an order/time-aware representation does not improve held-out ranking over an orderless representation of the same information.
- Task: rank all 1,155 ESCO occupations in TechWolf, or the top 800 codes in JobHop (89% target coverage), for the next role, using only the earlier roles.
- Models: reverse history (published baseline), popularity, Markov(last), description-centroid TF-IDF (flat vs recency-weighted), and conditional-logit rankers with nested feature sets: ORDERLESS ⊂ ORDER ⊂ TIME. Ranker weights are trained on out-of-fold base scores (5-fold GroupKFold by history), so no base model scores its own training rows. Target start date is **not** used as a feature, because that would leak the future.
- Negative control: test histories with role order randomly shuffled.
- Inference: paired cluster bootstrap over histories/resumes (B = 2,000), Holm correction across planned contrasts.

## 5. Commands run
```
python src/common/download.py techwolf jobhop
python src/dba01/eda.py
python src/dba01/evaluate.py      # TechWolf, ~80 s on 4 CPU cores
python src/dba01/jobhop.py        # JobHop v2, ~100 s
pytest -q tests                   # 11 passed
```

## 6. Results
**Replication.** Reverse-history baseline: MRR 0.2124, R@5 26.37%, R@10 26.49%. Decorte et al. report 0.211, 26.37% and 26.49%. This is exact.

**TechWolf test (n = 823 problems, 227 histories)**

| Model | MRR | R@1 | R@10 |
|---|---:|---:|---:|
| Reverse history | 0.212 | 17.0% | 26.5% |
| Markov(last) | 0.218 | 14.7% | 34.1% |
| Text, flat | 0.263 | 17.0% | 45.8% |
| Text, recency-weighted | 0.271 | 17.4% | 46.3% |
| Ranker ORDERLESS | 0.284 | 18.4% | 48.1% |
| Ranker ORDER | 0.287 | 18.8% | 47.0% |
| Ranker TIME | 0.287 | 19.0% | 46.9% |

Note: the candidate set here is 1,155 occupations, versus 3,007 in the paper. The absolute numbers are therefore not comparable to their hybrid model (MRR 0.274), except for the reverse-history baseline, which is unaffected by the candidate set.

| Contrast (MRR) | Δ | 95% CI | Holm p |
|---|---:|---|---:|
| ORDER − ORDERLESS | +0.003 | −0.005 to +0.012 | 1.00 |
| TIME − ORDER | +0.000 | −0.005 to +0.005 | 1.00 |
| TIME − reverse history | +0.075 | +0.057 to +0.093 | 0.004 |
| Text recency − text flat | +0.008 | −0.002 to +0.019 | 0.49 |
| ORDER − ORDER shuffled | +0.007 | +0.000 to +0.013 | 0.23 |

**JobHop v2 test (n = 32,964 problems from 8,000 resumes).** ORDER − ORDERLESS = +0.0050 MRR (95% CI 0.0040 to 0.0059, Holm p = .003). TIME − ORDER = +0.0009 (0.0002 to 0.0016, p = .016). For moves to a new occupation, TIME − ORDER = +0.0002 (p = .13).

**Interpretation.** H1₀ is not rejected on TechWolf. On JobHop v2 it is rejected statistically, but the effect is about 2% relative (0.225 → 0.231 MRR), which is practically negligible. That is consistent with STEP's −0.16 pp ablation. The signal is in *what* people did (role descriptions, set of occupations), not *when*. Every model is poor at the HR-relevant case of moving to a new occupation: MRR is about 0.10 on TechWolf and about 0.07 on JobHop.

## 7. Organisational implications
For HR leaders: adding sequence or tenure modelling to a mobility recommender is unlikely to change recommendations in a material way. Effort is better spent on role-description quality and on the switcher case. Every model is anchored on "stay or return", which risks reinforcing incumbency in internal mobility. That is a governance issue, not a modelling win.

## 8. What this does NOT show
It does not show job suitability or performance, skill truth, or résumé honesty. A next observed job is a proxy label shaped by labour-market access. Nothing here concerns protected groups.

## 9. Recommendation: **No-Go as framed; Revise only if reframed**
The temporal-modelling contribution is not supported empirically and is already covered by STEP (2026). A possible revision: "Why do career-path recommenders fail on occupational switchers, and what governance should apply when they are used for internal mobility?", using JobHop v2 as secondary data. Novelty and DBA fit would need a fresh literature check. Highest-value next task: a literature scan on fairness and incumbency in career recommenders before investing further.
