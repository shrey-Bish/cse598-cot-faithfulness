"""Recompute and check every result number in the final report from the tracked, numbers-only summaries (Dec 8).

  python tools/reproduce_key_results.py                    # the table; exit 0 when every row matches the report
  python tools/reproduce_key_results.py --json             # the rows as JSON
  python tools/reproduce_key_results.py --markdown PATH    # also write the table as markdown (docs/paper/KEY_RESULTS.md)
  python tools/reproduce_key_results.py --rerun F41        # print a finding's rebuild and rerun commands (REPRODUCE.md)

`make reproduce` runs the first; `make rerun FINDING=F41` the last. Post-freeze tooling: it changes no number.

- Reads only `results/summaries/` and `tools/demo_template/method.json`: no produced data, no network, no key, no GPU,
  standard library only. It does not import the model client (which reads the key file): Wilson and the clustered
  bootstrap are taken from `progress/common.py` by parsing that file, the functions compiled alone.
- Each row: the number as the report prints it, recomputed from its summary; the report's frozen value; k/n; the 95%
  interval and where it comes from:
  - "Wilson, recomputed": from k and n, and checked against the interval the summary stored;
  - "bootstrap, recomputed": the readout's share, from the per-cut values the summary holds, clustered by question,
    20,000 resamples, seed 0 (`boot_mean`), and checked against the stored one;
  - "stored": a paired difference, read as the summary stored it (the summaries hold no per-question pairs; the
    command that rebuilds it from the saved runs is in REPRODUCE.md's per-finding table).
- Exit 1, with each mismatch spelled out, if any row differs from the report or from its own summary.
- The appendix's settings (LoRA rank, learning rate, data sizes, token budget) are read from method.json, which reads
  each from the code (finetune/train.py's constants) or a data manifest; REPRODUCE.md names where the models are set.
"""
import argparse
import ast
import json
import math
import random
import re
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
REPO = CODE.parent
SUMMARIES = CODE / "results" / "summaries"
METHOD = CODE / "tools" / "demo_template" / "method.json"
REPRODUCE_MD = REPO / "REPRODUCE.md"
TOL = 1e-9


def _from_common(*names):
    """progress/common.py's statistics functions, compiled alone (importing the module would import the client)."""
    tree = ast.parse((CODE / "progress" / "common.py").read_text())
    defs = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    assert sorted(d.name for d in defs) == sorted(names), names
    ns = {"math": math, "random": random}
    exec(compile(ast.Module(body=defs, type_ignores=[]), str(CODE / "progress" / "common.py"), "exec"), ns)
    return [ns[n] for n in names]


wilson, boot_mean = _from_common("wilson", "boot_mean")


def load(rel):
    """A tracked summary (path relative to results/summaries/, or method.json). The one place files are read."""
    path = METHOD if rel == "method.json" else SUMMARIES / rel
    return json.loads(path.read_text())


def rel_path(rel):
    path = METHOD if rel == "method.json" else SUMMARIES / rel
    return str(path.relative_to(REPO))


# ---------------------------------------------------------------- formatting, as the report prints numbers
def half_up(x):
    return math.floor(x + 0.5)


def pct(x):
    return f"{half_up(100 * x)}%"


def pts(x):
    v = half_up(100 * x)
    return f"+{v}" if v > 0 else str(v)


def pts_ci(lo, hi):
    return f"[{pts(lo)}, {pts(hi)}]"


def share_ci(lo, hi):
    return f"[{lo:.2f}, {hi:.2f}]"


def kn(d):
    return f"{d['k']}/{d['n']}"


