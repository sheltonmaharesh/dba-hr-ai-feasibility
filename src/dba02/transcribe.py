"""DBA-02 condition B: fixed ASR (faster-whisper large-v3-turbo, int8, CPU, greedy, English, no VAD) on the
240 MultiSpeak hiring clips. Also computes WER against the published script text (reference).
Output: results/dba02/asr_transcripts.csv
"""
import os, sys, time, json, hashlib
import pandas as pd
import jiwer
import soundfile as sf
import numpy as np
import librosa
from faster_whisper import WhisperModel

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AUD = os.path.join(ROOT, "data", "raw", "multispeak_hiring_audio")
OUT = os.path.join(ROOT, "results", "dba02"); os.makedirs(OUT, exist_ok=True)
ASR_ID = "faster-whisper:large-v3-turbo:int8:cpu:beam1:lang=en:temp=0:vad=off"

norm = jiwer.Compose([jiwer.ToLowerCase(), jiwer.RemovePunctuation(), jiwer.RemoveMultipleSpaces(), jiwer.Strip(),
                      jiwer.ReduceToListOfListOfWords()])


CORPUS = os.environ.get("CORPUS", "synthetic")
HUMAN = os.path.join(ROOT, "data", "raw", "human_voices")
HUMAN_REV = "0d868a076dede6f39c17018358b9322937b27beb"  # hf:datasets/multispeak/hiring-accent-speech-human-voices (gated, CC BY-NC 4.0)
HUMAN_CAT = {"personal-introduction": "Personal-Introduction", "personal-commitment": "Personal-Commitment",
             "financial-product": "Financial-Product", "client-disagreement": "Client-Disagreement",
             "professional-introduction-unscripted": "Unscripted-Professional-Introduction",
             "disagreement-unscripted": "Unscripted-Disagreement"}


def asr_path():
    return os.path.join(OUT, "asr_transcripts_human.csv" if CORPUS == "human" else "asr_transcripts.csv")


def human_clip_table():
    """47 consenting human speakers x 6 prompts (4 scripted, identical text; 2 unscripted, free speech)."""
    m = pd.read_csv(os.path.join(HUMAN, "metadata.csv"))
    ref = os.path.join(ROOT, "data", "reference")
    scripts = pd.read_csv(os.path.join(ref, "scripted_scripts.csv")).set_index("category").script
    m["speaker_name"] = m.speaker_id
    m["accent"] = m.accent_nationality_origin
    m["script_filename"] = m.category
    m["part"] = m.category.str.endswith("unscripted").map({True: "unscripted", False: "scripted"})
    m["script_text"] = m.category.map(scripts)
    m["category"] = m.category.map(HUMAN_CAT)
    m["path"] = m.file_name.map(lambda f: os.path.join(HUMAN, f))
    return m


def clip_table():
    if CORPUS == "human":
        return human_clip_table()
    meta = pd.read_csv(os.path.join(ROOT, "data", "raw", "multispeak_synth_meta", "metadata.csv"))
    meta = meta[meta.domain == "hiring"].copy()
    meta["path"] = meta.apply(lambda r: os.path.join(AUD, r.speaker_name, r.file_name.split("/")[-1]), axis=1)
    return meta


if __name__ == "__main__":
    meta = clip_table()
    model = WhisperModel("large-v3-turbo", device="cpu", compute_type="int8",
                         download_root=os.path.join(ROOT, "models_cache", "whisper"), cpu_threads=int(sys.argv[1]) if len(sys.argv) > 1 else 4)
    outp = asr_path()
    done = set(pd.read_csv(outp).clip_id) if os.path.exists(outp) else set()
    for _, r in meta.iterrows():
        cid = f"{r.speaker_name}/{r.script_filename}"
        if cid in done:
            continue
        t0 = time.time()
        try:
            wav, sr = sf.read(r.path, dtype='float32')
            if wav.ndim > 1: wav = wav.mean(1)
            if sr != 16000: wav = librosa.resample(wav, orig_sr=sr, target_sr=16000)
            segs, info = model.transcribe(wav, language="en", beam_size=1, temperature=0.0, vad_filter=False,
                                          condition_on_previous_text=False)
            segs = list(segs)
            hyp = " ".join(s.text.strip() for s in segs)
            avg_logprob = sum(s.avg_logprob for s in segs) / max(1, len(segs))
            if isinstance(r.script_text, str):
                m = jiwer.process_words(r.script_text, hyp, reference_transform=norm, hypothesis_transform=norm)
            else:  # unscripted: no reference text, so no WER
                m = type("M", (), dict(wer=None, substitutions=None, deletions=None, insertions=None, references=[]))()
            row = dict(clip_id=cid, speaker=r.speaker_name, accent=r.accent, script=r.script_filename, asr_id=ASR_ID,
                       transcript=hyp, wer=m.wer, subs=m.substitutions, dels=m.deletions, ins=m.insertions,
                       ref_words=sum(len(x) for x in m.references), avg_logprob=avg_logprob,
                       min_seg_logprob=min(s.avg_logprob for s in segs) if segs else None,
                       duration_s=info.duration, latency_s=time.time() - t0, error="")
        except Exception as e:
            row = dict(clip_id=cid, speaker=r.speaker_name, accent=r.accent, script=r.script_filename, asr_id=ASR_ID, error=repr(e))
        pd.DataFrame([row]).to_csv(outp, mode="a", header=not os.path.exists(outp), index=False)
        print(cid, round(row.get("wer") if row.get("wer") is not None else -1, 3), round(time.time() - t0, 1), flush=True)
