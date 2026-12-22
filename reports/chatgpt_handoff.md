# Context handoff for ChatGPT: Shelton's Walsh DBA dissertation (PPS Draft 1)

You are helping Shelton Sundersingh, a Doctor of Business Administration candidate at Walsh College (People, Culture and Organization focus, AI and data science methods). Please act as a skeptical dissertation supervisor. Do not invent statistics or citations; everything below was computed or verified on 18 Dec 2026.

## Walsh PPS rules (Residency 1)
- Four items: General Problem Statement (GPS), Specific Problem Statement (SPS), Purpose Statement, Significance paragraph.
- **GPS:** exactly one sentence starting "The general problem is"; says who is affected, what is wrong and the consequence; broad, with no population or setting; at least one APA in-text citation. Pattern: "The general problem is that [population] experience [problem] because [gap], resulting in [impact] (Author, Year)."
- **SPS:** one sentence starting "The specific problem is"; mirrors the GPS almost word for word, adding a population, setting or industry boundary; at least one citation.
- **Purpose:** one sentence starting "The purpose of this [method + design] study is to"; the verb must fit the design; one aim; carries the SPS constructs and population; names the IVs and DVs; if experimental, names the baseline or comparison condition.
- **Significance:** one paragraph of exactly three sentences, each with a citation (literature contribution; practitioners; policy or research). Three beneficiary groups.
- At least 3 (preferably 5) distinct peer-reviewed sources, APA 7, preferably 2020 or later.
- Avoid abbreviations in the statements, surveys or primary data (secondary data only), vulnerable populations, and absolute claims. The study must be finishable in about 9 months.
- Once approved, the PPS cannot be changed.
- Deadlines: Draft 1 due 20 Dec 2026, 7:29 PM, as a PDF of the Walsh PPT template; Draft 2 due 3 Jan 2027; Residency 9-10 Jan; Final 17 Jan 2027.

## Chosen topic: accent bias in AI-scored interview answers (DBA-02)
Business problem: employers increasingly let AI score recorded interview answers. If the model hears an accent and lowers its score for content, candidates are treated unfairly. This creates legal exposure (disparate impact, national-origin discrimination) and loses talent.

Gap: prior work (Srivastava et al., EMNLP 2026; Bokkahalli Satish et al., Interspeech 2026) shows accent effects in audio language models. Speech-recognition work (Koenecke et al., PNAS 2020) shows transcription disparities. No study we found holds the words constant and has the same model score the audio, an automatic transcript, and the reference script. That comparison isolates "how it sounds" from "what it says".

### Pilot design (already run)
- Data: public synthetic interview corpus (Srivastava et al., Hugging Face). There are 48 scripted answers to 4 behavioral questions, read by 40 synthetic voices across 5 accents (American, British, Chinese, Indian, Nigerian), giving 240 clips. Content is identical across accents.
- Conditions:
  - A = audio scored directly.
  - B = faster-whisper large-v3-turbo transcript scored as text.
  - C = reference script scored as text (baseline).
  - X = validity check: answer scored against the wrong question.
- Rubric: relevance, evidence, reasoning and completeness (0-4 each), plus an overall score from 1 to 7. Temperature is 0.
- Inference uses the voice as the unit: voice-level ANOVA and Kruskal-Wallis, OLS contrasts vs American with Holm correction, voice-cluster bootstrap CIs, and a mixed model for accent × modality.

### Results
| | Gemini 3.5 Flash-Lite | Gemini 3.1 Flash-Lite |
|---|---|---|
| Validity (wrong-question mean vs reference) | 2.1 vs 6.1 | 2.3 vs 5.6 |
| Audio gap vs American (Chinese / Indian / Nigerian) | -0.38 / -0.42 / -0.42, Holm p < .01 | -0.10 / -0.06 / -0.02, n.s. |
| Audio omnibus | F = 5.56, p = .002 | F = 1.35, p = .28 |
| Transcript gap | about 0, p = .47 | about 0, p = .89 |
| Accent × modality | interaction p = .01-.04 | n.s. |
| Audio scores at ceiling (7) | 58% | 74% |

Further findings:
- Whisper transcription error is a 3.4% median and equal across accents; it does not explain the transcript gap.
- Disfluency is penalised in all conditions.
- Local Voxtral Mini 3B failed validity.
- A third Gemini model was blocked by free-tier quotas. A paid run would cost a few US dollars.

**Interpretation (first two runs; see the multi-model update below):** the audio-only accent penalty appeared in one model but not in another. The research question is therefore whether and when audio-capable models penalise accents, not proof that they do. The dissertation should include several models (assessor model as a factor or blocking variable), address ceiling effects, and acknowledge that the voices are synthetic.