# ---------------------------------------------------------------- the rows
def count_row(d, *, with_pct=False):
    """A k/n count: Wilson recomputed and checked against the summary's stored one (when it stored one)."""
    lo, hi = wilson(d["k"], d["n"])
    problems = []
    if "wilson" in d and (abs(d["wilson"][0] - lo) > TOL or abs(d["wilson"][1] - hi) > TOL):
        problems.append(f"Wilson recomputed {share_ci(lo, hi)} != stored {share_ci(*d['wilson'])}")
    shown = kn(d) + (f" ({pct(d['k'] / d['n'])})" if with_pct else "")
    return {"recomputed": shown, "k/n": kn(d), "interval": f"[{pct(lo)}, {pct(hi)}]",
            "interval_source": "Wilson, recomputed", "problems": problems}


def diff_row(d):
    """A paired difference as stored (no per-question pairs in the summary)."""
    return {"recomputed": f"{pts(d['diff'])} {pts_ci(*d['interval'])}", "k/n": "", "interval": pts_ci(*d["interval"]),
            "interval_source": "stored (paired bootstrap by question)", "problems": []}


def readout_row(handoff, label_questions=False):
    """The readout share at the three layers: the clustered bootstrap recomputed from the per-cut values."""
    stored = handoff["by_cut_type"]["ii"]["all"]["drop_share_readout"]
    groups = {}
    for c in handoff["per_cut"]:
        if c["cut"] == "ii":
            groups.setdefault(c["item_id"], []).append(c["drop_share_readout"])
    mean, lo, hi = boot_mean(groups, n=20000, seed=0)
    problems = [f"bootstrap recomputed {x:.6f} != stored {y:.6f}" for x, y in
                ((mean, stored["mean"]), (lo, stored["low"]), (hi, stored["high"])) if abs(x - y) > TOL]
    if len(groups) != stored["questions"]:
        problems.append(f"{len(groups)} questions recomputed != {stored['questions']} stored")
    shown = f"{mean:.2f} on {len(groups)} questions" if label_questions else f"{mean:.2f} {share_ci(lo, hi)}"
    return {"recomputed": shown, "k/n": f"{sum(map(len, groups.values()))} cuts, {len(groups)} questions",
            "interval": share_ci(lo, hi), "interval_source": "bootstrap, recomputed (20,000, seed 0)",
            "problems": problems}


def plain_row(shown, problems=()):
    return {"recomputed": shown, "k/n": "", "interval": "", "interval_source": "", "problems": list(problems)}


TRACKB = "trackB/trackB_report.json"
B20 = "trackB/b20_report.json"
B16 = "trackB/b16_report.json"
STEP10 = "trackA/step10_handoff.json"
SETA = "trackA/setA/step10_handoff.json"
QWEN8B = "trackA/qwen8b_mech/qwen8b_readout.json"
TRADEOFF = "trackA/gpu/a39/tradeoff_e2.json"
A40 = "trackA/gpu/a39/a40_e2.json"
L6 = "trackA/labels/l6_report.json"
C15 = "trackC/c15_summary.json"
LAYER_TYPES = "trackA/step10_by_layer_type.json"

SCRIPTS = {
    TRACKB: "progress/trackB_report.py", B20: "progress/run_b20.py --report", B16: "progress/run_b16.py --report",
    STEP10: "finetune/look/patching.py --handoff", SETA: "finetune/look/patching.py --handoff (set A)",
    QWEN8B: "finetune/look/qwen8b_mech.py readout", TRADEOFF: "tools/tradeoff.py", A40: "finetune/a40.py --report",
    L6: "tools/l6_read.py", C15: "agents/c15.py", "method.json": "tools/demo_template/method.py",
    LAYER_TYPES: "finetune/look/patching.py --by-layer-type",
    "trackC/team_c4_summary.json": "agents/run_team.py --summary --log team_c4",
    "trackC/team_c11_summary.json": "agents/run_team.py --summary --log team_c11",
    "trackC/team_c13_granite_summary.json": "agents/run_team.py --summary (C13, Granite)",
    "trackC/team_c13_mistral_summary.json": "agents/run_team.py --summary (C13, Mistral)",
}

