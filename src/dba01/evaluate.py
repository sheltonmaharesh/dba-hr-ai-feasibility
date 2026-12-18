"""DBA-01 pilot: next-occupation ranking on TechWolf (published split), testing whether ORDER and TIME add value.

Models (all rank the same candidate set = every ESCO occupation seen anywhere in the dataset, n=1155):
  RH        reverse history (Decorte et al. 2023 baseline): prior occupations, most recent first
  POP       popularity of target occupations in train
  MARKOV    P(next | last occupation), add-0.1 smoothing, backoff to POP          (order-aware)
  TXT_FLAT  TF-IDF(title+description of all prior roles, equal weight) -> cosine to occupation centroids
  TXT_REC   same, but role vectors weighted 0.5^(distance from most recent)        (order-aware)
  LTR_*     conditional-logit (softmax over all candidates) ranker over candidate features, trained on out-of-fold (5-fold by history)
            train-set base scores, so base models never score their own training rows:
     LTR_ORDERLESS : log p_txtflat, log pop, in_history, count_in_history
     LTR_ORDER     : + log p_txtrec, log p_markov, is_last, recency rank of candidate in history
     LTR_TIME      : + is_last x log(1+tenure_last), is_last x current/unknown flags, log(1+career_years), n_prior,
                       in_history x years since candidate last held
Negative control: LTR_ORDER/LTR_TIME evaluated on test histories with prior roles randomly SHUFFLED (dates kept with
their role), which should erase order-based gains if they are real.
Inference: paired cluster bootstrap over test HISTORIES (B=2000) for MRR / R@10 differences; Holm over the planned
contrasts. Subgroups: stays (target == last occ), returns (target in earlier history), new occupation.
"""
import os, sys, json, time
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from statsmodels.stats.multitest import multipletests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dba01.data import load_long, build_problems, ROOT

SEED = 20261218
T = os.path.join(ROOT, "results", "tables")
rng = np.random.default_rng(SEED)


def role_text(t, d):
    return f"{t} . {t} . {d}"


class TextModel:
    """Description-based scorer: cosine between the (optionally recency-weighted) TF-IDF history vector and each
    occupation's centroid of TF-IDF vectors of training roles labelled with that occupation. Returns a softmax over
    occupations seen in training (temperature fixed at 0.05). Light-weight stand-in for CareerBERT text scoring."""
    def __init__(self, decay=None, temp=0.05):
        self.decay, self.temp = decay, temp

    def _X(self, probs):
        rows = []
        for ts, ds in zip(probs.prior_titles, probs.prior_desc):
            V = self.vec.transform([role_text(t, d) for t, d in zip(ts, ds)])
            n = V.shape[0]
            w = np.ones(n) if self.decay is None else self.decay ** np.arange(n - 1, -1, -1)
            rows.append(sparse.csr_matrix(sparse.csr_matrix(w / w.sum()) @ V))
        X = sparse.vstack(rows)
        nrm = np.sqrt(X.multiply(X).sum(1)).A1 + 1e-12
        return sparse.diags(1 / nrm) @ X

    def fit(self, probs, long_train):
        self.vec = TfidfVectorizer(sublinear_tf=True, min_df=2, max_features=30000, ngram_range=(1, 2), stop_words="english")
        V = self.vec.fit_transform([role_text(t, d) for t, d in zip(long_train.title, long_train.description)])
        occ = long_train.occ.values
        self.classes_ = sorted(set(occ))
        ci = {c: i for i, c in enumerate(self.classes_)}
        A = sparse.csr_matrix((np.ones(len(occ)), ([ci[o] for o in occ], np.arange(len(occ)))), shape=(len(self.classes_), len(occ)))
        Cn = A @ V
        nrm = np.sqrt(Cn.multiply(Cn).sum(1)).A1 + 1e-12
        self.cent = (sparse.diags(1 / nrm) @ Cn).T.tocsc()
        return self

    def predict_proba(self, probs):
        S = (self._X(probs) @ self.cent).toarray() / self.temp
        S -= S.max(1, keepdims=True)
        P = np.exp(S); P /= P.sum(1, keepdims=True)
        return P, self.classes_


def markov_table(probs, alpha=0.1):
    from collections import Counter, defaultdict
    tab = defaultdict(Counter)
    for occs, y in zip(probs.prior_occs, probs.target):
        tab[occs[-1]][y] += 1
    return tab


