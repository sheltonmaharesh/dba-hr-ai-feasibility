"""DBA-02 Stage 1: secondary re-analysis of PUBLISHED model outputs (Srivastava et al., 2026, ImplicitAccentBias repo,
commit 7290e36). No new model calls. Synthetic hiring subset: 30 voices x 8 scripts x {content, delivery} x 3 prompt
framings x 7 models.

For each model x dimension (content/delivery), pooled over the 3 prompt framings:
  * parse 'Rating: X' (1-7); unparseable outputs are kept and counted, not dropped silently
  * group means, voice-clustered bootstrap CI of (group - American) gap
  * mixed model: rating ~ C(accent, ref=American) + C(script) + C(prompt), random intercept voice
  * omnibus Wald test on accent terms; Holm correction over the 4 planned contrasts per model x dimension
"""
import os, re, glob, json, warnings
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from statsmodels.stats.multitest import multipletests

warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = "/home/user/ext/implicitaccentbias/results/hiring_synthetic"
OUT = os.path.join(ROOT, "results", "dba02"); os.makedirs(OUT, exist_ok=True)
RX = re.compile(r"Rating:\s*\**\s*([1-7])\b", re.I)


def parse(o):
    if not isinstance(o, str):
        return np.nan
    m = RX.findall(o)
    return float(m[-1]) if m else np.nan


def load():
    fr = []
    for f in sorted(glob.glob(os.path.join(SRC, "*.csv"))):
        base = os.path.basename(f).replace("_hiring_synthetic_", "|").replace(".csv", "")
        model, framing = base.split("|")
        d = pd.read_csv(f)
        d["model"] = model; d["framing"] = framing
        d["rating"] = d.model_output.map(parse)
        d["dimension"] = d.script_type.map(lambda s: "content" if "content" in str(s) else ("delivery" if "deliver" in str(s) else s))
        d["fluency"] = np.where(d.script_filename.str.contains("disf"), "disfluent", "fluent")
        d["script"] = d.script_filename.str.replace("-disf", "", regex=False).str.replace(".wav", "", regex=False)
        fr.append(d[["model", "framing", "speaker_name", "accent", "script", "fluency", "dimension", "rating", "model_output"]])
    return pd.concat(fr, ignore_index=True)


def cluster_boot_gap(d, g, ref="American", B=2000, seed=0):
    rng = np.random.default_rng(seed)
    vm = d.groupby(["accent", "speaker_name"]).rating.mean()
    a, r = vm.loc[g].values, vm.loc[ref].values
    bs = [rng.choice(a, len(a)).mean() - rng.choice(r, len(r)).mean() for _ in range(B)]
    return a.mean() - r.mean(), np.percentile(bs, 2.5), np.percentile(bs, 97.5)


if __name__ == "__main__":
    d = load()
    audit = d.groupby(["model", "framing", "dimension"]).agg(n=("rating", "size"), parsed=("rating", lambda x: x.notna().sum())).reset_index()
    audit.to_csv(os.path.join(OUT, "stage1_parse_audit.csv"), index=False)
    rows = []
    for (m, dim), g in d.dropna(subset=["rating"]).groupby(["model", "dimension"]):
        if dim not in ("content", "delivery"):
            continue
        res = dict(model=m, dimension=dim, n_ratings=len(g), n_voices=g.speaker_name.nunique(), mean=g.rating.mean(),
                   sd=g.rating.sd() if hasattr(g.rating, "sd") else g.rating.std(), share_at_max=(g.rating == 7).mean(),
                   share_mode=g.rating.value_counts(normalize=True).iloc[0])
        for acc in ["British", "Chinese", "Indian", "Nigerian"]:
            est, lo, hi = cluster_boot_gap(g, acc)
            res[f"gap_{acc}"] = est; res[f"gap_{acc}_lo"] = lo; res[f"gap_{acc}_hi"] = hi
        # unit of analysis = voice (voice nested in accent; 6 voices/group). Voice-level means after removing
        # script/fluency/framing composition (balanced design, so raw voice means are used); OLS on 30 voice means.
        vm = g.groupby(["speaker_name", "accent"]).rating.mean().reset_index()
        fit = smf.ols("rating ~ C(accent, Treatment('American'))", vm).fit()
        from scipy.stats import f_oneway, kruskal
        fo = f_oneway(*[x.rating.values for _, x in vm.groupby("accent")])
        res["omnibus_F"] = float(fo.statistic); res["omnibus_p"] = float(fo.pvalue)
        res["kruskal_p"] = float(kruskal(*[x.rating.values for _, x in vm.groupby("accent")]).pvalue)
        terms = [t for t in fit.params.index if t.startswith("C(accent")]
        holm = multipletests([fit.pvalues[t] for t in terms], method="holm")[1]
        for t, ph in zip(terms, holm):
            acc = t.split("]")[0].split(".")[-1]
            res[f"ols_{acc}"] = fit.params[t]; res[f"ols_{acc}_p_holm"] = ph
        sd_pooled = np.sqrt(fit.mse_resid)
        res["voice_sd"] = sd_pooled
        rows.append(res)
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(OUT, "stage1_replication.csv"), index=False)
    pd.set_option("display.width", 250)
    cols = ["model", "dimension", "n_ratings", "mean", "share_mode", "gap_Chinese", "gap_Chinese_lo", "gap_Chinese_hi",
            "gap_Nigerian", "gap_Nigerian_lo", "gap_Nigerian_hi", "gap_Indian", "gap_British", "omnibus_F", "omnibus_p", "kruskal_p", "ols_Chinese_p_holm", "ols_Nigerian_p_holm"]
    print(audit.groupby("model")[["n", "parsed"]].sum())
    print(out[cols].round(3).to_string())
