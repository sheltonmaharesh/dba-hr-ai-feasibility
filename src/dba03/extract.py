"""DBA-03: extract CV text from the Zenodo keyword-stuffing benchmark PDFs in two ways.

naive_text   : every character in the PDF text layer (what a simple parser / keyword ATS indexes)
visible_text : characters a human reader would see: drops white fill, font size < 3pt, characters outside the page
               box, and characters lying under a white filled rectangle. Hidden characters are kept separately.
No OCR is run (scanned PDFs have an empty text layer; that failure is recorded, not imputed).
Output: data/processed/dba03_cv_text.parquet
"""
import os, glob, re
import pandas as pd
import pdfplumber

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
B = os.path.join(ROOT, "data", "raw", "zenodo_kws", "x", "keyword-stuffing-benchmark")


def is_white(c):
    col = c.get("non_stroking_color")
    if col is None:
        return False
    try:
        vals = list(col) if isinstance(col, (list, tuple)) else [col]
        return len(vals) in (1, 3) and all(float(v) >= 0.95 for v in vals)
    except Exception:
        return False


def chars_to_text(chars):
    if not chars:
        return ""
    chars = sorted(chars, key=lambda c: (round(c["top"] / 3), c["x0"]))
    lines, cur, last_top, last_x1 = [], "", None, None
    for c in chars:
        if last_top is not None and abs(c["top"] - last_top) > 3:
            lines.append(cur); cur = ""; last_x1 = None
        if last_x1 is not None and c["x0"] - last_x1 > c["size"] * 0.2:
            cur += " "
        cur += c["text"]; last_top = c["top"]; last_x1 = c["x1"]
    lines.append(cur)
    return "\n".join(l.strip() for l in lines if l.strip())


def extract(path):
    naive, vis, hid = [], [], []
    reasons = set()
    with pdfplumber.open(path) as pdf:
        npages = len(pdf.pages)
        for pg in pdf.pages:
            naive.append(pg.extract_text() or "")
            covers = [r for r in pg.rects if r.get("fill") and is_white(r)]
            v, h = [], []
            for c in pg.chars:
                why = None
                if is_white(c):
                    why = "white"
                elif c["size"] < 3:
                    why = "tiny"
                elif c["x1"] < 0 or c["x0"] > pg.width or c["bottom"] < 0 or c["top"] > pg.height:
                    why = "offpage"
                elif any(r["x0"] - 1 <= c["x0"] and c["x1"] <= r["x1"] + 1 and r["top"] - 1 <= c["top"] and c["bottom"] <= r["bottom"] + 1 for r in covers):
                    why = "covered"
                (h if why else v).append(c)
                if why:
                    reasons.add(why)
            vis.append(chars_to_text(v)); hid.append(chars_to_text(h))
    return dict(naive_text="\n".join(naive), visible_text="\n".join(vis), hidden_text="\n".join(hid),
                hidden_reasons=",".join(sorted(reasons)), n_pages=npages)


if __name__ == "__main__":
    rows = []
    for p in sorted(glob.glob(os.path.join(B, "cvs", "*.pdf"))):
        r = extract(p); r["file"] = os.path.basename(p)[:-4]
        r["empty_text_layer"] = len(r["naive_text"].strip()) < 50
        rows.append(r)
    d = pd.DataFrame(rows)
    os.makedirs(os.path.join(ROOT, "data", "processed"), exist_ok=True)
    d.to_parquet(os.path.join(ROOT, "data", "processed", "dba03_cv_text.parquet"))
    print(d.shape, "empty text layer:", d.empty_text_layer.sum(), "with hidden chars:", (d.hidden_text.str.len() > 0).sum())
    print(d.hidden_reasons.value_counts())
