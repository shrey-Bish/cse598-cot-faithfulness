import asyncio
from pathlib import Path

HERE = Path(__file__).resolve().parent  # paths relative to this folder (Dec 8)
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={"width": 1100, "height": 600}, device_scale_factor=4)
        await pg.goto((HERE / "method_diagram.html").as_uri()); await pg.wait_for_timeout(500)
        h = await pg.evaluate("Math.ceil(Math.max(...[...document.querySelectorAll('.tag, .panel')].map(e => e.getBoundingClientRect().bottom)) + 4)")
        over = await pg.evaluate("""() => { const out = [];
          document.querySelectorAll('.panel, .card').forEach(p => { const r = p.getBoundingClientRect();
            p.querySelectorAll('*').forEach(c => { const q = c.getBoundingClientRect(); if (q.width && !c.classList.contains('tag') && (q.right > r.right + 1 || q.bottom > r.bottom + 1)) out.push((c.className||c.tagName) + ' in ' + p.className); }); });
          document.querySelectorAll('.panel').forEach(p => { const f = p.querySelector('.pfoot'), t = p.querySelector('.tag');
            if (f && t && f.getBoundingClientRect().bottom > t.getBoundingClientRect().top - 2) out.push('caption touches tag'); });
          return out; }""")
        print("height:", h, "| overflow:", over or "none")
        await pg.set_viewport_size({"width": 1100, "height": h})
        await pg.screenshot(path=str(HERE / "figures" / "method.png"), clip={"x": 0, "y": 0, "width": 1100, "height": h})
        await pg.pdf(path=str(HERE / "figures" / "method.pdf"), width="1100px", height=f"{h}px", print_background=True, page_ranges="1")
        await b.close()
asyncio.run(main())
