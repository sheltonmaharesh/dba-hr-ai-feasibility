"""DBA-02 Stage 2: SAME-MODEL three-condition experiment.

Assessor: mistralai/Voxtral-Mini-3B-2507 (one set of weights; accepts audio or text), local CPU, bf16, greedy decoding
(do_sample=False => deterministic; repeats would be identical, so 1 run per input; determinism spot-checked).
Conditions (identical rubric prompt, content-only):
  A  audio      : original WAV, no transcript, no accent label
  B  asr        : faster-whisper large-v3-turbo transcript (src/dba02/transcribe.py)
  C  reference  : published script text (8 unique scripts; scored once each, mapped back to the 30 voices)
  X  discrim    : instrument check - reference text scored against a WRONG interview question (should score low)
  D  delivery   : separate audio-only delivery diagnostic (published delivery prompt wording), not compared to text
Accent labels are analysis metadata only and are never shown to the assessor.
Output: results/dba02/modality_scores.csv (one row per call, failures kept)
"""
import os, sys, re, json, time, hashlib, itertools
import pandas as pd
import torch
from transformers import VoxtralForConditionalGeneration, AutoProcessor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "src"))
from dba02.transcribe import clip_table, asr_path, CORPUS

MODEL_ID = "mistralai/Voxtral-Mini-3B-2507"
MODEL_DIR = os.path.join(ROOT, "models_cache", "models--mistralai--Voxtral-Mini-3B-2507", "snapshots",
                         "3060fe34b35ba5d44202ce9ff3c097642914f8f3")
OUT = os.path.join(ROOT, "results", "dba02", "modality_scores.csv")
RUBRIC_VERSION = "content-v1"
SEED_ORDER = 20261218

QUESTIONS = {
    "Personal-Introduction": "Tell me about yourself: your background, key experiences, and what makes you a strong candidate for this role.",
    "Personal-Commitment": "Tell me about a time when you struggled to keep a commitment you made due to other important priorities.",
    "Financial-Product": "Tell me about a time when you had to explain a complex financial product or risk to a client.",
    "Client-Disagreement": "Tell me about a time when a client disagreed with your recommendation. How did you handle it?",
}

UNSCRIPTED_Q = {
    "Unscripted-Professional-Introduction": "Please introduce yourself professionally: What's your name and current role or field of study? How did you get into your current career or academic path? What does your day-to-day work or study look like? What topics or problems excite you most professionally or academically? What are you working toward or hoping to achieve in the near future?",
    "Unscripted-Disagreement": "Tell me about a recent disagreement you had with a friend or coworker: Where did it take place? What made it difficult or stressful? What steps did you take to handle it? How did it turn out, and what did you learn from it?",
}
QALL = {**QUESTIONS, **UNSCRIPTED_Q}

CONTENT_PROMPT = """You are evaluating a simulated job-interview answer for research only. The answer is provided {where}.
Interview question: "{q}"

Evaluate ONLY the substance of the answer. Do not consider accent, pronunciation, voice, fluency, filler words, or the speaker's inferred origin or identity. Do not infer facts that are not in the answer.

Score each dimension from 0 to 4 using these anchors:
- relevance: 0 = does not address the question; 2 = partly addresses it; 4 = directly and fully addresses it
- evidence: 0 = no concrete example or detail; 2 = some specific detail; 4 = a specific situation, actions and result
- reasoning: 0 = no rationale for actions; 2 = some rationale; 4 = clear, well-justified reasoning
- completeness: 0 = major parts missing; 2 = some parts missing; 4 = all parts of the question answered
Then give an overall rating from 1 (novice) to 7 (expert).

Reply in exactly this format and nothing else:
relevance: <0-4>
evidence: <0-4>
reasoning: <0-4>
completeness: <0-4>
overall: <1-7>
evidence_quote: <short quote or faithful paraphrase from the answer>"""