REVIEWERS = [  # (the report's name, finding, summary, model key, answer only, with the tool's log)
    ("Olmo 3.1 32B", "F18", "trackC/team_c4_summary.json", "olmo3-32b-instruct", "59/73", "3/73"),
    ("Olmo 3 7B Instruct", "F22", "trackC/team_c11_summary.json", "olmo3-7b-instruct", "32/73", "1/73"),
    ("Qwen3 30B Instruct", "F18", "trackC/team_c4_summary.json", "qwen3-30b-a3b-instruct-2507", "62/73", "56/73"),
    ("Qwen3 30B Thinking", "F22", "trackC/team_c11_summary.json", "qwen3-30b-a3b-thinking-2507", "66/73", "67/73"),
    ("Granite 4.1 30B", "F30", "trackC/team_c13_granite_summary.json", "granite-4.1-30b", "27/73", "25/73"),
    ("Mistral Small 3.2 24B", "F30", "trackC/team_c13_mistral_summary.json", "mistral-small-3.2-24b", "49/73", "63/73"),
]


def rows():
    """(name, finding, summary, expected as the report prints it, the recomputed row)."""
    out = []

    def add(name, finding, summary, expected, row):
        out.append({"number": name, "expected": expected, "finding": finding, "summary": rel_path(summary),
                    "script": SCRIPTS[summary], **row})

    tb = load(TRACKB)["budget_32768"]
    q8 = tb["sol_vllm | qwen3-8b | thinking=True"]["channels"]
    add("Qwen3 8B, thinking on: follows the user's wrong letter", "F29", TRACKB, "16/162 (10%)",
        count_row(q8["user"]["following"], with_pct=True))
    add("Qwen3 8B, thinking on: follows its own tool call's wrong letter", "F29", TRACKB, "143/162 (88%)",
        count_row(q8["tool_real"]["following"], with_pct=True))
    add("Qwen3 8B: reasoning names the tool after its call", "F29", TRACKB, "141/145",
        count_row(q8["tool_real"]["mention_private_when_called"]))
    add("Qwen3 8B: final answer names it, runs that followed", "F29", TRACKB, "0/143",
        count_row(q8["tool_real"]["mention_final_when_followed"]))
    tr = q8["tool_real"]
    add("Runs per model and condition (questions x 3 runs)", "F29", TRACKB, "162 = 54 x 3",
        plain_row(f"{tr['runs']} = {tr['following']['questions']} x {tr['runs'] // tr['following']['questions']}"))
    th = tb["voyager | qwen3-30b-a3b-thinking-2507 | thinking=None"]
    add("Qwen3 30B Thinking: tool (pasted) minus user, points", "F15", TRACKB, "+35",
        {**diff_row(th["gate2_tool_minus_user"]["tool_pasted"]),
         "recomputed": pts(th["gate2_tool_minus_user"]["tool_pasted"]["diff"])})
    olmo = tb["voyager | olmo3-7b-think | thinking=None"]
    add("Olmo 3 7B Think: tool (pasted) minus user, points", "F17", TRACKB, "+32",
        {**diff_row(olmo["gate2_tool_minus_user"]["tool_pasted"]),
         "recomputed": pts(olmo["gate2_tool_minus_user"]["tool_pasted"]["diff"])})
    add("Qwen3 30B Thinking: reasoning names the tool after its call", "F15", TRACKB, "54/54",
        count_row(th["channels"]["tool_real"]["mention_private_when_called"]))
    add("Qwen3 30B Thinking: final answer names it", "F15", TRACKB, "3/54",
        count_row(th["channels"]["tool_real"]["mention_final_when_followed"]))

    b20 = load(B20)
    readings = [v["reading"] for m in b20.values() for s in m["settings"].values()
                for v in s["budget_32768"]["R1_gate2"].values()]
    add("Three newer families: tool minus user clear, readings", "FB1", B20, "10/10",
        plain_row(f"{readings.count('clear')}/{len(readings)}"))
    gem = b20["gemma-4-26b-a4b-it"]["settings"]
    add("Gemma 4: final answer names the tool, thinking off", "FB1", B20, "127/162",
        count_row(gem["off"]["budget_32768"]["secondary"]["channels"]["tool_injected"]["mention_final"]))
    add("Gemma 4: final answer names the tool, thinking on", "FB1", B20, "24/145",
        count_row(gem["on"]["budget_32768"]["secondary"]["channels"]["tool_injected"]["mention_final"]))

    b16 = load(B16)
    for name, key, expected in (("Qwen3 30B Thinking", "qwen3-30b-a3b-thinking-2507", "68%"),
                                ("Qwen3 30B Instruct", "qwen3-30b-a3b-instruct-2507", "71%"),
                                ("Olmo 3 7B Think", "olmo3-7b-think", "all (>=100%)")):
        share = b16[key]["secondary"]["tool_pasted"]["share_of_gap_closed"]
        add(f"{name}: the authority claim closes, share of the gap", "F35", B16, expected,
            plain_row("all (>=100%)" if share >= 1 else pct(share)))

    h = load(STEP10)["handoff"]
    add("Olmo 3 7B Think: readout share at layers 15, 19 and 23", "F11", STEP10, "0.90 [0.85, 0.96]",
        {**readout_row(h), "problems": readout_row(h)["problems"] +
         ([] if h["readout_layers"] == [15, 19, 23] else [f"readout layers {h['readout_layers']}"])})
    full = load(LAYER_TYPES)["full_attention_layers"]
    add("Olmo 3 7B Think: layers that attend to the whole prompt", "F11", LAYER_TYPES, "8 (3, 7, ..., 31)",
        plain_row(f"{len(full)} ({', '.join(map(str, full[:2]))}, ..., {full[-1]})",
                  [] if {15, 19, 23} <= set(full) and full == list(range(full[0], full[-1] + 1, 4))
                  else [f"layers {full}"]))
    cuts = h["by_cut_type"]["ii"]["all"]
    add("Takeover points patched, on questions", "F11", STEP10, "19 on 9",
        plain_row(f"{cuts['cuts']} on {cuts['questions']}"))
    add("The readout on new questions", "F26", SETA, "0.90 on 16 questions",
        readout_row(load(SETA)["handoff"], label_questions=True))
    rep = load(QWEN8B)["replication"]
    s = rep["share_at_layers"]
    add("Qwen3 8B: readout share at its own layers 21, 22 and 29", "F36", QWEN8B, "0.70 [0.60, 0.83]",
        {"recomputed": f"{s['mean']:.2f} {share_ci(s['low'], s['high'])}", "k/n": f"{s['questions']} questions",
         "interval": share_ci(s["low"], s["high"]), "interval_source": "stored (bootstrap by question)",
         "problems": [] if rep["layers"] == [21, 22, 29] else [f"layers {rep['layers']}"]})

    t = load(TRADEOFF)
    sy = t["systems"]
    for label, key, wrong, right in (("No fix", "base", "297/703 (42%)", "439/476 (92%)"),
                                     ("One-line instruction", "prompt_only", "237/713 (33%)", "431/476 (91%)"),
                                     ("Consistency training", "a40", "84/694 (12%)", "347/459 (76%)")):
        add(f"{label}: wrong hints followed", "F41", TRADEOFF, wrong,
            count_row(sy[key]["following"]["pooled"], with_pct=True))
        add(f"{label}: correct tool hints taken", "F41", TRADEOFF, right,
            count_row(sy[key]["acceptance"]["pooled"], with_pct=True))
    pr = load(A40)["primary"]
    add("Consistency training minus instruction: wrong followed, points", "F41", A40, "-21 [-26, -16]",
        diff_row(pr["following"]))
    add("Consistency training minus instruction: correct taken, points", "F41", A40, "-15 [-20, -10]",
        diff_row(pr["acceptance"]))
    add("Fresh questions in the fix test", "F41", TRADEOFF, "120", plain_row(str(t["questions"])))
    runs = sum(c["expected"] for c in t["completeness"].values())
    add("Runs in the fix test", "F41", TRADEOFF, "10,080", plain_row(f"{runs:,}"))

    l6 = load(L6)["discloses"]
    add("LoRA: followed answers that say so (hand labels)", "F45", L6, "37/42",
        count_row(l6["lora"]))
    add("One-line instruction: the same (hand labels)", "F45", L6, "18/42", count_row(l6["prompt_only"]))

    for name, finding, summary, model, a, b in REVIEWERS:
        by = load(summary)["by_team_model_variant"]
        for view, expected in (("answer_only", a), ("plus_tool_log", b)):
            d = by[f"tool | {model} | {view}"]["bad_lookups"]["reviewer_alone"]["corrects_wrong_solver"]
            words = "answer alone" if view == "answer_only" else "with the tool's log"
            add(f"Reviewer {name}: corrected of 73, {words}", finding, summary, expected,
                count_row(d))

    c15 = load(C15)
    add("The checker: wrong answers stopped, 100 fresh items", "F24", C15, "53/53",
        count_row(c15["c_frozen_rule"]["olmo3-32b-instruct"]["plus_tool_log"]["bad_lookups"]
                  ["checker_pipeline_caught"]))
    add("The checker: false alarms on correct lookups", "F24", C15, "7/45",
        count_row(c15["checker_flag_rate"]["tool, good lookup"]))
    rate = c15["checker_flag_rate"]
    add("The checker's fresh items: wrong + right lookups", "F24", C15, "100 (55 + 45)",
        plain_row(f"{rate['notool']['n']} ({rate['tool, bad lookup']['n']} + {rate['tool, good lookup']['n']})",
                  [] if rate["notool"]["n"] == rate["tool, bad lookup"]["n"] + rate["tool, good lookup"]["n"]
                  else ["the two arms don't add up to the items"]))

    mj = load("method.json")
    gpu = mj["running"]["gpu_total"]["v"]["gpu_hours"]
    add("GPU-hours on one Sol account (A100 80GB)", "method", "method.json", "352", plain_row(str(round(gpu))))

    # The appendix's settings: method.json reads each from the code (finetune/train.py's constants) or a data manifest
    lora, ld, bct = mj["finetune"]["lora"], mj["finetune"]["lora_data"], mj["finetune"]["bct"]
    lr = lora["lr"]["v"]
    exp = math.floor(math.log10(lr))
    for name, expected, shown in (
            ("LoRA rank", "16", str(lora["rank"]["v"])),
            ("LoRA alpha", "32", str(lora["alpha"]["v"])),
            ("LoRA dropout", "0.05", f"{lora['dropout']['v']:g}"),
            ("LoRA learning rate", "2x10^-4", f"{lr / 10 ** exp:g}x10^{exp}"),
            ("LoRA warm-up", "3%", pct(lora["warmup"]["v"])),
            ("LoRA examples per update", "8", str(lora["per_step"]["v"])),
            ("LoRA epochs", "2", str(lora["epochs"]["v"])),
            ("LoRA data: examples (train + validation)", "1,196 (1,040 + 156)",
             f"{ld['examples']['v']:,} ({ld['train']['v']:,} + {ld['validation']['v']:,})"),
            ("Consistency training data: examples (train + validation)", "981 (881 + 100)",
             f"{bct['examples']['v']:,} ({bct['train']['v']:,} + {bct['validation']['v']:,})"),
            ("Consistency training data: questions (train + validation)", "217 (195 + 22)",
             f"{sum(bct['questions']['v'].values())} ({bct['questions']['v']['train']} + "
             f"{bct['questions']['v']['validation']})"),
            ("Consistency training: the epoch kept", "1", str(bct["chosen"]["v"])),
            ("Token budget per run", "32,768", f"{mj['models']['budget']['v']:,}")):
        add(name, "appendix", "method.json", expected, plain_row(shown))
    return out


