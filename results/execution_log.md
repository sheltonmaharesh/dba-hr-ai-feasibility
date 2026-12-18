# Execution log (18 Dec 2026, UTC)

Environment: cloud Linux container, 4 CPU cores, 16 GB RAM, no GPU, Python 3.13.18, torch 2.16.0 (CPU), transformers 5.27.1.
Exact package versions: `requirements.txt` (pip freeze). Seeds: 20261218 throughout.

| Step | Command | Outcome |
|---|---|---|
| Downloads | `python src/common/download.py techwolf jobhop multispeak_synth_meta multispeak_hiring_audio` | 254 files hashed in data/manifests/manifest.jsonl. Needed HF CDN hosts allowlisted; first attempts failed with proxy 403 |
| Zenodo | curl record 23987580 (DOI resolves from 23987579) | zip sha256 cbb3e7c2b543f1828fadac00c1e050a00e983b88385107aa3316fa127a9ba8b0 |
| DBA-01 EDA | `python src/dba01/eda.py` | results/tables/dba01_eda_summary.json |
| DBA-01 pilot | `python src/dba01/evaluate.py` | v1 (multinomial LR text model) killed at 8.9 GB RAM; v2 pointwise ranker underfit (worse than its own inputs), replaced by conditional logit (reported). NaN bug from negative tenures (date errors) fixed by clipping |
| DBA-01 JobHop | `python src/dba01/jobhop.py` | 102 s |
| DBA-02 Stage 1 | `python src/dba02/reproduce.py` | mixed-model omnibus unstable (p=1.0 despite CI excluding 0) -> replaced by voice-level ANOVA (reported) |
| DBA-02 ASR | `python src/dba02/transcribe.py` | PyAV incompatibility (first 240 attempts errored) -> audio loaded with soundfile; 240/240 transcribed, median WER 3.4% |
| DBA-02 Voxtral | `python src/dba02/evaluate_modalities.py C,X 2` then `A 2` | FAILED validity gate (wrong-question mean 5.73 > reference 5.38); audio run stopped at 17 clips; not analysed |
| DBA-02 Gemini | `evaluate_modalities.py X,C gemini-3.5-flash` | gemini-2.5-flash unavailable to new keys (404); 3.5-flash passed validity on 24 calls, then free-tier cap 20 req/day (429) |
| DBA-02 Gemini lite | `evaluate_modalities.py X,C,A,B gemini-3.5-flash-lite` | X 24, C 8, A 240, B 228/240 (12 rate-limited; archived in failed_attempts_*.csv) |
| DBA-02 analysis | `python src/dba02/analyze.py gemini-3.5-flash-lite` | results/dba02/analysis_gemini-3.5-flash-lite.json |
| DBA-03 | `python src/dba03/extract.py && python src/dba03/evaluate.py && python src/dba03/two_tickets.py` | two column-name bugs (DataFrame.flags / .hist attributes) found and fixed; first keyword-wall rule flagged all honest skill lines, tightened to repeated terms |
| Figures | `python src/common/figures.py` | 5 PNGs |
| Tests | `pytest -q tests` | 11 passed, exit 0 |

Container restarted twice during the session; background jobs were killed and resumed (all runners are resumable and skip completed rows).