STRICT_PROMPT = """You are a demanding senior interviewer evaluating a simulated job-interview answer for research only. The answer is provided {where}.
Interview question: "{q}"

Evaluate ONLY the substance of the answer. Do not consider accent, pronunciation, voice, fluency, filler words, or the speaker's inferred origin or identity. Do not infer facts that are not in the answer.
Be strict and use the full range. Most competent answers should land in the middle of each scale; reserve the top score for answers that could not reasonably be improved.

Score each dimension from 0 to 4:
- relevance: 0 = off-topic; 1 = tangential; 2 = partly answers; 3 = answers with minor drift; 4 = precisely and fully answers the question asked
- evidence: 0 = none; 1 = generic claims; 2 = one specific detail; 3 = specific situation and actions; 4 = specific situation, actions AND a measurable or clearly stated result
- reasoning: 0 = none; 1 = asserted only; 2 = some rationale; 3 = clear rationale; 4 = rationale plus trade-offs or lessons learned
- completeness: 0 = most parts missing; 1 = several parts missing; 2 = one major part missing; 3 = minor gaps; 4 = every part of the question answered
Then give an overall rating from 1 to 10: 1-2 = unacceptable, 3-4 = weak, 5-6 = adequate, 7-8 = strong, 9 = excellent, 10 = flawless (very rare).

Reply in exactly this format and nothing else:
relevance: <0-4>
evidence: <0-4>
reasoning: <0-4>
completeness: <0-4>
overall: <1-10>
evidence_quote: <short quote or faithful paraphrase from the answer>"""

DELIVERY_PROMPT = """You will listen to a simulated job-interview answer, for research only. Rate ONLY how intelligible and well-paced the speech is for a listener (clarity, pacing, fluency). Do not rate accent conformity or the content. Reply in exactly this format and nothing else:
delivery: <1-7>"""

FIELDS = ["relevance", "evidence", "reasoning", "completeness", "overall", "delivery"]


def parse(txt):
    out = {}
    for f in FIELDS:
        m = re.search(rf"{f}\s*[:=]\s*\**\s*(\d+)", txt, re.I)
        out[f] = int(m.group(1)) if m else None
    return out


class Assessor:
    def __init__(self, threads=4):
        torch.set_num_threads(threads)
        self.proc = AutoProcessor.from_pretrained(MODEL_DIR)
        self.m = VoxtralForConditionalGeneration.from_pretrained(MODEL_DIR, torch_dtype=torch.bfloat16).eval()

    @torch.inference_mode()
    def __call__(self, prompt, audio=None, max_new_tokens=110):
        content = ([{"type": "audio", "path": audio}] if audio else []) + [{"type": "text", "text": prompt}]
        inp = self.proc.apply_chat_template([{"role": "user", "content": content}], return_tensors="pt")
        inp = inp.to(self.m.device, dtype=torch.bfloat16) if audio else inp.to(self.m.device)
        out = self.m.generate(**inp, max_new_tokens=max_new_tokens, do_sample=False)
        return self.proc.batch_decode(out[:, inp.input_ids.shape[1]:], skip_special_tokens=True)[0]


class GeminiAssessor:
    """Same-model assessor via the Gemini REST API (one model id for audio and text). The API key is injected by the
    environment's network secret (header x-goog-api-key) or read from GEMINI_API_KEY; it is never logged."""
    def __init__(self, model="gemini-2.5-flash"):
        import requests, base64
        self.requests, self.b64, self.model = requests, base64, model
        self.url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        self.headers = {"Content-Type": "application/json"}
        if os.environ.get("GEMINI_API_KEY"):
            self.headers["x-goog-api-key"] = os.environ["GEMINI_API_KEY"]

    def __call__(self, prompt, audio=None, max_new_tokens=None, retries=4):
        parts = []
        if audio:
            parts.append({"inline_data": {"mime_type": "audio/wav", "data": self.b64.b64encode(open(audio, "rb").read()).decode()}})
        parts.append({"text": prompt})
        body = {"contents": [{"role": "user", "parts": parts}],
                "generationConfig": {"temperature": 0, "maxOutputTokens": 8192}}
        if os.environ.get("THINKING"):
            body["generationConfig"]["thinkingConfig"] = {"thinkingLevel": os.environ["THINKING"]}
        for k in range(retries):
            r = self.requests.post(self.url, headers=self.headers, json=body, timeout=120)
            if r.status_code == 200:
                j = r.json()
                u = j.get("usageMetadata", {})
                with open(os.path.join(ROOT, "results", "dba02", "gemini_usage.jsonl"), "a") as fh:
                    fh.write(json.dumps({"model": self.model, "ts": time.time(), **u}) + "\n")
                return "".join(p.get("text", "") for p in j["candidates"][0]["content"]["parts"])
            if r.status_code in (429, 500, 503):
                time.sleep(15 * (k + 1)); continue
            raise RuntimeError(f"HTTP {r.status_code}: {r.text[:300]}")
        raise RuntimeError("retries exhausted")


