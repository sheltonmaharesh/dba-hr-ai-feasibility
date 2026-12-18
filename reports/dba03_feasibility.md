# DBA-03 Feasibility Report: AI-enhanced résumés, unsupported claims and screening reliability

**Status:** pilot executed 18 Dec 2026. Exploratory: the rules were written after inspecting benchmark CVs, so these results are not confirmatory.

## 1. Business problem and population
Applicants can now cheaply generate keyword-optimised or deceptive résumé content: hidden text, pasted job ads, keyword walls, and listed skills that their career does not show. Screening systems may reward this wording instead of the evidence behind it. HR needs controls that keep legitimate presentation intact, block unsupported claims, and avoid falsely flagging honest people.

The population covered by the evidence:
- (a) a synthetic benchmark of 400 CVs for 4 fictional jobs;
- (b) 520 real Djinni (Ukraine) tech CVs with published LLM-rewritten variants.

## 2. Literature evidence and gap
- **Real-world prevalence (independent of benchmarks):** Zhang et al. (USENIX Security 2026) analysed about 200K real résumés from a recruiting platform. About 1% contained hidden prompt injections, rising over the last 1 to 2 years, and more than 90% did not use explicit instructions. This is the strongest evidence that the problem is real, though it is small in absolute terms.
- Baxi, Xu, Jiang & Jasin (Findings of ACL 2026): self-promotional injected text improves LLM ranking when manipulation is rare and quality differences are small, and the effect diminishes as manipulation becomes common.
- Cohen et al. (ICML 2025), *Two Tickets are Better than One*: LLM-rewritten résumés gain screening scores, and the authors propose re-manipulating every résumé so that outcomes become group-independent.
- Basir & Zahin (Zenodo 2026): a vendor benchmark with a frozen key. Their LLM matcher (Formzed) shortlisted 0/128 cheaters, while OpenCATS shortlisted 78/128. This comes with a declared conflict of interest.
- **Gap that survives:** demonstrating that text manipulation moves scores is already done. What remains open is organisational: (i) the trade-off between evidence requirements, false flags on honest candidates, and reviewer workload; (ii) how parse failures (scans, images) interact with integrity controls; (iii) governance of LLM screeners against manipulation. No independent, non-vendor validation of these trade-offs was found.

## 3. Data (see `reports/dataset_audit.csv`)
- **Zenodo benchmark:** 400 PDFs, 1,600 CV-job pairs, 163 qualified, and 128 cheater pairs (8 tricks × 16). Controls: 20 "padded" honest CVs (real skills hidden in white text) and 32 honest long skills lists. Parse audit: 31 scanned PDFs with no text layer and 54 skill blocks rendered as images. 100 CVs contain hidden characters (white 52, tiny 16, off-page 16, covered 12, covered + off-page 4).
- **Two Tickets:** published Resume-Matcher scores for 520 CVs, original plus six LLM-rewrite variants, against two job descriptions. "True Label" is a rule-based occupation-category proxy, not a measure of qualification. The repository has **no licence file**.

## 4. Hypotheses and design
- H1: unsupported or hidden content changes scores or ranks with the qualification label held fixed. This uses a paired within-CV comparison (naive vs visible text) and the published Two Tickets original-vs-rewrite pairs.
- H2: evidence-linked screening reduces cheater shortlisting compared with keyword, TF-IDF and embedding baselines. Tested with exact McNemar on matched pairs, with Holm correction.
- H3: the evidence rule does not lower qualified recall, and the review burden on honest candidates stays acceptable.
- Screeners: KW strict and recruiter synonyms (naive text); KW recruiter (visible text); TF-IDF and MiniLM embedding top-k, with k = number qualified per job (an oracle k that favours the baselines); EVID_LENIENT (visible text, wall and JD-copy lines removed, typo-tolerant evidence in experience, summary or skills, and dated years ≥ minimum); EVID_STRICT (evidence only in experience or projects); and M2 (EVID_LENIENT plus integrity flags routed to review).

## 5. Commands
```
python src/dba03/extract.py
python src/dba03/evaluate.py
python src/dba03/two_tickets.py
```

## 6. Results
**Screening (1,600 pairs).** Wilson 95% CIs.

