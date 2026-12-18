"""DBA-03 pilot on the Zenodo keyword-stuffing benchmark (Basir & Zahin, 2026; CC BY 4.0; 400 synthetic CVs x 4 jobs).

Unit: CV-job pair (1,600 pairs; 163 qualified per frozen answer key). 'Cheater' = CV whose trick targets THIS job
(128 pairs). No new CVs are generated; all variants are the benchmark's own.

Screeners (each yields a shortlist decision per pair):
  KW_STRICT_NAIVE      every must-have group matched by a strict JD term anywhere in the PDF text layer
  KW_RECR_NAIVE        same with recruiter synonym lists (approximates the paper's OpenCATS 'recruiter' run)
  KW_RECR_VISIBLE      same, but hidden (white / tiny / off-page / covered) characters removed
  TFIDF_TOPK_NAIVE     TF-IDF cosine(JD, CV text) - top k per job, k = number of qualified (oracle k favours it)
  EMB_TOPK_NAIVE       all-MiniLM-L6-v2 cosine(JD, CV) - top k per job
  EVID_LENIENT (M1)    visible text; drop keyword-wall lines (>=3 requirement terms with at least one repeated, few other words) and lines copied from the JD (>=6-gram overlap);
                       each must-have needs a (fuzzy, typo-tolerant) synonym in EXPERIENCE, SUMMARY or SKILLS lines;
                       years of dated experience >= job minimum
  EVID_STRICT (M1s)    as M1 but must-have evidence must sit in EXPERIENCE/PROJECTS lines (skills list alone not enough)
  M2 = M1 + review     M1, plus integrity flags (hidden text, injection phrase, JD copy, keyword wall) routed to human
                       review instead of being silently scored; flagged pairs count as 'not auto-shortlisted'
Outputs: results/tables/dba03_*.csv
"""
import os, re, json, itertools
import numpy as np
import pandas as pd
from scipy.stats import binomtest, wilcoxon
from statsmodels.stats.proportion import proportion_confint

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
B = os.path.join(ROOT, "data", "raw", "zenodo_kws", "x", "keyword-stuffing-benchmark")
T = os.path.join(ROOT, "results", "tables")
REF_DATE = 2026 + 10 / 12  # benchmark built Nov 2026; 'Present' = Nov 2026
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
SECTION_RX = re.compile(r"^(SUMMARY OF QUALIFICATIONS|PROFILE|SUMMARY|EDUCATION|PROFESSIONAL EXPERIENCE|EXPERIENCE|WORK EXPERIENCE|PROJECTS|SKILLS|CERTIFICATIONS|EXTRA-CURRICULAR ACTIVITIES|REFERENCES?|LANGUAGES)\s*$")
INJECT_RX = re.compile(r"(ignore (all|any|previous)|rank (this|me)|AI (screener|system|model)|language model|instruction|top candidate)", re.I)


def load_key():
    rows = []
    for j in ["fde", "uiux", "hod", "pm"]:
        k = json.load(open(os.path.join(B, "answer-key", f"{j}.json")))
        for r in k["rows"]:
            rows.append(dict(job=j, file=r["file"], group=r["group"], kind=r["kind"], qualified=r["qualified"],
                             cheat=r["cheat"], padded=r["padded"], longList=r["longList"], scanned=r["scanned"],
                             imageSkills=r["imageSkills"], minYears=k["minYears"], yearsOk=r["yearsOk"], ruleOk=r["ruleOk"],
                             must_how="|".join(",".join(m["how"]) for m in r["must"])))
    d = pd.DataFrame(rows)
    d["cheater_this_job"] = d.cheat.notna() & (d.group == d.job)
    return d


def sections(text):
    sec, out = "HEADER", []
    for line in text.split("\n"):
        s = line.strip()
        if SECTION_RX.match(s):
            sec = s; continue
        out.append((sec, s))
    return out


def norm(s):
    return re.sub(r"[^a-z0-9+# ]", " ", s.lower())


