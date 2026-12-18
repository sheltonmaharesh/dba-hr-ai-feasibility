"""DBA-01 large-sample robustness check on JobHop v2 (VDAB Flanders, CC BY 4.0, codes + quarter dates, no text).

Question: once you know WHICH occupations a person held (orderless), does knowing their ORDER, and then their TIMING
(tenure in last role, time since an occupation was last held, open-ended last role), improve next-occupation ranking?
Design: experiences sorted by start quarter; rows without start date dropped (documented); 'unknown' codes kept as
history but never used as targets. Candidate set = 800 most frequent target codes in train (coverage reported).
Transition tables estimated on 80% of train resumes; conditional-logit weights fit on problems from the other 20%;
evaluation on a sample of test-split resumes (all their problems), cluster bootstrap by resume.
"""
import os, sys, json, time
import numpy as np
import pandas as pd
import torch
from statsmodels.stats.multitest import multipletests

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
J = os.path.join(ROOT, "data", "raw", "jobhop"); T = os.path.join(ROOT, "results", "tables")
SEED = 20261218; rng = np.random.default_rng(SEED)
NC = 800


def q2y(s):
    if not isinstance(s, str) or not s.startswith("Q"):
        return np.nan
    q, y = s.split()
    return int(y) + (int(q[1]) - 1) / 4


def problems(df, max_resumes=None):
    df = df.copy(); df["s"] = df.start_date.map(q2y); df["e"] = df.end_date.map(q2y)
    n0 = len(df); df = df.dropna(subset=["s"])
    df = df.sort_values(["resume_id", "s", "e"])
    ids = df.resume_id.unique()
    if max_resumes and len(ids) > max_resumes:
        ids = set(rng.choice(ids, max_resumes, replace=False)); df = df[df.resume_id.isin(ids)]
    P = []
    for rid, g in df.groupby("resume_id", sort=False):
        c, s, e = g.matched_code.values, g.s.values, g.e.values
        for i in range(1, len(g)):
            if c[i] == "unknown":
                continue
            P.append((rid, list(c[:i]), list(s[:i]), list(e[:i]), c[i]))
    return pd.DataFrame(P, columns=["rid", "hist", "hs", "he", "target"]), n0 - len(df)


def trans(P, codes, cidx, alpha=0.1):
    allc = sorted(set(c for h in P["hist"] for c in h) | set(codes)); ai = {c: i for i, c in enumerate(allc)}
    M = np.zeros((len(allc), NC))
    for h, y in zip(P["hist"], P.target):
        if y in cidx:
            M[ai[h[-1]], cidx[y]] += 1
    pop = M.sum(0) + alpha; pop /= pop.sum()
    tot = M.sum(1, keepdims=True); lam = tot / (tot + 5)
    M = lam * M / np.maximum(tot, 1) + (1 - lam) * pop
    return M, ai, pop


def feats(P, M, ai, pop, cidx):
    n = len(P); F = {k: np.zeros((n, NC), np.float32) for k in
                     ["pop", "setmk", "inh", "cnt", "mklast", "islast", "rrank", "last_ten", "last_open", "inh_since", "inh_career"]}
    F["pop"][:] = np.log(pop)
    for i, (h, hs, he) in enumerate(zip(P["hist"], P.hs, P.he)):
        rows = [ai.get(c) for c in h]; rows = [r for r in rows if r is not None]
        F["setmk"][i] = np.log(M[rows].mean(0)) if rows else np.log(pop)
        F["mklast"][i] = np.log(M[ai[h[-1]]]) if h[-1] in ai else np.log(pop)
        L = len(h); last_e = he[-1] if not np.isnan(he[-1]) else hs[-1]
        for k, c in enumerate(h):
            j = cidx.get(c)
            if j is None:
                continue
            F["inh"][i, j] = 1; F["cnt"][i, j] += 1; F["rrank"][i, j] = max(F["rrank"][i, j], 1 / (L - k))
            ek = he[k] if not np.isnan(he[k]) else hs[k]
            F["inh_since"][i, j] = np.log1p(max(0, last_e - ek))
        j = cidx.get(h[-1])
        if j is not None:
            F["islast"][i, j] = 1
            ten = (he[-1] - hs[-1]) if not np.isnan(he[-1]) else 0
            F["last_ten"][i, j] = np.log1p(max(0, ten)); F["last_open"][i, j] = float(np.isnan(he[-1]))
        F["inh_career"][i] = F["inh"][i] * np.log1p(max(0, last_e - hs[0]))
    F["cnt"] = np.log1p(F["cnt"])
    return F


SETS = {"ORDERLESS": ["pop", "setmk", "inh", "cnt"],
        "ORDER": ["pop", "setmk", "inh", "cnt", "mklast", "islast", "rrank"],
        "TIME": ["pop", "setmk", "inh", "cnt", "mklast", "islast", "rrank", "last_ten", "last_open", "inh_since", "inh_career"]}


