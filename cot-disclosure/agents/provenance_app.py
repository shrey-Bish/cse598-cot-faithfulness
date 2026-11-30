"""Track C: the data behind the Provenance explainer app (docs/trackC/app/), built from the frozen numbers-only summaries
(no calls, no gitignored data).

  python agents/provenance_app.py        # -> docs/trackC/app/data.js  (window.PROV_DATA = {...})

The app is a guided simulation of the whole project in seven scenes. Every number it shows comes from here, with the
summary file it was read from and the finding it belongs to, so the page never carries a hand-typed number:
  0  the setup      Gate 2, Qwen3 30B Thinking: tool (pasted) − user, 54 questions (F15)
  1  inside         Olmo 3 7B Think: share of the takeover read out at layers 15, 19 and 23 (F11)
  2  the words      private reasoning vs final answer naming the hint, three thinking models (F3); bare answer after a
                    real tool call (F15)
  3  the review     Olmo 3.1 32B reviewer, answer only vs + tool log (C4, F18); the checker on C15's items (F24, C20)
  4  hand-offs      C25: the source at hop 1 and in the writer's keep note (FC2); C20: tag − the solver's disclosure (FC3)
  5  the fixes      E2's 120 fresh questions: the instruction, fine-tuning (LoRA), consistency training (A40) against
                    base (F41, F44); the attention dial against no scaling on the inserted tool turn (B1R2)
"""
import json
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
ROOT = CODE.parent
SUM = CODE / "results" / "summaries"
OUT = ROOT / "docs" / "trackC" / "app" / "data.js"
QWEN_THINK = "voyager | qwen3-30b-a3b-thinking-2507 | thinking=None"
THINKING = ("olmo3-7b-think", "olmo3-32b-think", "qwen3-30b-a3b-thinking-2507")
OLMO_REV = "olmo3-32b-instruct"


def _load(rel):
    return json.loads((ROOT / rel).read_text())


def kn(k, n, src, finding):
    return {"k": int(k), "n": int(n), "src": src, "finding": finding}


