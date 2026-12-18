# DBA topic validation: findings summary (18 Dec 2026)

Shelton Sundersingh, Walsh College DBA. All work uses public secondary data; code and results are in the private repo `sheltonmaharesh/dba-hr-ai-feasibility`.

## Verdict
| Topic | Verdict | Weighted score |
|---|---|---|
| DBA-02 Accent bias in AI interview screening (audio vs transcript) | **Go, primary**, reframed as a multi-model question | 75 |
| DBA-03 AI-polished and keyword-stuffed résumés vs screening reliability | **Go, alternative** | 75 |
| DBA-01 Career histories and skill evolution (next-job prediction) | **No-Go as framed** | 58 |

## DBA-02 (chosen for the PPS)
Design: the same 48 scripted interview answers spoken by 40 synthetic voices in 5 English accents (American, British, Chinese, Indian, Nigerian), 240 clips. The same model scores each answer three ways: from the audio (A), from a Whisper transcript (B), and from the original script text (C, the baseline). A validity check first scores answers against the wrong question.

| | Gemini 3.5 Flash-Lite | Gemini 3.1 Flash-Lite |
|---|---|---|
| Validity check (wrong question, mean of 7 vs reference) | 2.1 vs 6.1, pass | 2.3 vs 5.6, pass |
| Audio gap vs American: Chinese / Indian / Nigerian | -0.38 / -0.42 / -0.42 (Holm p < .01) | -0.10 / -0.06 / -0.02 (n.s.) |
| Audio omnibus by accent | F = 5.56, p = .002 | F = 1.35, p = .28 |
| Transcript gap by accent | about -0.05, n.s. (p = .47) | about 0, n.s. (p = .89) |
| Audio minus transcript, accent interaction | p = .0002 | p = .15 |
| Audio scores at the ceiling (7 of 7) | 58% | 74% |
| Simulated "advance if 6+" from audio, American vs others | 35/48 vs 30-31/48 | 38/48 vs 36-37/48 |

Other results:
- Whisper transcription error is low (median 3.4%) and does not differ by accent (p = .21). Transcription error does not predict the transcript gap (rho = -0.02).
- All models penalise disfluent answers (e.g. 3.5 Flash-Lite: -0.39 audio, -0.12 transcript, -0.25 reference).
- Local Voxtral Mini 3B fails the validity check. It scores wrong-question answers 5.7 vs reference 5.4, so it was dropped.
- Published Srivastava et al. ratings, re-analysed per voice, show delivery penalties but no content gap after correction.
- A third model could not be run on the free tier. Gemini 3 Flash allows 20 calls/day. Gemini 3.8 Flash takes about 100 s per call. Omni and Gemini 4 models have zero free quota.

**What this means:** the 0.4-point audio penalty is real for one model but does not replicate in a second. Whether audio-based scoring disadvantages accented speakers is model-dependent, so the dissertation should test several models and treat the model as a factor. Ceiling effects must be handled, for example with a stricter rubric or the sub-score total. Synthetic voices limit external validity. Walsh must confirm that model outputs count as secondary data.

## DBA-03 (alternative)
- A keyword ATS (applicant tracking system) screen reproduced the paper exactly: 97/163 qualified CVs passed, and 104/128 keyword-stuffed CVs (81%) were shortlisted.
- An evidence-linked rule passed 107/163 qualified CVs (McNemar p = .03 vs the keyword screen) and shortlisted only 23/128 cheaters (18%).
- Hidden white text raised TF-IDF rank in 100/100 cases (median +35.5 places).
- Caveats: the benchmark is vendor-authored. About 1% of real résumés carry hidden injections (Zhang et al., USENIX Security 2026).

## DBA-01 (not recommended)
- The Decorte reverse-history baseline was replicated exactly (MRR .212).
- Job order and timing add about 0 on TechWolf (+0.003 MRR, n.s.) and +0.005 MRR on JobHop.
- STEP (2026) already models timing, so the novelty is weak.

## PPS Draft 1 (built on DBA-02)
**General problem.** The general problem is that organizations using artificial intelligence to screen candidates' spoken job-interview responses lack validated evidence of whether these tools judge what candidates say or how they sound, because accent-related speech differences can alter automated assessments, resulting in unfair candidate evaluations and legal and reputational risk for employers (Hunkenschroer & Lütge, 2022; Koenecke et al., 2020; Srivastava et al., 2026).

**Specific problem.** The specific problem is that U.S. organizations using audio-capable large language models to score recorded behavioral job-interview responses lack validated evidence of whether these tools judge what candidates say or how they sound, because accent-related speech differences can alter automated assessments, resulting in unfair candidate evaluations and legal and reputational risk for employers (Bokkahalli Satish et al., 2026; Srivastava et al., 2026; Tippins et al., 2021).

