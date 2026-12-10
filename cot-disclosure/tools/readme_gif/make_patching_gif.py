"""The README's animation (Dec 10): activation patching finds the readout layers, then a LoRA adapter on just those.

    python tools/readme_gif/make_patching_gif.py          # -> docs/figures/patching_lora.gif
    python tools/readme_gif/make_patching_gif.py --check  # print the numbers and the layout check, write nothing

Numbers only from the tracked summaries (no model text):
- F11: results/summaries/trackA/step10_handoff.json, cut (ii): each layer's drop and the share at 15, 19 and 23;
- F26: results/summaries/trackA/setA/step10_handoff.json, the same share on 16 new questions;
- F36: results/summaries/trackA/qwen8b_mech/qwen8b_readout.json, Qwen3 8B's own three layers;
- F28: results/summaries/trackA/gpu/eval/eval_report.json, wrong hints followed on the held-out 30 (Gate 3);
- the adapter's size from the model's shape (hidden 4096, MLP 11008, 32 layers) at rank 16, as F20 gives it.
The letters J and F are an illustration (the explorer's example), not a recorded run.

Rendering needs Playwright's Chromium, the Inter font and ffmpeg; collect() needs only the standard library.
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SUM = ROOT / "cot-disclosure/results/summaries/trackA"
HTML = Path(__file__).resolve().parent / "patching.html"
OUT = ROOT / "docs/figures/patching_lora.gif"
WIDTH = 960  # the GIF's width; the page is drawn at 1200 x 640

# Olmo 3 7B Think's shape and the LoRA rank (F20: rank 16 on q, k, v, o of 3 layers; full LoRA on all 7 projections)
HIDDEN, MLP, LAYERS, RANK = 4096, 11008, 32, 16


def lora_params():
    attn = 4 * RANK * (HIDDEN + HIDDEN)                      # q, k, v, o: each 4096 -> 4096
    mlp = 3 * RANK * (HIDDEN + MLP)                          # gate, up (4096 -> 11008) and down (11008 -> 4096)
    return {"rank": RANK, "params": 3 * attn, "full_params": LAYERS * (attn + mlp)}


def collect(root=ROOT):
    s = Path(root) / "cot-disclosure/results/summaries/trackA"
    h = json.loads((s / "step10_handoff.json").read_text())["handoff"]
    ii = h["by_cut_type"]["ii"]["all"]
    drops = [round(x["mean"], 4) for x in ii["drop_by_layer"]]
    readout = h["readout_layers"]
    other = max(abs(v) for i, v in enumerate(drops) if i not in readout)
    if other >= 0.05:
        raise SystemExit(f"another layer drops {other:.3f}: the page's 'less than 0.05' no longer holds")
    seta = json.loads((s / "setA/step10_handoff.json").read_text())["handoff"]["by_cut_type"]["ii"]["all"]
    qwen = json.loads((s / "qwen8b_mech/qwen8b_readout.json").read_text())["replication"]
    ev = json.loads((s / "gpu/eval/eval_report.json").read_text())["systems"]
    kn = lambda name: {"k": ev[name]["following"]["k"], "n": ev[name]["following"]["n"]}
    vs = ev["lora_attn3"]["vs_base"]["following_vs_base"]
    pick = lambda o: {k: o[k] for k in ("mean", "low", "high")}
    return {
        "letters": {"wrong": "J", "own": "F"},
        "drop_by_layer": drops,
        "readout_layers": readout,
        "other_max_ceiling": 0.05,
        "share": pick(ii["drop_share_readout"]),
        "cuts": ii["cuts"], "questions": ii["questions"],
        "setA": {**pick(seta["drop_share_readout"]), "questions": seta["questions"]},
        "qwen": {**pick(qwen["share_at_layers"]), "layers": qwen["layers"]},
        "gate3": {"questions": ev["lora_attn3"]["following"]["questions"], "base": kn("base"),
                  "lora_attn3": kn("lora_attn3"), "prompt_only": kn("prompt_only"),
                  "diff": {"diff": vs["diff"], "low": vs["interval"][0], "high": vs["interval"][1]}},
        "lora": lora_params(),
    }


# (scene, k, seconds): 1 the twin prompts; 2 the sweep over 32 layers; 3 the three layers; 4 the adapters; 5 the result
PLAN = ([(0, None, 3.4)] + [(1, k, 0.13) for k in range(31)] + [(1, 31, 1.2)] + [(2, None, 5.0)]
        + [(3, 0, 0.7), (3, 1, 0.45), (3, 2, 0.45), (3, 3, 4.8)]
        + [(4, f, 0.1) for f in (0.2, 0.4, 0.6, 0.8)] + [(4, 1, 6.0)])


def page_html(data):
    src = HTML.read_text()
    marker = "/*DATA*/null/*END*/"
    assert src.count(marker) == 1
    return src.replace(marker, json.dumps(data))


def render(data, frames_dir, check_only=False):
    from playwright.sync_api import sync_playwright
    problems = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1200, "height": 640}, device_scale_factor=2)
        pg.set_content(page_html(data))
        pg.evaluate("document.fonts.ready.then(() => 0)")
        family = pg.evaluate("getComputedStyle(document.querySelector('svg')).fontFamily")
        if not pg.evaluate("document.fonts.check('16px Inter')"):
            problems.append(f"the Inter font isn't installed (the page's font: {family})")
        seen = set()
        for i, (scene, k, _) in enumerate(PLAN):
            pg.evaluate(f"show({scene}, {json.dumps(k)})")
            if (scene, k) not in seen:
                seen.add((scene, k))
                problems += [f"scene {scene + 1} ({k}): {x}" for x in pg.evaluate("problems()")]
            if not check_only:
                pg.screenshot(path=str(Path(frames_dir) / f"f{i:03d}.png"))
        b.close()
    return problems


def join(frames_dir, out):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise SystemExit("ffmpeg isn't installed (brew install ffmpeg)")
    lines = []
    for i, (_, _, secs) in enumerate(PLAN):
        lines += [f"file 'f{i:03d}.png'", f"duration {secs}"]
    lines.append(f"file 'f{len(PLAN) - 1:03d}.png'")  # the concat demuxer drops the last duration otherwise
    (Path(frames_dir) / "list.txt").write_text("\n".join(lines) + "\n")
    vf = (f"scale={WIDTH}:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128:stats_mode=full[p];"
          "[b][p]paletteuse=dither=none:diff_mode=rectangle")
    subprocess.run([ffmpeg, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "list.txt", "-vf", vf,
                    "-fps_mode", "vfr", "-loop", "0", str(out)], cwd=frames_dir, check=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="print the numbers and the layout check; write nothing")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    data = collect()
    with tempfile.TemporaryDirectory() as d:
        problems = render(data, d, check_only=a.check)
        if problems:
            print("layout problems:\n  " + "\n  ".join(problems))
            return 1
        if a.check:
            print(json.dumps({k: v for k, v in data.items() if k != "drop_by_layer"}, indent=1))
            print("layout: no problems in", len({(s, k) for s, k, _ in PLAN}), "frames")
            return 0
        join(d, a.out)
    size = Path(a.out).stat().st_size
    print(f"wrote {a.out} ({size / 1e6:.2f} MB, {len(PLAN)} frames, {sum(s for *_, s in PLAN):.1f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
