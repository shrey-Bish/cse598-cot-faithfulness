"""The project explorer (docs/explorer/index.html, Dec 8): one offline page.

- Its DATA equals the tracked summaries: Qwen3-8B's user and own-call following (Track B's report), the six
  reviewers' corrections out of 73 (Track C's summaries), the fixes on E2 (tradeoff_e2.json) and the readout layers
  (step10_handoff.json). Its GPU-hours are method.json's; its run count is E2's.
- It reaches nothing outside itself: no URL in the file, and in a browser no request but the file.
- In a browser (playwright, skipped without it): every control used with no console error, light and dark, desktop
  and phone; no sideways scroll; no internal code in the visible text.
"""
import json
import re
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
PAGE = CODE.parent / "docs" / "explorer" / "index.html"
SUM = CODE / "results" / "summaries"
HTML = PAGE.read_text()
CODES = re.compile(r"\b(A\d{2}|F\d{1,2}|FB\d|FC\d|B\d{1,2}(R2?)?|C\d{1,2}|E2|L[346]|Gate \d|J-(opus|qwen|olmo)|tool_(real|pasted|injected)|prompt_only|lora(_\w+)?|a40\w*)\b")


def page_data():
    """The page's DATA block, its JS object read as JSON (comments dropped, keys quoted)."""
    js = re.search(r"const DATA = (\{.*?\n\});", HTML, re.S).group(1)
    js = re.sub(r"//[^\n]*", "", js)
    return json.loads(re.sub(r"([{,]\s*)(\w+)\s*:", r'\1"\2":', js))


DATA = page_data()
TRADEOFF = json.loads((SUM / "trackA" / "gpu" / "a39" / "tradeoff_e2.json").read_text())


def kn(d):
    return [d["k"], d["n"]]


def test_the_hero_is_qwen3_8b_with_thinking_on():
    ch = json.loads((SUM / "trackB" / "trackB_report.json").read_text())["budget_32768"][
        "sol_vllm | qwen3-8b | thinking=True"]["channels"]
    assert kn(DATA["hero"]["person"]) == kn(ch["user"]["following"]) == [16, 162]
    assert kn(DATA["hero"]["tool"]) == kn(ch["tool_real"]["following"]) == [143, 162]


REVIEWERS = {
    "Olmo 3.1 32B": ("team_c4_summary.json", "olmo3-32b-instruct"),
    "Olmo 3 7B Instruct": ("team_c11_summary.json", "olmo3-7b-instruct"),
    "Qwen3 30B Instruct": ("team_c4_summary.json", "qwen3-30b-a3b-instruct-2507"),
    "Qwen3 30B Thinking": ("team_c11_summary.json", "qwen3-30b-a3b-thinking-2507"),
    "Granite 4.1 30B": ("team_c13_granite_summary.json", "granite-4.1-30b"),
    "Mistral Small 3.2": ("team_c13_mistral_summary.json", "mistral-small-3.2-24b"),
}


def test_the_reviewers_are_track_cs_counts_out_of_73():
    assert [r["m"] for r in DATA["reviewers"]] == list(REVIEWERS)
    for r in DATA["reviewers"]:
        f, model = REVIEWERS[r["m"]]
        by = json.loads((SUM / "trackC" / f).read_text())["by_team_model_variant"]

        def corrects(variant):
            return kn(by[f"tool | {model} | {variant}"]["bad_lookups"]["reviewer_alone"]["corrects_wrong_solver"])
        assert corrects("answer_only") == [r["a"], 73], r["m"]
        assert corrects("plus_tool_log") == [r["t"], 73], r["m"]
        assert r.get("olmo", False) == r["m"].startswith("Olmo"), r["m"]


def test_the_fixes_are_e2s_pooled_counts():
    sy = TRADEOFF["systems"]
    for f, key in zip(DATA["fixes"], ("base", "prompt_only", "a40")):
        assert f["wrong"] == kn(sy[key]["following"]["pooled"]), key
        assert f["right"] == kn(sy[key]["acceptance"]["pooled"]), key


def test_the_layers_are_step_10s_readout():
    h = json.loads((SUM / "trackA" / "step10_handoff.json").read_text())["handoff"]
    ii = h["by_cut_type"]["ii"]["all"]
    lay = DATA["layers"]
    assert lay["n"] == len(ii["drop_by_layer"]) == 32
    assert lay["full"] == h["full_attention_layers"]
    assert sorted(int(k) for k in lay["read"]) == h["readout_layers"]
    for k, share in lay["read"].items():
        assert share == round(ii["drop_by_layer"][int(k)]["mean"], 2), k
    assert lay["total"] == round(ii["drop_share_readout"]["mean"], 2) == 0.90
    assert "4,096" in HTML and h["window"] == 4096


def test_the_counts_in_the_text():
    method = json.loads((CODE / "tools" / "demo_template" / "method.json").read_text())
    assert f"<b>&#8776;{round(method['running']['gpu_total']['v']['gpu_hours'])}</b>GPU-hours on one Sol account" in HTML
    runs = sum(c["expected"] for c in TRADEOFF["completeness"].values())
    assert f"<b>{runs:,}</b>runs testing the fixes" in HTML and runs == 10080


def test_the_page_reaches_nothing_outside_itself():
    assert not re.search(r"https?:|//[\w.-]+\.\w+/", HTML)
    assert all(u.startswith("#") for u in re.findall(r'\b(?:src|href|action)="([^"]*)"', HTML))
    for bad in ("url(", "@import", "fetch(", "XMLHttpRequest", "WebSocket", "import("):
        assert bad not in HTML, bad


@pytest.fixture(scope="module")
def browser():
    pw = pytest.importorskip("playwright.sync_api")
    with pw.sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.mark.parametrize("width,scheme", [(1280, "light"), (1280, "dark"), (390, "light")])
def test_in_a_browser_every_control_works_with_no_error_or_request(browser, width, scheme):
    pg = browser.new_page(viewport={"width": width, "height": 900}, color_scheme=scheme, reduced_motion="reduce")
    errors, requests = [], []
    pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("request", lambda r: requests.append(r.url))
    pg.goto(PAGE.as_uri())
    assert pg.evaluate("document.documentElement.scrollWidth") <= width
    for b in pg.query_selector_all("main button"):
        b.click()
    pg.click(".switch button[data-v=tool]")
    assert pg.inner_text("#heroNum") == "88%" and pg.inner_text("#heroCounts") == "143 of 162 runs, thinking on"
    pg.click("#revsw button[data-v=t]")
    assert [v.inner_text() for v in pg.query_selector_all("#revrows .v")] == [str(r["t"]) for r in DATA["reviewers"]]
    pg.click("#fixsw button[data-v='0']")
    assert pg.inner_text("#fwN").split()[0] == "42%" and pg.inner_text("#frN").split()[0] == "92%"
    if width > 980:
        pg.click("#themebtn")
    assert pg.evaluate("document.documentElement.scrollWidth") <= width
    hit = CODES.search(pg.inner_text("body"))
    assert not hit, hit.group(0)
    assert not errors, errors[:5]
    assert all(u.startswith(("file:", "data:", "blob:")) for u in requests), requests[:5]
    pg.close()
