# DBA HR-AI feasibility pilots (Walsh College DBA, pre-proposal)

Reproducible pilots that test three candidate DBA topics in People, Culture & Organization, using public secondary data only.
These results are **exploratory feasibility evidence**, not approved dissertation data.

| Topic | Code | Report |
|---|---|---|
| DBA-01 Temporal career evidence / next-role matching | `src/dba01/` | `reports/dba01_feasibility.md` |
| DBA-02 Accent disparities in AI interview scoring (same-model audio / ASR / reference) | `src/dba02/` | `reports/dba02_feasibility.md` |
| DBA-03 AI-enhanced résumés and screening reliability | `src/dba03/` | `reports/dba03_feasibility.md` |
| Comparison and Go / Revise / No-Go | — | `reports/comparative_decision.md` |

Other artifacts: `reports/dataset_audit.csv`, `reports/literature_matrix.csv`, `data/manifests/manifest.jsonl` (sha256 of every
downloaded file), `results/tables/`, `results/figures/`, `results/dba02/` (de-identified model outputs on synthetic voices).

## Reproduce
```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
python src/common/download.py                      # TechWolf, JobHop v2, MultiSpeak metadata (pinned revisions)
python src/common/download.py multispeak_hiring_audio
# Zenodo benchmark: https://doi.org/10.5281/zenodo.23987580 -> data/raw/zenodo_kws/x/
# Published repos: github.com/arunasrivastava/ImplicitAccentBias @7290e36, github.com/heyyjudes/llm-hiring-ecosystem @2e9af6c -> /home/user/ext/
python src/dba01/eda.py && python src/dba01/evaluate.py && python src/dba01/jobhop.py
python src/dba02/reproduce.py && python src/dba02/transcribe.py
python src/dba02/evaluate_modalities.py X,C,A,B gemini-3.5-flash-lite   # needs GEMINI_API_KEY (see .env.example)
python src/dba02/evaluate_modalities.py C,X,A 4                          # local Voxtral-Mini-3B (CPU)
python src/dba02/analyze.py
python src/dba03/extract.py && python src/dba03/evaluate.py && python src/dba03/two_tickets.py
python src/common/figures.py
pytest -q tests
```
Raw data, audio, model weights and keys are git-ignored and never committed.
