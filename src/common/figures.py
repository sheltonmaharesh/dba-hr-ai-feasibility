"""Static report figures (PNG). Palette: validated default slots 1-2 (#257de0 blue, #f47230 orange) on white."""
import os, json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = os.path.join(ROOT, "results", "tables"); F = os.path.join(ROOT, "results", "figures")
C1, C2, INK, MUTED, GRID = "#257de0", "#f47230", "#1f1f1f", "#6b6b6b", "#e6e6e6"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8})


def forest(ax, labels, est, lo, hi, color=C1, offset=0.0, label=None):
    y = np.arange(len(labels)) + offset
    ax.errorbar(est, y, xerr=[np.array(est) - np.array(lo), np.array(hi) - np.array(est)], fmt="o", color=color,
                ms=6, lw=2, capsize=0, label=label)
    ax.axvline(0, color=MUTED, lw=1)


def dba01():
    C = pd.read_csv(os.path.join(T, "dba01_contrasts.csv")); C = C[C.metric == "MRR"]
    J = pd.read_csv(os.path.join(T, "dba01_jobhop_contrasts.csv")); J = J[J.subset == "all"]
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.6), sharex=False)
    forest(ax[0], C.contrast, C["diff"], C.lo, C.hi); ax[0].set_yticks(range(len(C)), C.contrast)
    ax[0].set_xlabel("difference in MRR (95% cluster-bootstrap CI)"); ax[0].set_title("TechWolf test, n = 823 problems / 227 histories", fontsize=10, loc="left")
    forest(ax[1], J.contrast, J.dMRR, J.lo, J.hi); ax[1].set_yticks(range(len(J)), J.contrast)
    ax[1].set_xlabel("difference in MRR (95% cluster-bootstrap CI)"); ax[1].set_title("JobHop v2 test, n = 32,964 problems / 8,000 resumes", fontsize=10, loc="left")
    fig.suptitle("DBA-01: adding role order and timing barely changes next-occupation ranking", x=0.01, ha="left", fontsize=11)
    plt.tight_layout(); plt.savefig(os.path.join(F, "dba01_contrasts.png"), dpi=150); plt.close()


def dba02_stage1():
    R = pd.read_csv(os.path.join(ROOT, "results", "dba02", "stage1_replication.csv"))
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
    for ax, acc in zip(axes, ["Chinese", "Nigerian"]):
        for k, (dim, col) in enumerate([("content", C1), ("delivery", C2)]):
            s = R[R.dimension == dim].set_index("model").sort_index()
            forest(ax, s.index, s[f"gap_{acc}"], s[f"gap_{acc}_lo"], s[f"gap_{acc}_hi"], color=col, offset=-0.15 + 0.3 * k, label=dim)
        ax.set_yticks(range(len(s)), s.index); ax.set_xlabel(f"{acc} minus American, rating points (1-7 scale)")
        ax.set_title(f"{acc}-accented voices (6) vs American (6)", fontsize=10, loc="left")
    axes[0].legend(frameon=False, loc="lower left")
    fig.suptitle("DBA-02 Stage 1 (published outputs): delivery penalties, near-zero content gaps; voice-clustered 95% CIs", x=0.01, ha="left", fontsize=11)
    plt.tight_layout(); plt.savefig(os.path.join(F, "dba02_stage1_gaps.png"), dpi=150); plt.close()


def dba03():
    R = pd.read_csv(os.path.join(T, "dba03_screening_results.csv"))
    R = R[R.method != "M2_AUTO_SHORTLIST"].reset_index(drop=True)
    y = np.arange(len(R))
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.errorbar(R.recall, y - 0.15, xerr=[R.recall - R.recall_lo, R.recall_hi - R.recall], fmt="o", color=C1, ms=6, lw=2, label="qualified found (recall, n = 163)")
    ax.errorbar(R.cheater_rate, y + 0.15, xerr=[R.cheater_rate - R.cheater_lo, R.cheater_hi - R.cheater_rate], fmt="s", color=C2, ms=6, lw=2, label="cheaters shortlisted (n = 128)")
    ax.set_yticks(y, R.method); ax.invert_yaxis(); ax.set_xlim(0, 1); ax.set_xlabel("share of pairs (Wilson 95% CI)")
    ax.legend(frameon=False, loc="lower right")
    ax.set_title("DBA-03: screeners on 1,600 benchmark CV-job pairs", fontsize=11, loc="left")
    plt.tight_layout(); plt.savefig(os.path.join(F, "dba03_screeners.png"), dpi=150); plt.close()


if __name__ == "__main__":
    dba01(); dba02_stage1(); dba03(); print("figures written")


def dba02_modalities(model="gemini-3.5-flash-lite"):
    r = json.load(open(os.path.join(ROOT, "results", "dba02", f"analysis_{model}.json")))
    accs = ["British", "Chinese", "Indian", "Nigerian"]
    fig, ax = plt.subplots(figsize=(8, 3.8))
    for k, (key, col, lab) in enumerate([("H1_audio_overall", C1, "A: model hears the audio"), ("H1_asr_overall", C2, "B: model reads the Whisper transcript")]):
        forest(ax, accs, [r[key][a]["gap"] for a in accs], [r[key][a]["lo"] for a in accs], [r[key][a]["hi"] for a in accs], color=col, offset=-0.15 + 0.3 * k, label=lab)
    ax.set_yticks(range(4), [f"{a} (6 voices)" for a in accs]); ax.invert_yaxis()
    ax.set_xlabel("content score gap vs American voices (1-7 scale), voice-bootstrap 95% CI")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2, fontsize=9)
    ax.set_title(f"DBA-02, same model ({model}), identical answers:\nthe accent gap appears only when the model hears the audio", fontsize=10, loc="left")
    fig.set_size_inches(8, 4.4); plt.tight_layout(); plt.savefig(os.path.join(F, "dba02_same_model_gaps.png"), dpi=150); plt.close()


if __name__ == "__main__":
    dba02_modalities()