## Current PPS Draft 1 (Draft 2 wording agreed with the Walsh PPS tool: risk framing, asynchronous interviews, accent × modality × model)

**Proposed title:** Accent-Related Disparities in Artificial Intelligence-Assisted Recruitment: An Experimental Comparison of Audio-Based and Transcript-Based Candidate Assessments
**GPS:** The general problem is that employers using artificial intelligence-assisted recruitment face a risk of accent-related disparities in audio-based candidate assessments, potentially undermining the fairness and consistency of candidate screening (Hunkenschroer & Lütge, 2022; Srivastava et al., 2026).

**SPS:** The specific problem is that employers using artificial intelligence-assisted recruitment for asynchronous English-language job interviews face a risk of accent-related disparities in audio-based candidate assessments, potentially undermining the fairness and consistency of candidate screening (Hickman et al., 2022; Srivastava et al., 2026).

**Purpose:** The purpose of this quantitative experimental study is to determine whether differences in candidate assessment scores between audio-based and transcript-based assessments vary across accent groups by applying multiple artificial intelligence models to publicly available secondary speech data representative of asynchronous English-language job interviews for employers using artificial intelligence-assisted recruitment.

**Significance:** The Significance of the Study lies in providing empirical evidence on accent-related assessment disparities between input modalities evaluated using multiple artificial intelligence models in asynchronous English-language job interviews (Bokkahalli Satish et al., 2026; Srivastava et al., 2026). The findings could inform employers and human resource leaders in selecting appropriate assessment modalities to support fair and consistent candidate screening (Hickman et al., 2022; Hunkenschroer & Lütge, 2022). The study could also guide artificial intelligence governance professionals in establishing auditing and monitoring practices to identify potential accent-related disparities in recruitment assessments (Raghavan et al., 2020; Tippins et al., 2021).

**References (APA 7)**
- Bokkahalli Satish, S. H., Minixhofer, C., Teleki, M., Caverlee, J., Klejch, O., Bell, P., Henter, G. E., & Székely, É. (2026). The voice behind the words: Quantifying intersectional bias in SpeechLLMs. In *Proceedings of Interspeech 2026* (pp. 953–957). https://doi.org/10.21437/Interspeech.2026-1918
- Hickman, L., Bosch, N., Ng, V., Saef, R. M., Tay, L., & Woo, S. E. (2022). Automated video interview personality assessments: Reliability, validity, and generalizability investigations. *Journal of Applied Psychology, 107*(8), 1323–1351. https://doi.org/10.1037/apl0000695
- Hunkenschroer, A. L., & Lütge, C. (2022). Ethics of AI-enabled recruiting and selection: A review and research agenda. *Journal of Business Ethics, 178*(4), 977–1007. https://doi.org/10.1007/s10551-022-05049-6
- Raghavan, M., Barocas, S., Kleinberg, J., & Levy, K. (2020). Mitigating bias in algorithmic hiring: Evaluating claims and practices. In *Proceedings of the 2020 Conference on Fairness, Accountability, and Transparency* (pp. 469–481). Association for Computing Machinery. https://doi.org/10.1145/3351095.3372828
- Srivastava, A., Ahia, O., Lucy, L., Christendat, A., Chattopadhyay, S., Samir, F., Afonja, T., Hofmann, V., Kumar, S., Smith, N. A., & Tsvetkov, Y. (2026). The cost of sounding different: Accent bias in audio language models. In *Proceedings of the 2026 Conference on Empirical Methods in Natural Language Processing* (pp. 36660–36687). Association for Computational Linguistics. https://aclanthology.org/2026.emnlp-main.1612/
- Tippins, N. T., Oswald, F. L., & McPhail, S. M. (2021). Scientific, legal, and ethical concerns about AI-based personnel selection tools: A call to action. *Personnel Assessment and Decisions, 7*(2), Article 1. https://doi.org/10.25035/pad.2021.02.001

## Open questions for review
1. Is "U.S. organizations" a defensible boundary when the data are synthetic voices rather than organizational records? Would "English-language asynchronous interview screening" be better?
2. Should the assessor model be a named IV in the Purpose, given the model-dependence above?
3. Walsh confirmation is needed that model-generated scores on public data count as secondary data.
4. Is the Purpose sentence too long? The rubric wants one focused aim.

## Backup topic (DBA-03), in case DBA-02 is rejected
On a public Zenodo benchmark (vendor-authored), an ATS-style keyword screen shortlisted 81% of keyword-stuffed CVs (104/128). An evidence-linked rule cut that to 18% while passing more qualified CVs (107 vs 97 of 163; McNemar p = .03). Hidden white text raised TF-IDF ranks in 100% of cases.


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