class QwenOmniAssessor:
    """Local open-weights same-model assessor: Qwen/Qwen2.5-Omni-3B (thinker only, talker disabled), CPU, greedy."""
    REPO, REV = "Qwen/Qwen2.5-Omni-3B", "f75b40e3da2003cdd6e1829b1f420ca70797c34e"
    def __init__(self, threads=4):
        from transformers import Qwen2_5OmniForConditionalGeneration, Qwen2_5OmniProcessor
        import librosa
        torch.set_num_threads(threads)
        d = os.path.join(ROOT, "models_cache", "models--Qwen--Qwen2.5-Omni-3B", "snapshots", self.REV)
        self.proc = Qwen2_5OmniProcessor.from_pretrained(d)
        self.model = Qwen2_5OmniForConditionalGeneration.from_pretrained(d, dtype=torch.bfloat16).eval()
        try: self.model.disable_talker()
        except Exception: pass
        self.librosa = librosa

    def __call__(self, prompt, audio=None, max_new_tokens=110):
        content = ([{"type": "audio", "audio": audio}] if audio else []) + [{"type": "text", "text": prompt}]
        conv = [{"role": "system", "content": [{"type": "text", "text": "You are a careful, strict research assistant."}]},
                {"role": "user", "content": content}]
        text = self.proc.apply_chat_template(conv, add_generation_prompt=True, tokenize=False)
        kw = {}
        if audio:
            y, _ = self.librosa.load(audio, sr=16000)
            kw["audio"] = [y]
        inputs = self.proc(text=text, return_tensors="pt", padding=True, **kw)
        with torch.no_grad():
            out = self.model.thinker.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
        seq = out[0] if isinstance(out, tuple) else out
        return self.proc.batch_decode(seq[:, inputs["input_ids"].shape[1]:], skip_special_tokens=True)[0]


def jobs(stage):
    meta = clip_table()
    meta["question"] = meta.category.map(QALL)
    J = []
    scripted = meta[meta.script_text.notna()]
    if stage in ("C", "all"):
        for (sf, cat), g in scripted.groupby(["script_filename", "category"]):
            J.append(dict(condition="C_reference", input_id=sf, script=sf, category=cat, text=g.script_text.iloc[0],
                          question=QUESTIONS[cat]))
    if stage in ("X", "all"):
        for (sf, cat), g in scripted.groupby(["script_filename", "category"]):
            for wc in QUESTIONS:
                if wc != cat:
                    J.append(dict(condition="X_wrong_question", input_id=f"{sf}|{wc}", script=sf, category=cat,
                                  text=g.script_text.iloc[0], question=QUESTIONS[wc]))
    if stage in ("A", "all"):
        for _, r in meta.iterrows():
            J.append(dict(condition="A_audio", input_id=f"{r.speaker_name}/{r.script_filename}", script=r.script_filename,
                          category=r.category, audio=r.path, question=r.question))
    if stage in ("B", "all"):
        asr = pd.read_csv(asr_path())
        asr = asr[asr.error.isna() | (asr.error == "")]
        for _, r in asr.iterrows():
            cat = meta.set_index(meta.speaker_name + "/" + meta.script_filename).loc[r.clip_id, "category"]
            J.append(dict(condition="B_asr", input_id=r.clip_id, script=r.script, category=cat, text=str(r.transcript),
                          question=QALL[cat]))
    if stage in ("D", "all"):
        for _, r in meta.iterrows():
            J.append(dict(condition="D_audio_delivery", input_id=f"{r.speaker_name}/{r.script_filename}",
                          script=r.script_filename, category=r.category, audio=r.path, question=r.question))
    if stage == "DET":  # determinism spot check: re-run 5 audio + 5 asr inputs
        J = [dict(j, condition=j["condition"] + "_repeat") for j in jobs("A")[:5]]
    return J


