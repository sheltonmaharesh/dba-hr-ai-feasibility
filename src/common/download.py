"""Download pinned public datasets and write a provenance manifest (sha256, revision, license)."""
import hashlib, json, os, sys, datetime
from huggingface_hub import hf_hub_download, HfApi

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(ROOT, "data", "raw")
MAN = os.path.join(ROOT, "data", "manifests", "manifest.jsonl")

SOURCES = {
    "techwolf": ("TechWolf/anonymous-working-histories", "300f78901132de9c388e8b4101d84d148f9ba65a",
                 ["README.md", "train.csv", "validation.csv", "test.csv"]),
    "jobhop": ("Ysskn/JobHop", "0fea5d5cab331e7d5e19d8215895539abd43ef14",
               ["README.md", "JobHop_v2_train.parquet", "JobHop_v2_val.parquet", "JobHop_v2_test.parquet", "ESCO Groups"]),
    "multispeak_synth_meta": ("multispeak/accent-synthetic-voices", "9e41afe1a8b995d2091b602b424c11e4de8e27f6",
                              ["README.md", "metadata.csv", "elevenlabs_metadata.csv", "scripts.csv", "speaker_ids.csv"]),
}

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

def record(key, repo, rev, fn, path, lic):
    with open(MAN, "a") as m:
        m.write(json.dumps(dict(source=key, repo=f"hf:datasets/{repo}", revision=rev, file=fn, bytes=os.path.getsize(path),
                                sha256=sha256(path), license=lic, accessed=datetime.date.today().isoformat())) + "\n")

def get(key, repo, rev, files):
    lic = (HfApi().dataset_info(repo, revision=rev).card_data or {}).get("license")
    for fn in files:
        p = hf_hub_download(repo, fn, repo_type="dataset", revision=rev, local_dir=os.path.join(RAW, key))
        record(key, repo, rev, fn, p, lic)
        print(key, fn, os.path.getsize(p))

if __name__ == "__main__":
    which = sys.argv[1:] or list(SOURCES)
    for k in which:
        if k == "multispeak_hiring_audio":
            repo, rev, _ = SOURCES["multispeak_synth_meta"]
            fs = [f.rfilename for f in HfApi().dataset_info(repo, revision=rev).siblings if "/improved-" in f.rfilename]
            get(k, repo, rev, fs)
        else:
            get(k, *SOURCES[k])
