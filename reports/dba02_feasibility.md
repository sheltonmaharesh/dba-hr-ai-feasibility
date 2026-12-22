# DBA-02 Feasibility Report: Accent-related disparities in AI-assisted interview scoring

**Status:** pilot executed 18 Dec 2026. Exploratory, pre-proposal feasibility work. All voices are synthetic (ElevenLabs TTS). No human audio was used.

## 1. Business problem and population
An organisation that uses an audio-capable AI model to score recorded screening answers may score *how* someone sounds rather than *what* they said. The population covered here is 30 synthetic English voices with vendor accent labels (American, British, Chinese, Indian, Nigerian; 6 each), reading 4 scripted hiring answers in fluent and disfluent versions. The answer content is identical across voices. Nothing here generalises to real applicants, nationalities or employer decisions.

## 2. Literature evidence and gap
- Srivastava et al. (EMNLP 2026, Outstanding Paper) show delivery-score penalties for Chinese- and Nigerian-accented speech across frontier audio LMs, with WER below 5%.
- Koenecke et al. (PNAS 2020) document racial disparities in ASR error.
- Bokkahalli Satish et al. (arXiv 2603.16941, 2026) find accent effects in SpeechLLM helpfulness, but use ASR only as a control.
- **Gap that survives the search:** no study was found that holds the *assessor model fixed* and compares (A) native audio, (B) ASR transcript and (C) reference transcript, to locate *where* a content-score disparity enters an AI screening workflow. The published work concentrates on delivery scores. This pilot targets that gap and the organisational design choice it informs: audio-native scoring versus transcribe-then-score.

## 3. Data
See `reports/dataset_audit.csv`. Sources: MultiSpeak synthetic voices (CC BY 4.0, revision 9e41afe), 240 hiring clips (all present), and the published model outputs in the ImplicitAccentBias repo (MIT, 7290e36). The gated human-voice corpus (CC BY-NC, 47 speakers) was **not** requested. It needs Walsh College approval because it involves human subjects.

## 4. Design
- **Stage 1 (strict secondary):** re-analysis of 10,726 published ratings from 7 models × 3 prompt framings × content/delivery. Unparseable outputs are counted, not dropped silently: gpt-audio-1.5 had 102, flamingo 50, qwen 18.
- **Stage 2 (same model, three conditions):** one assessor and one rubric prompt (content only, four 0 to 4 anchored dimensions plus an overall 1 to 7 rating). Accent labels are never shown to the model. Conditions:
  - A: original WAV, 240 calls;
  - B: Whisper large-v3-turbo transcript (faster-whisper int8, greedy, English, no VAD), 240 calls;
  - C: published script text, 8 unique scripts mapped to their 30 clips each.
- **Validity gate (X):** each reference answer was scored against the 3 *wrong* interview questions (24 calls). A valid content assessor must score these low.
- **Assessors:**
  - (i) local **Voxtral-Mini-3B-2507**, the same weights for audio and text, run on CPU;
  - (ii) **gemini-3.5-flash-lite** via the Google AI free-tier API, one model id for audio and text, temperature 0.
  - Gemini 2.5 Flash, the model used in the published study, is closed to new API keys. Gemini 3.5 Flash passed the validity gate, but its free tier allows only 20 requests per day.
- **Inference:** the voice is the unit (n = 30, voice nested in accent). Clip scores are averaged within voice. One-way ANOVA plus Kruskal-Wallis omnibus tests, Holm-corrected contrasts against American, and voice-bootstrap 95% CIs. Paired A−C, B−C and A−B contrasts are formed within clip. Sensitivity check: a mixed model with score ~ accent × modality + fluency + script, with a random intercept for voice.

## 5. Commands
```
python src/dba02/reproduce.py
python src/dba02/transcribe.py 3
python src/dba02/evaluate_modalities.py X,C 2                        # Voxtral validity (local)
python src/dba02/evaluate_modalities.py X,C,A,B gemini-3.5-flash-lite  # WORKERS=2-4
python src/dba02/analyze.py gemini-3.5-flash-lite
```

## 6. Results
**Stage 1 (published outputs, voice level).**

| Model | Delivery gap, Chinese vs American (95% CI) | Delivery gap, Nigerian vs American (95% CI) |
|---|---|---|
| Gemini 2.5 Pro | −0.42 (−0.61 to −0.25), Holm p = .002 | −0.51 (−0.68 to −0.33), p < .001 |
| Gemini 2.5 Flash | −0.37 (−0.58 to −0.17), p = .025 | −0.42 (−0.67 to −0.17), p = .013 |
| Qwen | −0.45, p = .013 | −0.38, p = .037 |