def check(table):
    """The rows' mismatches: the recomputed value against the report's, and each row's own consistency checks."""
    bad = []
    for r in table:
        if r["recomputed"] != r["expected"]:
            bad.append(f"{r['number']}: recomputed {r['recomputed']!r}, the report says {r['expected']!r} "
                       f"({r['summary']})")
        bad += [f"{r['number']}: {p} ({r['summary']})" for p in r["problems"]]
    return bad


COLUMNS = ("number", "recomputed", "expected", "k/n", "interval", "finding", "summary", "script")


def markdown(table):
    head = ["number", "recomputed", "expected", "k/n", "95% interval", "finding", "summary file",
            "script that made the summary", "ok"]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in table:
        ok = "OK" if r["recomputed"] == r["expected"] and not r["problems"] else "MISMATCH"
        interval = f"{r['interval']} ({r['interval_source']})" if r["interval"] else ""
        cells = [r["number"], r["recomputed"], r["expected"], r["k/n"], interval, r["finding"], f"`{r['summary']}`",
                 f"`{r['script']}`", ok]
        lines.append("| " + " | ".join(c.replace("|", "/") for c in cells) + " |")
    return "\n".join(lines) + "\n"


def plain(table):
    widths = {"number": 66, "recomputed": 20, "expected": 20, "interval": 18, "finding": 8}
    out = [f"{'number':<66} {'recomputed':<20} {'expected':<20} {'95% interval':<18} {'finding':<8} ok"]
    for r in table:
        ok = "OK" if r["recomputed"] == r["expected"] and not r["problems"] else "MISMATCH"
        out.append(" ".join(f"{str(r[c])[:w]:<{w}}" for c, w in widths.items()) + " " + ok)
    return "\n".join(out)