| Screener | Qualified found (of 163) | Precision | Cheaters shortlisted (of 128) | Padded honest kept (of 20) |
|---|---:|---:|---:|---:|
| KW recruiter, naive (ATS-like) | 97 (59.5%, 52 to 67) | 42.4% | **104 (81.3%, 74 to 87)** | 20 |
| KW recruiter, visible only | 93 (57.1%) | 57.1% | 42 (32.8%) | 16 |
| TF-IDF top-k, naive | 69 (42.3%) | 42.3% | 52 (40.6%) | 19 |
| Embedding top-k, naive | 60 (36.8%) | 36.8% | 43 (33.6%) | 13 |
| **EVID_LENIENT** | **107 (65.6%, 58 to 73)** | **73.3%** | **23 (18.0%, 12 to 26)** | 19 |
| EVID_STRICT | 21 (12.9%) | 80.8% | 3 (2.3%) | 3 |
| M2 auto-shortlist (flags go to review) | 85 (52.1%) | 74.6% | 15 (11.7%) | 0 (all 20 routed to review) |

- The ATS-like baseline's 97/163 qualified matches the paper's best keyword configuration exactly (97, 59.5%). Its cheater rate is higher than the paper's 78/128 because no top-k or years filter was applied.
- **EVID_LENIENT vs ATS-like baseline, exact McNemar:**
  - qualified: 11 pairs found only by the evidence rule vs 1 found only by the baseline, Holm p = .03;
  - cheaters: 0 vs 81, Holm p < .001.
- **Remaining failures by trick:** "list-only" (another field's must-haves listed as skills), 11/16 pass the lenient rule; keyword wall 5/16; hidden-text tricks 0 to 3/16 each.
- Among the 92 qualified pairs with a parseable text layer and no image skills, the lenient rule found 96.7%. The 56 qualified it missed were mostly scanned (21) or image-skill CVs (32). This is a parsing problem that falls on honest candidates.
- **H1, within-CV paired test:** hidden content raised the TF-IDF match score for 100/100 hidden-text CVs (median rank gain 35.5 places, Wilcoxon p < 10⁻¹⁷) and the embedding score for 97/100.
- **M2 review workload:** 128 of 340 own-job pairs flagged (37.6%), covering 108/128 cheaters and **20/212 honest CVs**. All 20 are the padded controls, who hid *real* skills.

**Two Tickets re-analysis (published scores, no new model calls).** With a shortlist rule fixed at the top quartile of original scores:
- GPT-4o-mini rewrites raised DoorDash PM scores for 85% of category-0 CVs (mean +1.7 on a 0 to 100 scale). They moved 57/237 (24%, 19 to 30%) of below-threshold category-0 CVs into the top quartile, compared with 77/153 (50%) of category-1 CVs.
- For Google UX, only 0 to 2 of 258 category-0 CVs crossed the threshold under any rewrite.

The effect is therefore real but strongly job-dependent.

## 7. Organisational implications
A simple evidence-and-visibility policy can cut keyword-gaming exposure by about 4 to 5 times without losing qualified recall on this benchmark. The costs are:
- (i) unsupported skill *lists* still pass unless evidence is required in job history, which destroys recall;
- (ii) integrity flags put about 9% of honest own-job applicants (the white-text padders) into review;
- (iii) scanned and image CVs are silently rejected by every text pipeline.

These trade-offs suit a DBA decision framework (signalling theory, information asymmetry, procedural justice) better than a pure-ML contribution.

## 8. What this does NOT show
- It does not show an industry fraud rate (the only prevalence evidence is about 1%, from Zhang et al.).
- It does not show performance of real ATS products or LLM screeners: no LLM screener was run here, because the local 3B model failed validity checks in DBA-02 and no API was approved.
- It does not show that the rules generalise beyond 4 fictional jobs and 8 known tricks.
- It does not show that "True Label" in Two Tickets reflects real qualification.

## 9. Recommendation: **Go (with revision)**
Re-centre the topic on *screening assurance*, the decision trade-off between manipulation resistance, false flags and review load, rather than on detecting cheating. Needed next:
- (1) a confirmatory test on a held-out benchmark, or a second independent public benchmark, with rules frozen in advance;
- (2) Walsh College ruling on whether derived model outputs on public benchmarks count as secondary data;
- (3) optionally, an LLM screener arm under an approved API budget.