GPT-4o-audio and gpt-audio-1.5 show the same direction but do not survive Holm. Voxtral Small and Audio Flamingo show none. **Content** gaps are mostly under 0.15 points and none survives Holm.

**Validity gate.**
- **Voxtral Mini 3B fails.** It gave wrong-question answers relevance 4/4 and an overall mean of 5.73, *higher* than the correct-question reference (5.38). Its content scores therefore carry no validity, so its three-condition run was stopped at 17 audio clips and is not analysed.
- **Gemini 3.5 Flash-Lite passes.** Wrong-question overall median 1/7 (87.5% scored ≤ 3) against a reference mean of 6.1/7.

**Same-model three-condition comparison (Gemini 3.5 Flash-Lite).** Completed calls: A 240/240, B 228/240 (12 lost to free-tier rate limits; failed attempts are archived in `results/dba02/failed_attempts_*.csv`; 11 of the 12 are British clips), C 8/8. Complete A/B/C triplets: 228.

| Overall content score (1 to 7), gap vs American | A: audio | B: ASR transcript |
|---|---|---|
| British | −0.08 (−0.23 to +0.06), Holm p = .50 | −0.17 (−0.33 to −0.03), p = .30 |
| Chinese | **−0.38 (−0.65 to −0.15), p = .009** | −0.06 (−0.27 to +0.10), p = 1.0 |
| Indian | **−0.42 (−0.60 to −0.23), p = .008** | −0.04 (−0.15 to +0.06), p = 1.0 |
| Nigerian | **−0.42 (−0.58 to −0.25), p = .008** | −0.06 (−0.15 to +0.02), p = 1.0 |
| Omnibus across accents | F = 5.56, p = .002 | p = .47 |

C (reference text) is identical across voices by construction: the mean is 6.13 for every group.

- **H1 (content disparity with matched content):** supported for *audio input only*. The answers are word-for-word identical, yet Chinese-, Indian- and Nigerian-accented voices receive content scores about 0.4 points lower (roughly a third of a standard deviation, SD ≈ 1.2).
- **H2 (where the disparity enters):** the within-clip A−B difference by accent gives omnibus p = .0002 (Chinese −0.30, Indian −0.36, Nigerian −0.34; Holm p ≤ .01). The mixed-model accent × modality interaction gives p = .04, .014 and .02. **The disparity arises when the model listens to the audio, not from transcription.** Whisper WER is low (median 3.4%) and does not differ significantly by accent (ANOVA p = .21). The B−C change is unrelated to WER (Spearman ρ = −0.02, p = .75).
- **Construct-irrelevant penalty in every condition:** content-identical disfluent versions score lower: audio −0.39 (p < .001), ASR text −0.12 (p = .002), reference text −0.25 (p < .001).
- **Simulated screening decision** (advance if overall ≥ 6; simulated, not a hiring outcome). Audio: American 35/48 (73%), Chinese 30/48 (63%), Indian 30/48 (63%), Nigerian 31/48 (65%). ASR text: 74 to 75% for these groups (American 35/47; Chinese, Indian and Nigerian 36/48). The British ASR-text rate is unreliable (27/37) because of the missing calls. These are small numbers (6 voices per group) and are descriptive only.
- **Ceiling:** 58% of audio scores and 63% of reference scores sit at the maximum of 7, and the 4 scripts are all of similar quality. The instrument therefore has limited room to show disparities, which, if anything, makes the observed gap conservative.

## 7. Organisational implications
Holding the scoring model and rubric fixed, a transcribe-then-score pipeline removed the accent-linked content disparity, while scoring the audio directly reintroduced it. This is an actionable governance lever for HR:
- use verified transcripts for content scoring;
- confine any audio judgement to a separately validated, job-relevant intelligibility rubric;
- monitor disfluency penalties, which affected every modality.

## 8. What this does NOT show
- It does not show discrimination by any employer, real applicant outcomes, or effects for human speakers. The voices are synthetic and the accent labels are vendor voice labels.
- It covers one assessor model and one free-tier run with no repeats, so run-to-run variance is unmeasured.
- Whether Gemini Flash-Lite behaves like the production tools vendors sell is unknown.
- The comparison is descriptive mechanism evidence, not formal causal mediation.