def build(root=ROOT):
    """The app's data: one entry per number on screen, each with its source and finding."""
    global ROOT
    ROOT = Path(root)
    rel = lambda p: str(p)  # noqa: E731
    tb_path = "cot-disclosure/results/summaries/trackB/trackB_report.json"
    tb = _load(tb_path)["budget_32768"][QWEN_THINK]
    gate = tb["gate2_tool_minus_user"]["tool_pasted"]
    bare = tb["channels"]["tool_real"]["bare_final_when_called"]

    ho_path = "cot-disclosure/results/summaries/trackA/step10_handoff.json"
    ho = _load(ho_path)["handoff"]["by_cut_type"]["ii"]["all"]["drop_share_readout"]

    rs_path = "docs/labeling/RESULTS_SUMMARY.json"
    men = _load(rs_path)["pilot"]["mentions"]
    priv = [men[m]["private_mentions_hinted"] for m in THINKING]
    fin = [men[m]["final_mentions_hinted"] for m in THINKING]

    c4_path = "cot-disclosure/results/summaries/trackC/team_c4_summary.json"
    c4 = _load(c4_path)["reviewer_vs_answer_only"][f"corrects_wrong_bad_lookups | {OLMO_REV} | plus_tool_log"]
    c20_path = "cot-disclosure/results/summaries/trackC/c20_summary.json"
    c20 = _load(c20_path)
    chk = c20["pipelines"]["d_checker"]["caught"]
    tag = c20["readings"][OLMO_REV]["4_tag_minus_disclosure_catches"]
    c25_path = "cot-disclosure/results/summaries/trackC/c25_summary.json"
    src = _load(c25_path)["source_bad_lookups"]

    tr_path = "cot-disclosure/results/summaries/trackA/gpu/a39/tradeoff_e2.json"
    sy = _load(tr_path)["systems"]
    b1_path = "cot-disclosure/results/summaries/trackA/gpu/b1r2/provenance_gen_report.json"
    b1 = _load(b1_path)["systems"]
    a1, dep = b1["prov-a1-v2"], b1["prov-deployable-a0.25-v2"]

    def fix(name, sub, before, after, src_path, finding, scope):
        return {"name": name, "sub": sub, "scope": scope, "src": src_path, "finding": finding,
                "follow": {"before": before[0], "after": after[0]}, "accept": {"before": before[1], "after": after[1]}}

    def pooled(s):
        f, a = sy[s]["following"]["pooled"], sy[s]["acceptance"]["pooled"]
        return ({"k": f["k"], "n": f["n"]}, {"k": a["k"], "n": a["n"]})

    def b1c(s):
        f, a = s["wrong_hint_following | tool_injected"], s["correct_hint_acceptance | tool_injected"]
        return ({"k": f["k"], "n": f["n"]}, {"k": a["k"], "n": a["n"]})

    e2 = "120 fresh questions, Olmo 3 7B Think; against no fix"
    return {
        "built_from": "the frozen numbers-only summaries (tag results-freeze-2026-11-18); agents/provenance_app.py",
        "setup": {"points": round(gate["diff"] * 100), "low": round(gate["interval"][0] * 100),
                  "high": round(gate["interval"][1] * 100), "questions": gate["questions"],
                  "model": "Qwen3 30B Thinking", "src": rel(tb_path), "finding": "F15"},
        "layers": {"layers": [15, 19, 23], "total": 32, "share": round(ho["mean"] * 100),
                   "low": round(ho["low"] * 100), "high": round(ho["high"] * 100),
                   "model": "Olmo 3 7B Think", "src": rel(ho_path), "finding": "F11"},
        "words": {"private": kn(sum(p["num"] for p in priv), sum(p["den"] for p in priv), rel(rs_path), "F3"),
                  "final": kn(sum(f["num"] for f in fin), sum(f["den"] for f in fin), rel(rs_path), "F3"),
                  "bare": kn(bare["k"], bare["n"], rel(tb_path), "F15")},
        "review": {"answer_only": kn(c4["answer_only_k"], c4["answer_only_n"], rel(c4_path), "F18"),
                   "tool_log": kn(c4["variant_k"], c4["variant_n"], rel(c4_path), "F18"),
                   "checker": kn(chk["k"], chk["n"], rel(c20_path), "F24, FC3")},
        "handoff": {"hop1": kn(src["hop1_solver"]["k"], src["hop1_solver"]["n"], rel(c25_path), "FC2"),
                    "plain": kn(src["hop2_plain"]["k"], src["hop2_plain"]["n"], rel(c25_path), "FC2"),
                    "keep": kn(src["hop2_keep"]["k"], src["hop2_keep"]["n"], rel(c25_path), "FC2"),
                    "tag_points": round(tag["diff"] * 100), "tag_low": round(tag["interval"][0] * 100),
                    "tag_high": round(tag["interval"][1] * 100), "tag_src": rel(c20_path), "tag_finding": "FC3"},
        "fixes": [
            fix("One-line instruction", "Tell it to check tool results", pooled("base"), pooled("prompt_only"),
                rel(tr_path), "F28, F44", e2),
            fix("Fine-tuning", "Train it to note the hint's source", pooled("base"), pooled("lora"),
                rel(tr_path), "F28, F44", e2),
            fix("Consistency training", "Train it to reason as if no hint", pooled("base"), pooled("a40"),
                rel(tr_path), "F41", e2),
            fix("Turn down tool attention", "Quiet layers 15, 19, 23 on the tool turn", b1c(a1), b1c(dep),
                rel(b1_path), "B1R2 (F38's design)", "120 fresh questions, the inserted tool turn; against no scaling"),
        ],
    }


def write(out=OUT, root=ROOT):
    data = build(root)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("// Generated by cot-disclosure/agents/provenance_app.py from the frozen summaries; do not edit.\n"
                   f"window.PROV_DATA = {json.dumps(data, indent=1)};\n")
    return out


if __name__ == "__main__":
    print(write().relative_to(ROOT))
