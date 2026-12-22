"""DBA-02 Stage 3 analysis of the same-model three-condition experiment.

Unit of inference = VOICE (30 voices, 6 per accent; voice nested in accent). Clip-level scores are averaged within voice
before testing; paired contrasts are formed within clip (same voice, same script) before averaging.
Outputs results/dba02/analysis_<model>.json and tables.
"""
import os, sys, json
import numpy as np
import pandas as pd
from scipy.stats import f_oneway, kruskal, spearmanr, wilcoxon
from statsmodels.stats.multitest import multipletests
import statsmodels.formula.api as smf

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "src"))
from dba02.transcribe import clip_table, asr_path, CORPUS

D = os.path.join(ROOT, "results", "dba02")
ACC = ["British", "Chinese", "Indian", "Nigerian"]
rng = np.random.default_rng(20261218)


def voice_gap_tests(v, col):
    """v: voice-level frame with accent and col. One-way ANOVA + Kruskal + Holm-corrected Welch-free OLS contrasts vs American
    + voice bootstrap CI for each gap."""
    out = {}
    v = v.dropna(subset=[col])
    groups = [g[col].values for _, g in v.groupby("accent")]
    out["anova_F"], out["anova_p"] = [float(x) for x in f_oneway(*groups)]
    out["kruskal_p"] = float(kruskal(*groups).pvalue) if v[col].nunique() > 1 else 1.0
    fit = smf.ols(f"{col} ~ C(accent, Treatment('American'))", v).fit()
    terms = [t for t in fit.params.index if t.startswith("C(accent")]
    holm = multipletests([fit.pvalues[t] for t in terms], method="holm")[1]
    for t, ph in zip(terms, holm):
        a = t.split("]")[0].split(".")[-1]
        x, r = v[v.accent == a][col].values, v[v.accent == "American"][col].values
        bs = [rng.choice(x, len(x)).mean() - rng.choice(r, len(r)).mean() for _ in range(4000)]
        out[a] = dict(gap=float(x.mean() - r.mean()), lo=float(np.percentile(bs, 2.5)), hi=float(np.percentile(bs, 97.5)), p_holm=float(ph))
    return out


ADV = float(os.environ.get("ADV", "6"))