## 9. Recommendation: **Go (strongest candidate), with conditions**
The three-condition design is novel against the literature found and gives a clear, policy-relevant pattern. Before a proposal:
- (1) replicate with 2 to 3 assessor models and repeated runs (a paid API budget of roughly US$5 to 20, which needs approval);
- (2) add varying-quality answers to escape the ceiling;
- (3) seek Walsh College approval for model outputs on public data as "secondary";
- (4) consider the gated human-voice corpus only with IRB-equivalent approval.

## Update 18 Dec 2026: second-model replication (gemini-3.1-flash-lite)
The same pipeline was run on Gemini 3.1 Flash-Lite. It passed the validity check (wrong-question mean 2.25 vs reference 5.63), and 227 complete triplets were scored. The audio accent gap did **not** replicate. Gaps vs American: Chinese -0.10, Indian -0.06, Nigerian -0.02 (omnibus F = 1.35, p = .28). There was no accent × modality interaction (A-B omnibus p = .15). 74% of this model's audio scores sit at the ceiling of 7. The effect seen in 3.5 Flash-Lite is model-dependent, so the dissertation must treat the assessor model as a factor. Gemini 3 Flash (20 requests/day free) and 3.8 Flash (about 100 s/call) could not be completed on the free tier; partial files are kept for audit. See `results/dba02/analysis_gemini-3.1-flash-lite.json`.


## Multi-model update (18 Dec 2026, later): stricter rubric and 4 Gemini models
A stricter rubric (anchored 1-10 overall, top score reserved as rare) was added to remove the ceiling effect. It was run on four Gemini models using Shelton's paid key (about 2.1M input tokens in total, a few euros). The local open model Qwen2.5-Omni-3B was also tried but failed the validity check: it rated wrong-question answers 6.4/10. Like Voxtral, it was excluded.

Gap columns are audio (A_) and transcript (B_) score gaps vs American voices; * = Holm p < .05.

| Run                             |   Wrong-question mean |   Reference mean |   Audio at top score |   sd_A | A_Bri   | A_Chi   | A_Ind   | A_Nig   |   Audio omnibus p |   B_Bri |   B_Chi |   B_Ind |   B_Nig |   Transcript omnibus p |   Audio-minus-transcript p |
|:--------------------------------|----------------------:|-----------------:|---------------------:|-------:|:--------|:--------|:--------|:--------|------------------:|--------:|--------:|--------:|--------:|-----------------------:|---------------------------:|
| 3.5 Flash-Lite, original rubric |                  2.12 |             6.12 |                 0.58 |   1.18 | -0.08   | -0.38*  | -0.42*  | -0.42*  |             0.002 |   -0.17 |   -0.06 |   -0.04 |   -0.06 |                  0.474 |                      0     |
| 3.1 Flash-Lite, original rubric |                  2.25 |             5.62 |                 0.74 |   0.99 | +0.01   | -0.10   | -0.06   | -0.02   |             0.278 |    0.02 |    0.04 |   -0.03 |   -0.04 |                  0.895 |                      0.155 |
| 3.5-flash-lite, strict rubric   |                  3.08 |             7.88 |                 0.03 |   1.24 | +0.10   | -0.08   | -0.31   | +0.08   |             0.13  |   -0.06 |   -0.02 |   -0.25 |   -0.33 |                  0.169 |                      0.195 |
| 3.1-flash-lite, strict rubric   |                  3.21 |             7.38 |                 0.33 |   1.51 | -0.27*  | -0.44*  | -0.35*  | -0.33*  |             0.022 |    0.08 |    0.06 |    0.04 |    0.02 |                  0.881 |                      0.01  |
| 3.5-flash, strict rubric        |                  2.25 |             7.25 |                 0    |   1.41 | +0.10   | +0.17*  | +0.33*  | +0.23*  |             0     |   -0.17 |    0    |    0    |   -0.06 |                  0.318 |                      0.016 |
| 3.8-flash, strict rubric        |                  1.88 |             6.12 |                 0    |   1.55 | -0.02   | +0.04   | -0.04   | -0.02   |             0.889 |    0.21 |    0.12 |    0    |   -0.04 |                  0.02  |                      0.068 |

Figure: `results/figures/dba02_cross_model_gaps.png`

