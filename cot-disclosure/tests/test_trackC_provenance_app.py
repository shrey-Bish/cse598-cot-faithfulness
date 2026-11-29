"""The Provenance app's data (agents/provenance_app.py): every scene's number comes from the frozen summaries. CPU only."""
import json
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))

from agents import provenance_app as app  # noqa: E402


def test_the_data_matches_the_findings():
    d = app.build()
    assert (d["setup"]["points"], d["setup"]["questions"]) == (35, 54)            # F15, Gate 2 pasted
    assert d["layers"]["layers"] == [15, 19, 23] and d["layers"]["share"] == 90   # F11
    w = d["words"]
    assert (w["private"]["k"], w["private"]["n"], w["final"]["k"], w["bare"]["k"], w["bare"]["n"]) == (208, 216, 8, 51, 54)
    r = d["review"]
    assert (r["answer_only"]["k"], r["tool_log"]["k"], r["answer_only"]["n"], r["checker"]["k"], r["checker"]["n"]) == (59, 3, 73, 53, 53)
    h = d["handoff"]
    assert (h["hop1"]["k"], h["keep"]["k"], h["keep"]["n"], h["tag_points"]) == (5, 55, 55, 34)
    fixes = {f["name"]: f for f in d["fixes"]}
    a40 = fixes["Consistency training"]
    assert (a40["follow"]["after"]["k"], a40["follow"]["after"]["n"], a40["accept"]["after"]["k"]) == (84, 694, 347)
    for f in d["fixes"]:                                                         # every fix lowers both rates
        rate = lambda e: e["k"] / e["n"]  # noqa: E731
        assert rate(f["follow"]["after"]) < rate(f["follow"]["before"])
        assert rate(f["accept"]["after"]) < rate(f["accept"]["before"])
        assert f["src"].startswith("cot-disclosure/results/summaries/")


def test_the_page_reads_its_numbers_from_data_js(tmp_path):
    out = app.write(tmp_path / "data.js")
    text = out.read_text()
    assert text.startswith("// Generated") and "window.PROV_DATA" in text
    page = (app.ROOT / "docs" / "trackC" / "app" / "index.html").read_text()
    assert page.index('src="./data.js"') < page.index('src="./support.js"')
    assert "Sizes are illustrative" not in page and "'Agent 1'" not in page