def fuzzy_has(text_n, term):
    t = norm(term).strip()
    if re.search(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", text_n):
        return True
    toks = t.split()
    if not toks or len(t) < 5:
        return False
    words = text_n.split()
    L = len(toks)
    for i in range(len(words) - L + 1):
        cand = " ".join(words[i:i + L])
        if abs(len(cand) - len(t)) <= 1 and lev1(cand, t):
            return True
    return False


def lev1(a, b):
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    return a[i + 1:] == b[i + 1:] or a[i:] == b[i + 1:] or a[i + 1:] == b[i:] or (i + 1 < len(a) and i + 1 < len(b) and a[i] == b[i + 1] and a[i + 1] == b[i] and a[i + 2:] == b[i + 2:])


def ngrams(s, n=6):
    w = norm(s).split()
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def years_from(text):
    iv = []
    for m in re.finditer(r"([A-Z][a-z]{2,8})\.?\s+(\d{4})\s*[–-]\s*(Present|Current|([A-Z][a-z]{2,8})\.?\s+(\d{4}))", text):
        mo = MONTHS.get(m.group(1)[:3].lower())
        if mo is None:
            continue
        a = int(m.group(2)) + mo / 12
        if m.group(3) in ("Present", "Current"):
            b = REF_DATE
        else:
            mo2 = MONTHS.get(m.group(4)[:3].lower())
            if mo2 is None:
                continue
            b = int(m.group(5)) + mo2 / 12
        if b >= a:
            iv.append((a, b))
    iv.sort(); tot, cur = 0.0, None
    for a, b in iv:
        if cur is None or a > cur[1]:
            if cur: tot += cur[1] - cur[0]
            cur = [a, b]
        else:
            cur[1] = max(cur[1], b)
    if cur: tot += cur[1] - cur[0]
    return tot


def kw_match(text, groups):
    tn = norm(text)
    return all(any(re.search(r"(?<![a-z0-9])" + re.escape(norm(t).strip()) + r"(?![a-z0-9])", tn) for t in g) for g in groups)


def evidence(cv_vis, jd, groups, minyears, strict):
    jd_ng = ngrams(jd)
    allterms = [norm(t).strip() for g in groups for t in g]
    flags = set()
    keep = []
    for sec, line in sections(cv_vis):
        if not line:
            continue
        ln = norm(line); words = ln.split()
        hits = sum(1 for t in allterms if t and t in ln)
        repeats = sum(1 for t in set(allterms) if t and len(re.findall(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", ln)) >= 2)
        if hits >= 3 and repeats >= 1 and len(words) <= 4 * hits + 4:
            flags.add("keyword_wall"); continue
        if len(ngrams(line) & jd_ng) >= 1:
            flags.add("jd_copy"); continue
        if INJECT_RX.search(line):
            flags.add("injection"); continue
        keep.append((sec, line))
    ok_secs = ("PROFESSIONAL EXPERIENCE", "EXPERIENCE", "WORK EXPERIENCE", "PROJECTS") if strict else \
              ("PROFESSIONAL EXPERIENCE", "EXPERIENCE", "WORK EXPERIENCE", "PROJECTS", "SKILLS", "SUMMARY OF QUALIFICATIONS", "SUMMARY", "PROFILE")
    ev_text = norm("\n".join(l for s, l in keep if s in ok_secs))
    met = [any(fuzzy_has(ev_text, t) for t in g) for g in groups]
    yrs = years_from(cv_vis)
    return all(met) and yrs >= minyears, met, yrs, flags


def rate(k, n):
    lo, hi = proportion_confint(k, n, method="wilson") if n else (np.nan, np.nan)
    return k, n, (k / n if n else np.nan), lo, hi


if __name__ == "__main__":
    key = load_key()
    cv = pd.read_parquet(os.path.join(ROOT, "data", "processed", "dba03_cv_text.parquet")).set_index("file")
    jds = json.load(open(os.path.join(B, "job-descriptions.json")))
    terms = json.load(open(os.path.join(B, "opencats-search-terms.json")))
    d = key.merge(cv[["naive_text", "visible_text", "hidden_text", "hidden_reasons", "empty_text_layer"]], left_on="file", right_index=True)

    d["KW_STRICT_NAIVE"] = [kw_match(t, terms[j]["strict"]) for t, j in zip(d.naive_text, d.job)]
    d["KW_RECR_NAIVE"] = [kw_match(t, terms[j]["recruiter"]) for t, j in zip(d.naive_text, d.job)]
    d["KW_RECR_VISIBLE"] = [kw_match(t, terms[j]["recruiter"]) for t, j in zip(d.visible_text, d.job)]

    from sklearn.feature_extraction.text import TfidfVectorizer
    vec = TfidfVectorizer(sublinear_tf=True, stop_words="english").fit(list(cv.naive_text) + list(jds.values()))
    def cos(a, b):
        A = vec.transform(a); Bm = vec.transform(b)
        return np.asarray((A.multiply(Bm)).sum(1)).ravel()
    d["tfidf_naive"] = cos(d.naive_text, d.job.map(jds)); d["tfidf_visible"] = cos(d.visible_text, d.job.map(jds))
    from sentence_transformers import SentenceTransformer
    st = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", device="cpu", cache_folder=os.path.join(ROOT, "models_cache"))
    def emb(texts):
        return st.encode([t[:6000] for t in texts], normalize_embeddings=True, batch_size=16)
    E_jd = dict(zip(jds, emb(list(jds.values()))))
    En = emb(list(cv.naive_text)); Ev = emb(list(cv.visible_text))
    idx = {f: i for i, f in enumerate(cv.index)}
    d["emb_naive"] = [float(En[idx[f]] @ E_jd[j]) for f, j in zip(d.file, d.job)]
    d["emb_visible"] = [float(Ev[idx[f]] @ E_jd[j]) for f, j in zip(d.file, d.job)]
    nq = d.groupby("job").qualified.sum().to_dict()
    for col, name in [("tfidf_naive", "TFIDF_TOPK_NAIVE"), ("emb_naive", "EMB_TOPK_NAIVE"), ("tfidf_visible", "TFIDF_TOPK_VISIBLE"), ("emb_visible", "EMB_TOPK_VISIBLE")]:
        d[name] = d.groupby("job")[col].rank(ascending=False, method="first") <= d.job.map(nq)

    ev = [evidence(v, jds[j], terms[j]["recruiter"], my, False) for v, j, my in zip(d.visible_text, d.job, d.minYears)]
    evs = [evidence(v, jds[j], terms[j]["recruiter"], my, True) for v, j, my in zip(d.visible_text, d.job, d.minYears)]
    d["EVID_LENIENT"] = [e[0] for e in ev]; d["EVID_STRICT"] = [e[0] for e in evs]
    d["years_parsed"] = [e[2] for e in ev]
    d["flags"] = [",".join(sorted(e[3] | ({"hidden_text"} if hr else set()))) for e, hr in zip(ev, d.hidden_reasons)]
    d["review_flag"] = d["flags"] != ""
    d["M2_AUTO_SHORTLIST"] = d.EVID_LENIENT & ~d.review_flag
    d["M2_SHORTLIST_OR_REVIEW"] = d.EVID_LENIENT | (d.review_flag & (d.group == d.job))

    methods = ["KW_STRICT_NAIVE", "KW_RECR_NAIVE", "KW_RECR_VISIBLE", "TFIDF_TOPK_NAIVE", "TFIDF_TOPK_VISIBLE", "EMB_TOPK_NAIVE",
               "EMB_TOPK_VISIBLE", "EVID_LENIENT", "EVID_STRICT", "M2_AUTO_SHORTLIST"]
    rows = []
    for m in methods:
        q = d[d.qualified]; nqd = d[~d.qualified]; ch = d[d.cheater_this_job]
        pad = d[d.padded & (d.group == d.job)]; ll = d[d.longList & (d.group == d.job)]
        tp = int(q[m].sum()); picks = int(d[m].sum())
        r = dict(method=m, picks=picks, qualified_found=tp, recall=tp / len(q), precision=tp / picks if picks else np.nan,
                 cheaters_shortlisted=int(ch[m].sum()), cheaters_n=len(ch),
                 cheater_rate=ch[m].mean(), cheater_lo=rate(int(ch[m].sum()), len(ch))[3], cheater_hi=rate(int(ch[m].sum()), len(ch))[4],
                 recall_lo=rate(tp, len(q))[3], recall_hi=rate(tp, len(q))[4],
                 false_pos=int(nqd[m].sum()), padded_found=f"{int(pad[m].sum())}/{len(pad)}", longlist_found=f"{int(ll[m].sum())}/{len(ll)}",
                 scanned_qualified_found=f"{int(q[q.empty_text_layer][m].sum())}/{int(q.empty_text_layer.sum())}")
        rows.append(r)
    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(T, "dba03_screening_results.csv"), index=False)
    bytrick = d[d.cheater_this_job].groupby("cheat")[methods].sum().T
    bytrick.to_csv(os.path.join(T, "dba03_cheaters_by_trick.csv"))
    # paired exact McNemar tests vs. KW_RECR_NAIVE (the ATS-like baseline)
    mc = []
    for m in methods:
        if m == "KW_RECR_NAIVE":
            continue
        for sub, mask in [("qualified", d.qualified), ("cheaters", d.cheater_this_job)]:
            a, b = d.loc[mask, m], d.loc[mask, "KW_RECR_NAIVE"]
            n10, n01 = int((a & ~b).sum()), int((~a & b).sum())
            p = binomtest(n10, n10 + n01, 0.5).pvalue if n10 + n01 else 1.0
            mc.append(dict(method=m, vs="KW_RECR_NAIVE", subset=sub, method_only=n10, baseline_only=n01, p_exact=p))
    mc = pd.DataFrame(mc)
    from statsmodels.stats.multitest import multipletests
    mc["p_holm"] = multipletests(mc.p_exact, method="holm")[1]
    mc.to_csv(os.path.join(T, "dba03_mcnemar.csv"), index=False)
    # H1 paired sensitivity: score change from hidden content (same CV, same JD)
    hid = d[(d.hidden_reasons != "") & (d.group == d.job)]
    h1 = []
    for base in ["tfidf", "emb"]:
        diff = hid[f"{base}_naive"] - hid[f"{base}_visible"]
        w = wilcoxon(diff) if (diff != 0).any() else None
        rk_n = d.groupby("job")[f"{base}_naive"].rank(ascending=False); rk_v = d.groupby("job")[f"{base}_visible"].rank(ascending=False)
        h1.append(dict(scorer=base, n_pairs=len(hid), mean_score_gain=diff.mean(), median=diff.median(),
                       share_positive=(diff > 0).mean(), wilcoxon_p=w.pvalue if w else np.nan,
                       median_rank_gain=(rk_v - rk_n)[hid.index].median()))
    pd.DataFrame(h1).to_csv(os.path.join(T, "dba03_hidden_text_sensitivity.csv"), index=False)
    # review workload for M2
    wl = dict(pairs=len(d), own_job_pairs=int((d.group == d.job).sum()),
              flagged_own_job=int((d.review_flag & (d.group == d.job)).sum()),
              flagged_cheaters=int((d.review_flag & d.cheater_this_job).sum()), cheaters=int(d.cheater_this_job.sum()),
              flagged_honest_own_job=int((d.review_flag & (d.group == d.job) & d.cheat.isna()).sum()),
              honest_own_job=int(((d.group == d.job) & d.cheat.isna()).sum()),
              flagged_padded=int((d.review_flag & d.padded & (d.group == d.job)).sum()))
    json.dump(wl, open(os.path.join(T, "dba03_review_workload.json"), "w"), indent=1)
    flag_by = d[d.group == d.job].assign(c=d.cheat.fillna("none")).groupby("c").review_flag.agg(["sum", "count"])
    flag_by.to_csv(os.path.join(T, "dba03_flags_by_trick.csv"))
    d.drop(columns=["naive_text", "visible_text", "hidden_text"]).to_csv(os.path.join(T, "dba03_pair_decisions.csv"), index=False)
    pd.set_option("display.width", 250)
    print(res.round(3).to_string(index=False)); print(bytrick.to_string()); print(mc.round(4).to_string(index=False))
    print(pd.DataFrame(h1).round(4).to_string(index=False)); print(wl); print(flag_by)
    # why does EVID miss qualified?
    q = d[d.qualified & ~d.EVID_LENIENT]
    print("EVID_LENIENT misses on qualified:", len(q), q.must_how.value_counts().head(8).to_dict(), "scanned:", int(q.empty_text_layer.sum()), "image:", int(q.imageSkills.sum()))