**What the six runs say**
1. **The transcript route is consistently accent-neutral.** No transcript gap is significant after Holm correction in any of the 6 runs.
2. **The audio route produces accent gaps in 3 of 6 runs.** The size is 0.2-0.45 points, about 0.2-0.3 SD.
   - 3.5 Flash-Lite (original rubric) and 3.1 Flash-Lite (strict rubric) **penalise** non-American voices by 0.27-0.44 points.
   - 3.5 Flash (strict) gives them a **bonus** of 0.17-0.33 points.
   - 3.8 Flash shows nothing.
3. **The effect depends on the rubric.** 3.1 Flash-Lite showed no gap when 74% of its audio scores hit the ceiling. Once the ceiling was removed, a penalty against all four non-American accents appeared. 3.5 Flash-Lite's penalty went the other way: it shrank and lost significance under the strict rubric.
4. **The effect on decisions is small.** At a simulated "advance if 7+" cut-off, 3.1 Flash-Lite (strict) advances 41/48 American answers vs 37-39/48 for the other accents. Every answer had identical words.

**Interpretation:** scoring audio directly brings in accent effects that vary by model and rubric, and that run in both directions. Scoring transcripts did not. This supports a dissertation that tests input modality × accent across several models, with a pre-registered rubric. It is a measurement and governance question for HR, not a claim that "all AI is biased".
Caveats:
- Six runs tested on one dataset invite forking-paths concerns. The dissertation needs a pre-registered analysis plan.
- The voices are synthetic.
- n = 8 voices per accent.

## Real human voices (22 Dec 2026): 47 speakers, 4 Gemini models, strict rubric
Data: the gated corpus hf:multispeak/hiring-accent-speech-human-voices at revision 0d868a0 (CC BY-NC 4.0, access approved for Shelton). It has 47 consenting speakers: American 11, British 3, Chinese 10, Indian 10, Nigerian 13. There are 188 scripted clips (4 identical scripts) and 94 unscripted clips. Audio, transcripts and raw model outputs stay out of git, because unscripted answers can contain spoken names. Only aggregated results are committed.

**Validity:** all 4 models pass. Wrong-question means are 2.0-3.2, against 6.3-7.8 for the right question.

**Transcription is NOT accent-neutral with real voices.** Whisper error is 3.3% for American voices vs 6.9-7.1% for Chinese and Nigerian voices (voice-level ANOVA p = .006). The synthetic voices showed no such difference. This is the Koenecke et al. (2020) mechanism appearing in real speech.

**Scripted answers:** gaps are vs American voices in overall score points. \* = Holm p < .05; [CI excludes 0] marks bootstrap CIs that exclude 0.

| Model | Audio: Indian | Audio: Nigerian | Audio omnibus p | Transcript omnibus p | Audio-minus-transcript omnibus p |
|---|---|---|---|---|---|
| 3.5 Flash-Lite | -0.69 [CI excludes 0] | -0.58 [CI excludes 0] | .097 | .069 | .12 (Indian -0.75, mixed-model interaction p = .019) |
| 3.1 Flash-Lite | -0.20 [CI excludes 0] | -0.13 | .37 | .005 (British -0.31, Indian +0.20) | .005 (Indian -0.40\*) |
| 3.5 Flash | +0.11 | -0.02 | .25 | .27 | .33 |
| 3.8 Flash | +0.13 | +0.01 | .51 | .12 | .25 |

**Unscripted answers:** the content differs by speaker, so only the within-clip audio-minus-transcript contrast is interpretable. No model shows a significant accent difference (omnibus p = .20-.88).

**What changes vs the synthetic pilot**
1. With real voices the clean pattern weakens. Synthetic voices showed audio penalised and transcripts neutral; real voices do not show that consistently. The only correction-surviving effect is an audio-specific penalty for Indian speakers in 3.1 Flash-Lite (-0.40). 3.5 Flash-Lite shows the largest raw audio gaps (Indian -0.69, Nigerian -0.58), but these do not survive multiple-comparison correction.
2. Transcripts carry their own accent signal in real speech through higher error rates, so "score the transcript" is not automatically fair.
3. Recording quality varies by group: mean quality rating is 9.7 for American, 9.0 for Chinese and 8.8 for Nigerian speakers. Quality is a confound for the audio route and must be a covariate.
4. Power is low: 3 British and 9-13 per other group. A dissertation needs either more speakers or a pre-registered focus on fewer contrasts.

**Implication for the PPS:** the "risk of disparities" framing and the model factor still fit. Effects exist for some model and accent combinations but are inconsistent and smaller with real voices. That makes "whether and when" the right question, and the claim must stay cautious.

Figure: `results/figures/dba02_human_voices_gaps.png`