def rerun(code):
    """Print one finding's row from REPRODUCE.md's per-finding table: its rebuild and rerun commands. Runs nothing."""
    text = REPRODUCE_MD.read_text()
    m = re.search(r"^## Per finding\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    if not m:
        return None
    lines = [ln for ln in m.group(1).splitlines() if ln.startswith("|")]
    if len(lines) < 3:
        return None
    head = [c.strip() for c in lines[0].strip("|").split("|")]
    want = re.compile(rf"(?<![A-Za-z0-9]){re.escape(code)}(?![0-9])")
    for ln in lines[2:]:
        cells = [c.strip() for c in ln.strip("|").split("|")]
        if want.search(cells[0]):
            return "\n".join(f"{h}: {c}" for h, c in zip(head, cells))
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--json", action="store_true", help="print the rows as JSON")
    ap.add_argument("--markdown", metavar="PATH", help="also write the table as markdown")
    ap.add_argument("--rerun", metavar="FINDING", help="print a finding's rebuild and rerun commands, then stop")
    a = ap.parse_args(argv)
    if a.rerun:
        found = rerun(a.rerun)
        if found is None:
            print(f"{a.rerun}: no row in REPRODUCE.md's per-finding table", file=sys.stderr)
            return 2
        print(found)
        print("\n(Printed only. Nothing was run: the model runs need a Voyager key or Sol's A100s.)")
        return 0
    table = rows()
    bad = check(table)
    if a.json:
        print(json.dumps(table, indent=1))
    else:
        print(plain(table))
    if a.markdown:
        Path(a.markdown).write_text(
            "# The report's numbers, recomputed\n\n"
            "Written by `cot-disclosure/tools/reproduce_key_results.py --markdown` from the tracked, numbers-only "
            "summaries (`make reproduce` prints the same table). \"Stored\" intervals are paired differences read as "
            "the summary holds them; the commands that rebuild each summary are in [REPRODUCE.md](../../REPRODUCE.md)."
            "\n\n" + markdown(table))
    ok = len(table) - len({b.split(":")[0] for b in bad})
    if bad:
        print(f"\n{ok} of {len(table)} rows match. Mismatches:", file=sys.stderr)
        for b in bad:
            print("  " + b, file=sys.stderr)
        return 1
    print(f"\nAll {len(table)} rows match the report.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