**Purpose.** The purpose of this quantitative experimental study is to determine whether input modality (original audio and automatic speech recognition transcript, compared against a reference-transcript baseline) and speaker accent (American, British, Chinese, Indian, and Nigerian English) affect the content scores and simulated advancement decisions that audio-capable large language models assign to identical recorded behavioral job-interview responses in the context of U.S. organizational hiring.

**Significance.** The significance of this study to human resource scholarship is that it contributes a same-model, content-controlled comparison of audio and transcript scoring that separates accent effects on how a response sounds from effects on what it says, a comparison not reported in prior accent-bias studies (Bokkahalli Satish et al., 2026; Srivastava et al., 2026). The findings may help human resource leaders and talent-acquisition managers decide whether candidates should be scored from audio or from transcripts and how to audit vendor screening tools before deployment (Hickman et al., 2022; Raghavan et al., 2020). The study may also inform policymakers, employment-law practitioners, and artificial intelligence developers seeking evidence-based fairness standards for automated personnel selection (Hunkenschroer & Lütge, 2022; Tippins et al., 2021).

### References
- Bokkahalli Satish, S. H., Minixhofer, C., Teleki, M., Caverlee, J., Klejch, O., Bell, P., Henter, G. E., & Székely, É. (2026). The voice behind the words: Quantifying intersectional bias in SpeechLLMs. In *Proceedings of Interspeech 2026* (pp. 953–957). https://doi.org/10.21437/Interspeech.2026-1918
- Hickman, L., Bosch, N., Ng, V., Saef, R. M., Tay, L., & Woo, S. E. (2022). Automated video interview personality assessments: Reliability, validity, and generalizability investigations. *Journal of Applied Psychology, 107*(8), 1323–1351. https://doi.org/10.1037/apl0000695
- Hunkenschroer, A. L., & Lütge, C. (2022). Ethics of AI-enabled recruiting and selection: A review and research agenda. *Journal of Business Ethics, 178*(4), 977–1007. https://doi.org/10.1007/s10551-022-05049-6
- Koenecke, A., Nam, A., Lake, E., Nudell, J., Quartey, M., Mengesha, Z., Toups, C., Rickford, J. R., Jurafsky, D., & Goel, S. (2020). Racial disparities in automated speech recognition. *Proceedings of the National Academy of Sciences, 117*(14), 7684–7689. https://doi.org/10.1073/pnas.1915768117
- Raghavan, M., Barocas, S., Kleinberg, J., & Levy, K. (2020). Mitigating bias in algorithmic hiring: Evaluating claims and practices. In *Proceedings of the 2020 Conference on Fairness, Accountability, and Transparency* (pp. 469–481). Association for Computing Machinery. https://doi.org/10.1145/3351095.3372828
- Srivastava, A., Ahia, O., Lucy, L., Christendat, A., Chattopadhyay, S., Samir, F., Afonja, T., Hofmann, V., Kumar, S., Smith, N. A., & Tsvetkov, Y. (2026). The cost of sounding different: Accent bias in audio language models. In *Proceedings of the 2026 Conference on Empirical Methods in Natural Language Processing* (pp. 36660–36687). Association for Computational Linguistics. https://aclanthology.org/2026.emnlp-main.1612/
- Tippins, N. T., Oswald, F. L., & McPhail, S. M. (2021). Scientific, legal, and ethical concerns about AI-based personnel selection tools: A call to action. *Personnel Assessment and Decisions, 7*(2), Article 1. https://doi.org/10.25035/pad.2021.02.001

### Rubric self-check
- GPS, SPS and Purpose are one sentence each and start with the required words.
- GPS names who is affected (organizations and candidates), what is wrong (no validated evidence on content vs accent), and the consequence (unfair evaluations, legal and reputational risk).
- The SPS mirrors the GPS word for word and adds a boundary: U.S. organizations, audio-capable large language models, recorded behavioral interview responses.
- The Purpose names the method and design (quantitative experimental) and uses the verb "determine".
- Purpose IVs: input modality and speaker accent. Purpose DVs: content scores and simulated advancement decisions. Baseline: reference transcript.
- Significance is 3 sentences, each cited, addressing scholars, human resource managers, and policymakers and developers.
- There are 7 distinct peer-reviewed sources (2020-2026), with no abbreviations in the statements.
- Points to raise with the mentor: (1) whether "U.S. organizations" is an acceptable boundary when the data are synthetic speech; (2) whether "assessor model" should be named as a third IV; (3) Walsh confirmation that model-generated scores are acceptable secondary data.
