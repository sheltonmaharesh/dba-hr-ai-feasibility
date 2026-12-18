# Comparative decision: three HR-AI DBA topics

Prepared 18 Dec 2026 from executed pilots (code: github.com/sheltonmaharesh/dba-hr-ai-feasibility). The weights are the brief's *proposed* weights, not Walsh College policy. Every rating cites the pilot or source behind it.

## Summary table

| Topic | Real-problem evidence | Data access confirmed | Independent n | Primary measured result | Uncertainty | Novelty | Recommendation |
|---|---|---|---:|---|---|---|---|
| DBA-01 Career timing | Moderate: recommenders exist; no harm evidence found | Yes (TechWolf, JobHop v2, CC BY) | 227 histories; 8,000 resumes | Order + timing add +0.003 MRR on TechWolf (n.s.) and +0.006 on JobHop v2 | CI ±0.01 MRR (TechWolf); ±0.001 (JobHop) | Low: STEP (2026) already models timing | **No-Go as framed** |
| DBA-02 Accent in AI interview scoring | Strong in controlled studies (EMNLP 2026); real-world use not quantified | Yes for synthetic voices; human corpus gated | 30 voices (6 per accent) | Audio-input content scores 0.38 to 0.42 lower for Chinese, Indian and Nigerian voices; gap vanishes with ASR transcripts | Voice-bootstrap CI e.g. −0.60 to −0.23; Holm p ≈ .008 | High: no fixed-model audio/ASR/reference comparison found | **Go (primary)** |
| DBA-03 AI-enhanced résumés | Moderate to strong: ~1% hidden injections in 200K real résumés (USENIX Sec 2026) | Yes (Zenodo CC BY vendor benchmark; Two Tickets scores, licence missing) | 400 synthetic CVs / 128 cheater pairs; 520 real CVs | ATS-like keyword screen shortlists 81% of cheaters; evidence rule cuts this to 18% with recall 66% (vs 60%) | Wilson CI 12 to 26% | Medium: manipulation effects are known; the assurance trade-off is less studied | **Go (alternative), needs confirmatory benchmark** |

## Weighted scoring (0 to 5 per criterion; total out of 100)

| Criterion (weight) | DBA-01 | DBA-02 | DBA-03 |
|---|---|---|---|
| Organisational problem established (20) | 3: mobility recommenders are used, but we found no evidence of documented harm from ignoring timing | 4: replicated published delivery penalties plus a new content-score gap; industry prevalence of audio-LM scoring not verified | 4: real-world prevalence about 1% (Zhang et al. 2026) plus controlled studies |
| Accessible, appropriate secondary data (25) | 4: two large CC BY corpora, downloaded and hashed | 3: synthetic voices only (30); human corpus gated and needs approval | 3: vendor-authored synthetic benchmark (COI); Two Tickets repo has no licence |
| Measurability and design (20) | 3: next job is a proxy label, not suitability | 4: matched content, within-clip pairing, validity gate; ceiling effect present | 4: frozen answer key and paired McNemar; rules written after viewing data |
| Research gap / novelty (15) | 1: closed by STEP 2026 | 4: three-condition design not found in the literature | 3: governance trade-off is open; the manipulation effect itself is known |
| Actionability for HR (15) | 2: the result is "don't bother", plus switcher failure | 4: transcribe-then-score policy and disfluency monitoring | 5: evidence, visibility and review policy with quantified workload |
| Ethics / reproducibility (5) | 5 | 4 (synthetic voices; API model may change) | 4 (synthetic CVs; vendor COI) |
| **Weighted total** | **58** | **75** | **75** |

Scores were computed as rating / 5 × weight. **DBA-02 and DBA-03 tie at 75.** Tie-break, by evidence rather than taste:
- DBA-02's central result comes from a design with a passed validity gate, a pre-specified within-clip contrast and an untouched dataset. It is therefore closer to confirmatory than DBA-03.
- DBA-03's rules were tuned after seeing the benchmark, and that benchmark was built by a vendor that evaluates its own product.

## DBA vs master's-capstone suitability
- **DBA-01** risks being a modelling exercise with a null result and no organisational decision attached. That is capstone-shaped.
- **DBA-02** fits a DBA when framed as a *process-design decision*: which input modality and controls an organisation should use in AI-assisted oral screening, judged by procedural and organisational justice, with ML as the measurement instrument.
- **DBA-03** fits a DBA when framed as *screening assurance* (signalling theory, information asymmetry), trading manipulation resistance against false flags and reviewer workload. Avoid "detecting cheaters".

## Recommendation
1. **Primary: DBA-02**, reframed as "Input modality and governance controls for accent-fair AI-assisted interview screening".
   - Next: replicate with 2 to 3 assessor models and repeated runs (needs a small paid API budget, about US$5 to 20, which requires your approval);
   - add varying-quality answers to break the score ceiling;
   - get written Walsh guidance on whether model outputs on public data count as secondary data.
2. **Alternative: DBA-03**, only if a second, non-vendor benchmark can be found for a frozen-rule confirmatory test.
3. **Drop DBA-01** as framed. It could be revised to "career recommenders and occupational switchers", but that needs a fresh novelty check.

## Not established by any pilot
- Real employer practice, applicant outcomes or discrimination.
- Industry-wide fraud rates.
- ROI.
- Performance of commercial screening products.

All three pilots use derived model outputs on public data. Until Walsh College confirms that this counts as secondary data, the strict published-data-only fallbacks are: the Stage 1 re-analysis for DBA-02 and the Two Tickets re-analysis for DBA-03.