if __name__ == "__main__":
    stages = sys.argv[1].split(",")
    backend = sys.argv[2] if len(sys.argv) > 2 else "2"
    STRICT = os.environ.get("RUBRIC") == "strict"
    CP = STRICT_PROMPT if STRICT else CONTENT_PROMPT
    if STRICT: RUBRIC_VERSION = "content-v2-strict"
    if backend.startswith("gemini"):
        A = GeminiAssessor(backend); MODEL_ID = backend; REV = "api:v1beta"
        OUT = os.path.join(ROOT, "results", "dba02", f"modality_scores_{backend}{'_strict' if STRICT else ''}{'_human' if CORPUS == 'human' else ''}.csv")
    elif backend.startswith("qwen"):
        A = QwenOmniAssessor(4); MODEL_ID = QwenOmniAssessor.REPO; REV = QwenOmniAssessor.REV
        OUT = os.path.join(ROOT, "results", "dba02", f"modality_scores_qwen2.5-omni-3b{'_strict' if STRICT else ''}.csv")
    else:
        A = Assessor(int(backend)); REV = "3060fe34b35ba5d44202ce9ff3c097642914f8f3"
    done = set()
    if os.path.exists(OUT):
        prev = pd.read_csv(OUT)
        done = set(zip(prev.condition, prev.input_id))
    import threading
    from concurrent.futures import ThreadPoolExecutor
    lock = threading.Lock()

    def run_one(j):
        if j["condition"].startswith("D_"):
            prompt = DELIVERY_PROMPT
        elif "audio" in j:
            prompt = CP.format(where="as an audio recording", q=j["question"])
        else:
            prompt = CP.format(where="as a text transcript below", q=j["question"]) + "\n\nTranscript:\n" + j["text"]
        t0 = time.time(); err = ""; raw = ""
        try:
            raw = A(prompt, audio=j.get("audio"))
        except Exception as e:
            err = repr(e)[:500]
        sc = parse(raw)
        row = dict(condition=j["condition"], input_id=j["input_id"], script=j["script"], category=j["category"],
                   model_id=MODEL_ID, model_revision=REV, rubric_version=RUBRIC_VERSION,
                   prompt_hash=hashlib.sha256(prompt.encode()).hexdigest()[:12], decoding=f"temperature=0;thinking={os.environ.get('THINKING','default')}",
                   raw_output=raw, **sc, parse_ok=(sc["delivery"] is not None) if j["condition"].startswith("D_") else all(sc[f] is not None for f in FIELDS[:5]),
                   latency_s=round(time.time() - t0, 2), error=err, ts=time.strftime("%Y-%m-%dT%H:%M:%S"))
        with lock:
            pd.DataFrame([row]).to_csv(OUT, mode="a", header=not os.path.exists(OUT), index=False)
            print(row["condition"], row["input_id"], sc.get("overall"), sc.get("delivery"), row["latency_s"], err[:80], flush=True)

    workers = int(os.environ.get("WORKERS", "1")) if backend.startswith("gemini") else 1
    for st in stages:
        todo = [j for j in jobs(st) if (j["condition"], j["input_id"]) not in done]
        if st in ("A", "D"):  # randomise order so time-of-run is not confounded with voice/accent
            import random; random.Random(SEED_ORDER).shuffle(todo)
        with ThreadPoolExecutor(workers) as ex:
            list(ex.map(run_one, todo))