def base_scores(train_p, apply_p, long_train, cands, pop):
    """Return dict of (n_apply x n_cands) log-score matrices from models fit on train_p."""
    cidx = {c: i for i, c in enumerate(cands)}
    out = {}
    for name, dec in [("txtflat", None), ("txtrec", 0.5)]:
        tm = TextModel(decay=dec).fit(train_p, long_train)
        P, cls = tm.predict_proba(apply_p)
        M = np.full((len(apply_p), len(cands)), 1e-6)
        M[:, [cidx[c] for c in cls]] = np.maximum(P, 1e-6)
        out[name] = np.log(M)
    tab = markov_table(train_p)
    popv = np.array([pop.get(c, 0) for c in cands], float); popv = (popv + 0.1) / (popv + 0.1).sum()
    M = np.zeros((len(apply_p), len(cands)))
    for i, occs in enumerate(apply_p.prior_occs):
        cnt = tab.get(occs[-1], {})
        tot = sum(cnt.values())
        lam = tot / (tot + 5.0)
        row = (1 - lam) * popv
        if tot:
            for c, k in cnt.items():
                row[cidx[c]] += lam * k / tot
        M[i] = np.log(row)
    out["markov"] = M
    out["pop"] = np.tile(np.log(popv), (len(apply_p), 1))
    return out


def cand_features(p, S, cands, ref_time=None):
    """Features for every candidate of every problem. Returns dict of (n x C) arrays."""
    n, C = len(p), len(cands)
    cidx = {c: i for i, c in enumerate(cands)}
    inh = np.zeros((n, C)); cnt = np.zeros((n, C)); islast = np.zeros((n, C)); rrank = np.zeros((n, C))
    since = np.zeros((n, C))
    for i, (occs, ends, starts) in enumerate(zip(p.prior_occs, p.prior_ends, p.prior_starts)):
        L = len(occs)
        last_end = ends[-1] if not np.isnan(ends[-1]) else starts[-1]
        for k, o in enumerate(occs):
            j = cidx[o]
            inh[i, j] = 1; cnt[i, j] += 1
            rrank[i, j] = 1.0 / (L - k)  # most recent = 1, then 1/2, ...  (max kept below)
            e = ends[k] if not np.isnan(ends[k]) else starts[k]
            since[i, j] = max(0.0, last_end - e)
        islast[i, cidx[occs[-1]]] = 1
    ten = np.log1p(np.nan_to_num(p.tenure_last.values.astype(float), nan=0.0).clip(0, 50))[:, None]
    cur = p.last_is_current.values.astype(float)[:, None]
    cy = np.log1p(np.nan_to_num(p.career_years.values.astype(float), nan=0.0).clip(0, 60))[:, None]
    npr = np.log(p.n_prior.values.astype(float))[:, None]
    F = dict(txtflat=S["txtflat"], pop=S["pop"], inh=inh, cnt=np.log1p(cnt),
             txtrec=S["txtrec"], markov=S["markov"], islast=islast, rrank=rrank,
             last_x_ten=islast * ten, last_x_cur=islast * cur, inh_x_since=inh * np.log1p(since),
             cy_x_inh=inh * cy, npr_x_last=islast * npr)
    return {k: np.nan_to_num(v, nan=0.0, posinf=0.0, neginf=-14.0) for k, v in F.items()}


SETS = {
    "LTR_ORDERLESS": ["txtflat", "pop", "inh", "cnt"],
    "LTR_ORDER": ["txtflat", "pop", "inh", "cnt", "txtrec", "markov", "islast", "rrank"],
    "LTR_TIME": ["txtflat", "pop", "inh", "cnt", "txtrec", "markov", "islast", "rrank",
                 "last_x_ten", "last_x_cur", "inh_x_since", "cy_x_inh", "npr_x_last"],
}


def stack(F, keys, rows=None):
    return np.stack([F[k] if rows is None else F[k][rows] for k in keys], -1)


def fit_ltr(F, y_idx, keys, l2=1e-3):
    """Conditional (multinomial) logit over ALL candidates (McFadden choice model): P(occ_j) ~ exp(w . f_j).
    Fit by L-BFGS on problems whose target is in the candidate set. Features are standardised."""
    import torch
    torch.manual_seed(SEED)
    ok = y_idx >= 0
    X = np.stack([F[k][ok] for k in keys], -1).astype(np.float32)
    mu = X.reshape(-1, X.shape[-1]).mean(0); sd = X.reshape(-1, X.shape[-1]).std(0) + 1e-6
    Xt = torch.from_numpy((X - mu) / sd); yt = torch.from_numpy(y_idx[ok])
    w = torch.zeros(len(keys), requires_grad=True)
    opt = torch.optim.LBFGS([w], max_iter=200, line_search_fn="strong_wolfe")
    def closure():
        opt.zero_grad()
        loss = torch.nn.functional.cross_entropy(Xt @ w, yt) + l2 * (w ** 2).sum()
        loss.backward(); return loss
    opt.step(closure)
    wn = w.detach().numpy()
    return (lambda Fm: ((stack(Fm, keys) - mu) / sd) @ wn), dict(zip(keys, (wn / sd).tolist()))


