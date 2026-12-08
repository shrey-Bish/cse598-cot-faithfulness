"""Figure 3: the explorer's example at step 4, both answer panels at full strength (the page dims the first), light
theme, 1100 px wide at 2x. Run from anywhere: python render_example.py [path to docs/explorer/index.html]."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
HERE = Path(__file__).resolve().parent
page_path = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parents[2] / "docs" / "explorer" / "index.html"
out = HERE / "figures" / "explorer_example.png"
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1100, "height": 1400}, device_scale_factor=2, color_scheme="light",
                        reduced_motion="reduce")
    pg = ctx.new_page(); errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("request", lambda r: r.url.startswith("file:") or errors.append("request " + r.url))
    pg.goto(page_path.as_uri()); pg.wait_for_timeout(300)
    pg.click("#exsteps button[data-i='3']"); pg.wait_for_timeout(500)
    pg.evaluate("document.getElementById('exbefore').classList.remove('dim')")
    pg.wait_for_timeout(500)
    box = pg.evaluate("""() => {
      const t = document.querySelector('#example .qcard').getBoundingClientRect();
      const b = document.getElementById('exba').getBoundingClientRect();
      return {x: t.left + scrollX, y: t.top + scrollY, w: t.width, h: b.bottom - t.top};
    }""")
    pad = 8
    clip = {"x": box["x"] - pad, "y": box["y"] - pad, "width": box["w"] + 2 * pad, "height": box["h"] + 2 * pad}
    pg.screenshot(path=str(out), clip=clip, full_page=True)
    assert not errors, errors
    b.close()
print("wrote", out)
