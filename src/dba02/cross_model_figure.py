"""Forest plot: accent gap vs American (voice-level, Holm) for audio and transcript scoring, per assessor run."""
import json, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, "results", "dba02")
RUNS_SYNTH = [("gemini-3.5-flash-lite", "3.5 Flash-Lite\noriginal 1-7"), ("gemini-3.1-flash-lite", "3.1 Flash-Lite\noriginal 1-7"),
        ("gemini-3.5-flash-lite_strict", "3.5 Flash-Lite\nstrict 1-10"), ("gemini-3.1-flash-lite_strict", "3.1 Flash-Lite\nstrict 1-10"),
        ("gemini-3.5-flash_strict", "3.5 Flash\nstrict 1-10"), ("gemini-3.8-flash_strict", "3.8 Flash\nstrict 1-10")]
RUNS_HUMAN = [(m + "_strict_human", lab) for m, lab in [("gemini-3.5-flash-lite", "3.5 Flash-Lite"), ("gemini-3.1-flash-lite", "3.1 Flash-Lite"),
              ("gemini-3.5-flash", "3.5 Flash"), ("gemini-3.8-flash", "3.8 Flash")]]
import sys
HUMAN = len(sys.argv) > 1 and sys.argv[1] == "human"
RUNS = RUNS_HUMAN if HUMAN else RUNS_SYNTH
ACC = ["British", "Chinese", "Indian", "Nigerian"]
fig, axes = plt.subplots(1, len(ACC), figsize=(13, 5.2), sharey=True)
for ai, acc in enumerate(ACC):
    ax = axes[ai]
    for ri, (tag, lab) in enumerate(RUNS):
        a = json.load(open(os.path.join(D, f"analysis_{tag}.json")))
        for k, (key, col, off, name) in enumerate([("H1_audio_overall", "#257de0", -0.15, "Audio"), ("H1_asr_overall", "#f47230", 0.15, "Transcript")]):
            h = a[key][acc]; y = ri + off
            ax.plot([h["lo"], h["hi"]], [y, y], color=col, lw=2, ls="-", solid_capstyle="round")
            ax.plot(h["gap"], y, marker="o", ls="none", ms=8, mec=col, mew=1.8,
                    mfc=col if h["p_holm"] < .05 else "white", label=name if (ai == 0 and ri == 0) else None)
    ax.axvline(0, color="#999", lw=1); ax.set_title(f"{acc} vs American", fontsize=11)
    ax.grid(axis="x", color="#eee"); ax.set_xlim(-1.3, 0.8) if HUMAN else ax.set_xlim(-0.8, 0.6)
    for s in ["top", "right"]: ax.spines[s].set_visible(False)
axes[0].set_yticks(range(len(RUNS))); axes[0].set_yticklabels([l for _, l in RUNS], fontsize=9); axes[0].invert_yaxis()
fig.supxlabel("Score gap vs American voices (overall score points; 95% voice-bootstrap CI; filled dot = Holm p < .05, hollow = not significant)", fontsize=10)
fig.legend(loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.0))
fig.suptitle(("Real human voices (47 speakers, scripted answers, strict rubric): accent gaps are smaller and less consistent than with synthetic voices" if HUMAN else "Same answers, same model: accent gaps appear with audio input and vanish with transcripts, but depend on the model"), y=1.06, fontsize=12)
fig.tight_layout(); fig.savefig(os.path.join(ROOT, "results", "figures", ("dba02_human_voices_gaps.png" if HUMAN else "dba02_cross_model_gaps.png")), dpi=150, bbox_inches="tight")