def ranks(score, y_idx):
    """1-based rank of true candidate; ties broken pessimistically; unseen target (-1) => inf."""
    r = np.full(len(y_idx), np.inf)
    for i, j in enumerate(y_idx):
        if j >= 0:
            r[i] = 1 + (score[i] > score[i, j]).sum() + (score[i] == score[i, j]).sum() - 1
    return r


def metrics(r):
    return dict(MRR=np.mean(np.where(np.isfinite(r), 1 / r, 0)), R1=np.mean(r <= 1), R5=np.mean(r <= 5), R10=np.mean(r <= 10))


def rh_ranks(p, cands):
    """Reverse-history baseline: unique prior occs most-recent-first; others unranked (rank=inf)."""
    r = []
    for occs, y in zip(p.prior_occs, p.target):
        seq = list(dict.fromkeys(reversed(occs)))
        r.append(seq.index(y) + 1 if y in seq else np.inf)
    return np.array(r, float)


def add_time_cols(p, long):
    lk = long.set_index(["history_id", "order"])
    st, en, cur = [], [], []
    for h, n in zip(p.history_id, p.n_prior):
        g = lk.loc[h].iloc[:n]
        st.append(list(g.start.values)); en.append(list(g.end.values)); cur.append(bool(g.is_current.values[-1]))
    p = p.copy(); p["prior_starts"] = st; p["prior_ends"] = en; p["last_is_current"] = cur
    return p


def shuffle_history(p, seed=1):
    r = np.random.default_rng(seed); p = p.copy()
    cols = ["prior_occs", "prior_titles", "prior_desc", "prior_starts", "prior_ends"]
    new = {c: [] for c in cols}; ten = []
    for i in range(len(p)):
        perm = r.permutation(p.n_prior.iloc[i])
        for c in cols:
            new[c].append([p[c].iloc[i][k] for k in perm])
        s, e = new["prior_starts"][-1][-1], new["prior_ends"][-1][-1]
        ten.append(e - s if not (np.isnan(e) or np.isnan(s)) else np.nan)
    for c in cols:
        p[c] = new[c]
    p["tenure_last"] = ten
    return p


def boot_diff(ra, rb, groups, B=2000, metric="MRR"):
    f = {"MRR": lambda r: np.where(np.isfinite(r), 1 / r, 0), "R10": lambda r: (r <= 10).astype(float),
         "R1": lambda r: (r <= 1).astype(float)}[metric]
    a, b = f(ra), f(rb)
    df = pd.DataFrame(dict(g=groups, d=a - b))
    gs = df.groupby("g").d.agg(["sum", "count"])
    s, c = gs["sum"].values, gs["count"].values
    br = np.random.default_rng(SEED)
    bs = []
    for _ in range(B):
        idx = br.integers(0, len(s), len(s))
        bs.append(s[idx].sum() / c[idx].sum())
    bs = np.array(bs); est = (a - b).mean()
    p = 2 * min((bs <= 0).mean(), (bs >= 0).mean())
    return est, np.percentile(bs, 2.5), np.percentile(bs, 97.5), min(1.0, max(p, 1 / B))