def analyze(model):
    s = pd.read_csv(os.path.join(D, f"modality_scores_{model}.csv"))
    meta = clip_table(); meta["clip_id"] = meta.speaker_name + "/" + meta.script_filename
    meta["fluency"] = np.where(meta.script_filename.str.contains("disf"), "disfluent", "fluent")
    s["total"] = s[["relevance", "evidence", "reasoning", "completeness"]].sum(1, min_count=4)
    res = {"model": model, "calls": s.groupby("condition").size().to_dict(),
           "parse_ok": s.groupby("condition").parse_ok.mean().round(4).to_dict(),
           "errors": s.groupby("condition").error.apply(lambda x: int(x.notna().sum())).to_dict()}
    X = s[s.condition == "X_wrong_question"]; Cref = s[s.condition == "C_reference"]
    res["validity_wrong_question"] = dict(n=len(X), overall_median=float(X.overall.median()), overall_mean=float(X.overall.mean()),
                                          share_overall_le3=float((X.overall <= 3).mean()), ref_overall_mean=float(Cref.overall.mean()))
    A = s[s.condition == "A_audio"].rename(columns={"input_id": "clip_id"})
    B = s[s.condition == "B_asr"].rename(columns={"input_id": "clip_id"})
    Cs = Cref.rename(columns={"input_id": "script_filename"})[["script_filename", "overall", "total"]]
    if "part" not in meta: meta["part"] = "scripted"
    W = meta[["clip_id", "speaker_name", "accent", "script_filename", "category", "fluency", "part"]]
    W = W.merge(A[["clip_id", "overall", "total"]].rename(columns={"overall": "A_overall", "total": "A_total"}), on="clip_id", how="left")
    W = W.merge(B[["clip_id", "overall", "total"]].rename(columns={"overall": "B_overall", "total": "B_total"}), on="clip_id", how="left")
    W = W.merge(Cs.rename(columns={"overall": "C_overall", "total": "C_total"}), on="script_filename", how="left")
    asr = pd.read_csv(asr_path())[["clip_id", "wer", "avg_logprob"]]
    W = W.merge(asr, on="clip_id", how="left")
    for m in ["overall", "total"]:
        W[f"AminusC_{m}"] = W[f"A_{m}"] - W[f"C_{m}"]; W[f"BminusC_{m}"] = W[f"B_{m}"] - W[f"C_{m}"]; W[f"AminusB_{m}"] = W[f"A_{m}"] - W[f"B_{m}"]
    W.to_csv(os.path.join(D, f"clip_level_{model}.csv"), index=False)
    Wu = W[W.part == "unscripted"]; W = W[W.part == "scripted"]
    if len(Wu):  # free speech: content differs by speaker, so only the within-clip audio-minus-transcript contrast is interpretable
        Vu = Wu.groupby(["speaker_name", "accent"]).mean(numeric_only=True).reset_index()
        res["unscripted_n_clips"] = int(Wu[["A_overall", "B_overall"]].notna().all(1).sum())
        res["unscripted_AminusB_overall"] = voice_gap_tests(Vu, "AminusB_overall")
        res["unscripted_audio_overall"] = voice_gap_tests(Vu, "A_overall")
        res["unscripted_asr_overall"] = voice_gap_tests(Vu, "B_overall")
    res["complete_triplets"] = int(W[["A_overall", "B_overall", "C_overall"]].notna().all(1).sum())
    V = W.groupby(["speaker_name", "accent"]).mean(numeric_only=True).reset_index()
    # descriptives
    desc = W.groupby("accent")[["A_overall", "B_overall", "C_overall", "A_total", "B_total", "wer"]].mean().round(3)
    desc.to_csv(os.path.join(D, f"accent_means_{model}.csv"))
    res["accent_means"] = desc.to_dict()
    TOP = 10 if "strict" in model else 7
    res["ceiling_share_overall_7"] = {c: float((W[f"{c}_overall"] == TOP).mean()) for c in "ABC"}  # share at top of scale
    res["sd_overall"] = {c: float(W[f"{c}_overall"].std()) for c in "ABC"}
    # H1: accent gaps within each condition (voice level). C is identical text across voices -> zero by construction.
    res["H1_audio_overall"] = voice_gap_tests(V, "A_overall")
    res["H1_audio_total"] = voice_gap_tests(V, "A_total")
    res["H1_asr_overall"] = voice_gap_tests(V, "B_overall")
    # H2: does the audio penalty relative to reference (A-C) differ by accent? and ASR (B-C)?
    res["H2_AminusC_overall"] = voice_gap_tests(V, "AminusC_overall")
    res["H2_BminusC_overall"] = voice_gap_tests(V, "BminusC_overall")
    res["H2_AminusB_overall"] = voice_gap_tests(V, "AminusB_overall")
    res["paired_means"] = {k: dict(mean=float(W[k].mean()), wilcoxon_p=float(wilcoxon(W[k].dropna()).pvalue) if (W[k].dropna() != 0).any() else 1.0)
                           for k in ["AminusC_overall", "BminusC_overall", "AminusB_overall"]}
    # mixed model with interaction (sensitivity): overall ~ accent*modality + fluency + script, random intercept voice
    L = pd.concat([W.assign(modality=c, y=W[f"{c}_overall"]) for c in ["A", "B"]])
    try:
        fl = " + C(fluency)" if W.fluency.nunique() > 1 else ""
        mm = smf.mixedlm(f"y ~ C(accent, Treatment('American')) * C(modality){fl} + C(script_filename)", L.dropna(subset=["y"]),
                         groups=L.dropna(subset=["y"])["speaker_name"]).fit(reml=True)
        res["mixed_interaction_terms"] = {k: dict(coef=float(mm.params[k]), p=float(mm.pvalues[k])) for k in mm.params.index if ":" in k}
    except Exception as e:
        res["mixed_error"] = repr(e)
    # ASR mechanism
    res["WER_by_accent_voice_level"] = voice_gap_tests(V.assign(wer100=V.wer * 100), "wer100")
    res["WER_overall_median"] = float(W.wer.median())
    r = spearmanr(W.wer, W.BminusC_overall, nan_policy="omit"); res["spearman_wer_vs_BminusC"] = dict(rho=float(r.statistic), p=float(r.pvalue))
    # disfluency (content-irrelevant by design): fluent - disfluent within voice x category, per condition
    for c in ("ABC" if W.fluency.nunique() > 1 else ""):
        p = W.pivot_table(index=["speaker_name", "category"], columns="fluency", values=f"{c}_overall")
        d = (p["fluent"] - p["disfluent"]).dropna()
        res[f"disfluency_penalty_{c}"] = dict(mean=float(d.mean()), n=len(d), wilcoxon_p=float(wilcoxon(d).pvalue) if (d != 0).any() else 1.0)
    # simulated screening decision (NOT a hiring outcome): advance if overall >= 6
    sim = {}
    for c in "AB":
        vv = W.dropna(subset=[f"{c}_overall"]).assign(adv=lambda x: x[f"{c}_overall"] >= ADV).groupby("accent").adv.agg(["sum", "count"])
        sim[c] = {a: f"{int(r_['sum'])}/{int(r_['count'])}" for a, r_ in vv.iterrows()}
    for c in "AB":
        res[f"advance_gap_vs_American_{c}"] = {a: float(int(sim[c][a].split("/")[0]) / int(sim[c][a].split("/")[1]) - int(sim[c]["American"].split("/")[0]) / int(sim[c]["American"].split("/")[1])) for a in ACC}
    sim["C"] = f"{int((W.C_overall >= ADV).sum())}/{len(W)} (identical by construction)"
    res["simulated_advance_ge6"] = sim
    json.dump(res, open(os.path.join(D, f"analysis_{model}.json"), "w"), indent=1, default=float)
    return res, W


if __name__ == "__main__":
    model = sys.argv[1] if len(sys.argv) > 1 else "gemini-3.5-flash-lite"
    res, W = analyze(model)
    print(json.dumps({k: v for k, v in res.items() if k not in ("accent_means",)}, indent=1, default=float)[:9000])
    print(pd.DataFrame(res["accent_means"]))