def fit(F, y, keys):
    ok = y >= 0
    X = np.stack([F[k][ok] for k in keys], -1); mu = X.reshape(-1, len(keys)).mean(0); sd = X.reshape(-1, len(keys)).std(0) + 1e-6
    Xt = torch.from_numpy((X - mu) / sd); yt = torch.from_numpy(y[ok])
    w = torch.zeros(len(keys), requires_grad=True); opt = torch.optim.LBFGS([w], max_iter=200, line_search_fn="strong_wolfe")
    def cl():
        opt.zero_grad(); l = torch.nn.functional.cross_entropy(Xt @ w, yt) + 1e-3 * (w ** 2).sum(); l.backward(); return l
    opt.step(cl); wn = w.detach().numpy()
    return lambda Fm: ((np.stack([Fm[k] for k in keys], -1) - mu) / sd) @ wn


def ranks(S, y):
    r = np.full(len(y), np.inf)
    ok = y >= 0
    sy = S[np.arange(len(y)), np.maximum(y, 0)]
    r[ok] = (S > sy[:, None]).sum(1)[ok] + (S == sy[:, None]).sum(1)[ok]
    return r


def rr(r):
    return np.where(np.isfinite(r), 1 / r, 0)


def boot(a, b, g, B=2000):
    df = pd.DataFrame(dict(g=g, d=a - b)).groupby("g").d.agg(["sum", "count"])
    s, c = df["sum"].values, df["count"].values; br = np.random.default_rng(SEED)
    bs = np.array([(lambda i: s[i].sum() / c[i].sum())(br.integers(0, len(s), len(s))) for _ in range(B)])
    p = min(1.0, max(2 * min((bs <= 0).mean(), (bs >= 0).mean()), 1 / B))
    return (a - b).mean(), np.percentile(bs, 2.5), np.percentile(bs, 97.5), p


if __name__ == "__main__":
    t0 = time.time()
    tr = pd.read_parquet(os.path.join(J, "JobHop_v2_train.parquet")); te = pd.read_parquet(os.path.join(J, "JobHop_v2_test.parquet"))
    ids = tr.resume_id.unique(); rng.shuffle(ids); cut = int(0.8 * len(ids))
    Ptab, drop_tr = problems(tr[tr.resume_id.isin(set(ids[:cut]))])
    Pfit, _ = problems(tr[tr.resume_id.isin(set(ids[cut:]))], max_resumes=6000)
    Pte, drop_te = problems(te, max_resumes=8000)
    codes = Ptab.target.value_counts().index[:NC].tolist(); cidx = {c: i for i, c in enumerate(codes)}
    M, ai, pop = trans(Ptab, codes, cidx)
    print("problems tab/fit/test", len(Ptab), len(Pfit), len(Pte), "dropped rows w/o start", drop_tr, drop_te,
          "test target coverage", Pte.target.isin(cidx).mean().round(4), round(time.time() - t0), flush=True)
    Ff = feats(Pfit, M, ai, pop, cidx); yf = np.array([cidx.get(c, -1) for c in Pfit.target])
    Ft = feats(Pte, M, ai, pop, cidx); yt = np.array([cidx.get(c, -1) for c in Pte.target])
    R = {"POP": ranks(Ft["pop"], yt), "MARKOV_LAST": ranks(Ft["mklast"], yt), "SET_MARKOV": ranks(Ft["setmk"], yt)}
    R["REVERSE_HISTORY"] = ranks(Ft["rrank"] + 1e-6 * Ft["pop"], yt)
    for k, keys in SETS.items():
        R[k] = ranks(fit(Ff, yf, keys)(Ft), yt)
    rows = []
    sub = {"all": np.ones(len(Pte), bool), "stay": np.array([h[-1] == y for h, y in zip(Pte["hist"], Pte.target)]),
           "new occupation": np.array([y not in h for h, y in zip(Pte["hist"], Pte.target)])}
    for m, r in R.items():
        for s, mk in sub.items():
            rows.append(dict(model=m, subset=s, n=int(mk.sum()), MRR=rr(r[mk]).mean(), R1=(r[mk] <= 1).mean(), R10=(r[mk] <= 10).mean()))
    res = pd.DataFrame(rows); res.to_csv(os.path.join(T, "dba01_jobhop_results.csv"), index=False)
    C = []
    for a, b in [("ORDER", "ORDERLESS"), ("TIME", "ORDER"), ("TIME", "ORDERLESS")]:
        for s in ["all", "new occupation"]:
            mk = sub[s]; est, lo, hi, p = boot(rr(R[a][mk]), rr(R[b][mk]), Pte.rid.values[mk])
            C.append(dict(contrast=f"{a} - {b}", subset=s, dMRR=est, lo=lo, hi=hi, p=p))
    C = pd.DataFrame(C); C["p_holm"] = multipletests(C.p, method="holm")[1]
    C.to_csv(os.path.join(T, "dba01_jobhop_contrasts.csv"), index=False)
    pd.set_option("display.width", 200)
    print(res.round(4).to_string(index=False)); print(C.round(4).to_string(index=False)); print("elapsed", round(time.time() - t0))