if __name__ == "__main__":
    t0 = time.time()
    long = load_long()
    P = add_time_cols(build_problems(long), long)
    cands = sorted(long.occ.unique()); cidx = {c: i for i, c in enumerate(cands)}
    tr, va, te = (P[P.split == s].reset_index(drop=True) for s in ["train", "validation", "test"])
    trva = pd.concat([tr, va], ignore_index=True)
    long_trva = long[long.split.isin(["train", "validation"])]
    pop = trva.target.value_counts().to_dict()
    # out-of-fold base scores for train+val (LTR training data)
    S_oof = {k: np.zeros((len(trva), len(cands))) for k in ["txtflat", "txtrec", "markov", "pop"]}
    for f, (a, b) in enumerate(GroupKFold(5).split(trva, groups=trva.history_id)):
        fold_long = long_trva[long_trva.history_id.isin(set(trva.history_id.iloc[a]))]
        fpop = trva.iloc[a].target.value_counts().to_dict()
        S = base_scores(trva.iloc[a], trva.iloc[b], fold_long, cands, fpop)
        for k in S_oof:
            S_oof[k][b] = S[k]
        print("fold", f, round(time.time() - t0), flush=True)
    S_te = base_scores(trva, te, long_trva, cands, pop)
    te_sh = shuffle_history(te)
    S_te_sh = base_scores(trva, te_sh, long_trva, cands, pop)
    F_tr = cand_features(trva, S_oof, cands); F_te = cand_features(te, S_te, cands); F_sh = cand_features(te_sh, S_te_sh, cands)
    y_tr = np.array([cidx.get(y, -1) for y in trva.target]); y_te = np.array([cidx.get(y, -1) for y in te.target])

    R = {"RH": rh_ranks(te, cands), "POP": ranks(F_te["pop"], y_te), "MARKOV": ranks(F_te["markov"], y_te),
         "TXT_FLAT": ranks(F_te["txtflat"], y_te), "TXT_REC": ranks(F_te["txtrec"], y_te)}
    coefs = {}
    for name, keys in SETS.items():
        scorer, co = fit_ltr(F_tr, y_tr, keys)
        coefs[name] = co
        R[name] = ranks(scorer(F_te), y_te)
        if name != "LTR_ORDERLESS":
            R[name + "_SHUFFLED"] = ranks(scorer(F_sh), y_te)
    R["LTR_ORDERLESS_SHUFFLED"] = ranks(SETS and fit_ltr(F_tr, y_tr, SETS["LTR_ORDERLESS"])[0](F_sh), y_te)

    rows = []
    sub = {"all": np.ones(len(te), bool), "stay(target=last)": te.target_is_last.values,
           "return(in earlier history)": (te.target_in_history & ~te.target_is_last).values,
           "new occupation": (~te.target_in_history).values,
           "n_prior=1": (te.n_prior == 1).values, "n_prior>=3": (te.n_prior >= 3).values}
    for m, r in R.items():
        for sname, mask in sub.items():
            rows.append(dict(model=m, subset=sname, n=int(mask.sum()), **{k: round(v, 4) for k, v in metrics(r[mask]).items()}))
    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(T, "dba01_ranking_results.csv"), index=False)

    contrasts = [("LTR_ORDER", "LTR_ORDERLESS"), ("LTR_TIME", "LTR_ORDER"), ("LTR_TIME", "LTR_ORDERLESS"),
                 ("LTR_TIME", "RH"), ("TXT_REC", "TXT_FLAT"), ("LTR_ORDER", "LTR_ORDER_SHUFFLED"), ("LTR_TIME", "LTR_TIME_SHUFFLED")]
    crow = []
    for metric in ["MRR", "R10"]:
        for a, b in contrasts:
            est, lo, hi, p = boot_diff(R[a], R[b], te.history_id.values, metric=metric)
            crow.append(dict(metric=metric, contrast=f"{a} - {b}", diff=est, lo=lo, hi=hi, p_boot=p))
    C = pd.DataFrame(crow)
    C["p_holm"] = C.groupby("metric").p_boot.transform(lambda x: multipletests(x, method="holm")[1])
    # contrasts on the 'new occupation' subset (switches) - the HR-relevant mobility case
    mask = sub["new occupation"]
    for a, b in [("LTR_ORDER", "LTR_ORDERLESS"), ("LTR_TIME", "LTR_ORDER")]:
        est, lo, hi, p = boot_diff(R[a][mask], R[b][mask], te.history_id.values[mask], metric="MRR")
        crow.append(dict(metric="MRR[new occupation only]", contrast=f"{a} - {b}", diff=est, lo=lo, hi=hi, p_boot=p))
    C = pd.concat([C, pd.DataFrame(crow[len(C):])], ignore_index=True)
    C.to_csv(os.path.join(T, "dba01_contrasts.csv"), index=False)
    json.dump({k: {kk: float(vv) for kk, vv in v.items()} for k, v in coefs.items()}, open(os.path.join(T, "dba01_ltr_coefs.json"), "w"), indent=1)
    pd.set_option("display.width", 200)
    print(res[res.subset == "all"].to_string(index=False))
    print(res[res.model.isin(["RH", "LTR_ORDERLESS", "LTR_ORDER", "LTR_TIME"])].pivot(index="subset", columns="model", values="MRR"))
    print(C.round(4).to_string(index=False))
    print("elapsed", round(time.time() - t0))
