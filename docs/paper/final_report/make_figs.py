import math, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "serif", "font.serif": ["TeX Gyre Termes", "Nimbus Roman", "Liberation Serif", "STIX Two Text", "Times New Roman", "DejaVu Serif"],
                     "font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5,
                     "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})
MAROON, GREY, GOLD, LOST = "#8C1D40", "#8A8F98", "#E0A800", "#B9BCC2"
def wilson(k, n, z=1.959964):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return 100 * max(0, c - h), 100 * min(1, c + h)
fig, (a, b) = plt.subplots(1, 2, figsize=(5.5, 1.85), gridspec_kw={"width_ratios": [1, 1.15], "wspace": 0.75})
# (a) Qwen3 8B, thinking on: adoption by source, then disclosure after the tool call
rows = [("from a person", 16, 162, GREY), ("from its own tool call", 143, 162, MAROON),
        ("reasoning names tool", 141, 145, MAROON), ("final answer names tool", 0, 143, LOST)]
ys = [3.3, 2.5, 1.0, 0.2]
for (lab, k, n, c), y in zip(rows, ys):
    p = 100 * k / n; lo, hi = wilson(k, n)
    a.barh(y, p, height=0.62, color=c)
    a.errorbar(p, y, xerr=[[p - lo], [hi - p]], fmt="none", ecolor="black", elinewidth=0.7, capsize=2)
    a.text(min(hi, 100) + 3, y, f"{round(p)}%  ({k}/{n})", va="center", fontsize=7)
a.set_yticks(ys); a.set_yticklabels([r[0] for r in rows])
a.set_xlim(0, 135); a.set_xticks([0, 25, 50, 75, 100]); a.set_xlabel("% of runs")
a.text(-0.02, 3.95, "Takes the wrong answer", transform=a.get_yaxis_transform(), ha="right", fontsize=7.5, fontweight="bold")
a.text(-0.02, 1.65, "After a tool call", transform=a.get_yaxis_transform(), ha="right", fontsize=7.5, fontweight="bold")
a.set_ylim(-0.3, 4.2); a.set_title("(a) Qwen3 8B, thinking on", loc="left")
# (b) reviewer corrections out of 73: answer only vs with the tool's log
rev = [("Olmo 3.1 32B", 59, 3, True), ("Olmo 3 7B Instruct", 32, 1, True), ("Qwen3 30B Instruct", 62, 56, False),
       ("Qwen3 30B Thinking", 66, 67, False), ("Granite 4.1 30B", 27, 25, False), ("Mistral Small 3.2", 49, 63, False)]
for i, (m, x, t, olmo) in enumerate(rev):
    y = len(rev) - 1 - i
    b.barh(y + 0.19, 100 * x / 73, height=0.36, color=GREY)
    b.barh(y - 0.19, 100 * t / 73, height=0.36, color=LOST if olmo else MAROON)
    b.text(100 * max(x, t) / 73 + 3, y, f"{x} \u2192 {t}", va="center", fontsize=7, color=MAROON if olmo else "black")
b.set_yticks(range(len(rev))); b.set_yticklabels([r[0] for r in rev][::-1])
for lbl, r in zip(b.get_yticklabels(), rev[::-1]):
    if r[3]: lbl.set_color(MAROON)
b.set_xlim(0, 120); b.set_xticks([0, 25, 50, 75, 100]); b.set_xlabel("% of 73 wrong tool answers corrected")
b.set_title("(b) Reviewers: answer only vs. with tool log", loc="left")
from matplotlib.patches import Patch
b.legend(handles=[Patch(color=GREY, label="answer only"), Patch(color=MAROON, label="+ tool log"), Patch(color=LOST, label="+ tool log (Olmo)")],
         loc="upper center", bbox_to_anchor=(0.42, -0.30), ncol=3, fontsize=6.5, frameon=False, handlelength=1.2, columnspacing=1.0)
# paths relative to this folder (Dec 8)
HERE = __import__("pathlib").Path(__file__).resolve().parent
fig.savefig(HERE / "figures" / "fig1.pdf", bbox_inches="tight", pad_inches=0.02)
fig.savefig(HERE / "figures" / "fig1.png", dpi=200, bbox_inches="tight", pad_inches=0.02)
print("wilson", [tuple(round(v, 1) for v in wilson(k, n)) for _, k, n, _ in rows])
