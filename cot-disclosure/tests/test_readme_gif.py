"""The README's animation (Dec 10): tools/readme_gif/make_patching_gif.py -> docs/figures/patching_lora.gif.

- collect() reads every number from the tracked summaries, and they are the frozen findings' (F11, F26, F36, F28);
  the adapter's size is F20's (1,572,864 of 39,976,960).
- The page reaches nothing outside itself, and every number it shows comes from DATA.
- The committed GIF: a looping GIF, 960 x 512, the plan's frames and timing, and small enough for a README.
"""
import importlib.util
import re
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
TOOL = CODE / "tools" / "readme_gif" / "make_patching_gif.py"
GIF = CODE.parent / "docs" / "figures" / "patching_lora.gif"
spec = importlib.util.spec_from_file_location("make_patching_gif", TOOL)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
D = m.collect()
iv = lambda o: f"{o['mean']:.2f} [{o['low']:.2f}, {o['high']:.2f}]"


def test_the_numbers_are_the_frozen_findings():
    assert D["readout_layers"] == [15, 19, 23] and len(D["drop_by_layer"]) == 32
    assert iv(D["share"]) == "0.90 [0.85, 0.96]" and (D["cuts"], D["questions"]) == (19, 9)          # F11
    assert [f"{D['drop_by_layer'][i]:.2f}" for i in (15, 19, 23)] == ["0.34", "0.17", "0.39"]      # F11, per layer
    assert max(abs(v) for i, v in enumerate(D["drop_by_layer"]) if i not in (15, 19, 23)) < 0.05
    assert iv(D["setA"]) == "0.90 [0.76, 1.06]" and D["setA"]["questions"] == 16                     # F26
    assert iv(D["qwen"]) == "0.70 [0.60, 0.83]" and D["qwen"]["layers"] == [21, 22, 29]              # F36
    g = D["gate3"]                                                                                     # F28
    assert (g["base"], g["lora_attn3"], g["prompt_only"]) == ({"k": 249, "n": 530}, {"k": 212, "n": 534},
                                                               {"k": 179, "n": 532})
    assert [round(100 * g["diff"][k]) for k in ("diff", "low", "high")] == [-7, -13, -2]
    assert g["questions"] == 30
    assert D["lora"] == {"rank": 16, "params": 1_572_864, "full_params": 39_976_960}                  # F20
    assert f"{100 * D['lora']['params'] / D['lora']['full_params']:.1f}" == "3.9"


def test_the_page_is_self_contained_and_draws_from_data():
    html = m.HTML.read_text()
    assert re.findall(r"https?://[^\s\"']+", html) == ["http://www.w3.org/2000/svg"] * 2   # the SVG namespace only
    assert not re.search(r"\b(src|href)\s*=", html) and "fetch(" not in html
    script = html.split("<script>", 1)[1]
    for n in ("0.90", "0.85", "0.96", "0.34", "0.17", "0.39", "249", "179", "530", "534", "532"):
        assert n not in script, n  # typed into the page instead of read from DATA (212 is also the stack's top, in px)
    page = m.page_html(D)
    assert page.count('"readout_layers": [15, 19, 23]') == 1


def test_the_committed_gif():
    from PIL import Image
    assert GIF.read_bytes()[:6] == b"GIF89a"
    assert GIF.stat().st_size < 1_500_000
    with Image.open(GIF) as im:
        assert im.size == (m.WIDTH, 512) and im.info.get("loop") == 0
        # ffmpeg's concat list repeats the last frame so that its duration is kept: one frame more than the plan
        assert im.n_frames == len(m.PLAN) + 1
        total = 0
        for i in range(im.n_frames):
            im.seek(i); total += im.info["duration"]
    assert abs(total / 1000 - sum(s for *_, s in m.PLAN)) < 0.3
