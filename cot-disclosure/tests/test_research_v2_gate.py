"""Research v2's submission gate (research_v2/sol/gate.py): accounts, concurrency (2, Ritik's cap), the job name,
the account's limits (with live running GPU-minutes) and the budget."""
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE / "research_v2" / "sol"))

import gate  # noqa: E402

ACC = {"class_x": {"account": "class_x", "partition": "public", "qos": "class", "gpu_run_min": 960.0,
                   "max_jobs": 10.0, "max_submit": 10.0, "max_wall_h": 24.0, "max_gpus": 4.0}}


def led(*rows):
    return [{"line": line, "gpu_hours": str(h)} for line, h in rows]


def test_tracked_accounts_are_cse598s_only():
    """Dec 13, 18:58: only the accounts with a recorded basis (CSE 598's); CSE 572's and 579's aren't confirmed."""
    acc = gate.load_accounts()
    assert set(acc) == {"class_cse59888883fall2026", "class_cse598fall2026"}
    assert all(a["max_jobs"] == 2 and a["gpu_run_min"] == 960 and a["max_gpus"] == 4 for a in acc.values())
    base = ["--line", "smoke", "--gpus", "1", "--hours", "0.5", "--live-jobs", "0", "--live-gpu-hours", "0"]
    assert gate.main(["--account", "class_cse59888883fall2026", "--name", "v2-smoke-olmo", *base]) == 0
    assert gate.main(["--account", "grp_hdavulcu", "--name", "v2-smoke-olmo", *base]) == 1
    assert gate.main(["--account", "class_cse59888883fall2026", "--name", "trackA-feeder", *base]) == 1
    for other in ("class_cse57268549fall2026", "class_cse579spring2026"):
        assert gate.main(["--account", other, "--name", "v2-smoke-olmo", *base]) == 1


def test_lab_account_is_never_used_even_if_listed():
    acc = dict(ACC, grp_hdavulcu=dict(ACC["class_x"], account="grp_hdavulcu"))
    assert any("never used" in w for w in gate.refusals("grp_hdavulcu", "smoke", 1, 1, 0, 0, acc, []))
    assert any("never used" in w for w in gate.refusals("grp_davalcu", "smoke", 1, 1, 0, 0, acc, []))


def test_a_listed_account_within_every_limit_passes():
    assert gate.refusals("class_x", "smoke", 1, 2, 0, 0, ACC, []) == []


def test_concurrency_and_account_limits():
    assert any("third" in w for w in gate.refusals("class_x", "smoke", 1, 1, 2, 2, ACC, []))
    assert gate.refusals("class_x", "smoke", 1, 1, 1, 1, ACC, []) == []
    assert any("running cap" in w for w in gate.refusals("class_x", "smoke", 4, 2, 1, 4, ACC, [], live_gpu_run_min=481))
    assert gate.refusals("class_x", "smoke", 4, 2, 1, 4, ACC, [], live_gpu_run_min=480) == []         # 960, the cap
    assert gate.refusals("class_x", "smoke", 4, 1, 1, 4, ACC, [], live_gpu_run_min=480) == []         # 720
    assert any("doesn't start" in w for w in gate.refusals("class_x", "smoke", 1, 1, 0, 0, ACC, [], name="bench"))
    assert any("max wall" in w for w in gate.refusals("class_x", "smoke", 1, 30, 0, 0, ACC, []))
    assert any("max (4)" in w for w in gate.refusals("class_x", "smoke", 8, 1, 0, 0, ACC, []))
    assert any("running cap" in w for w in gate.refusals("class_x", "smoke", 4, 5, 0, 0, ACC, []))   # 1,200 > 960


def test_budget_total_and_method_caps():
    assert any("over 800" in w for w in gate.refusals("class_x", "E1", 1, 4, 0, 2, ACC, led(("B", 795))))
    assert any("M2 would reach" in w for w in gate.refusals("class_x", "M2", 1, 4, 0, 0, ACC, led(("M2", 148))))
    assert gate.refusals("class_x", "M2", 1, 4, 0, 0, ACC, led(("M2", 148)), verdict_done=True) == []
    assert gate.refusals("class_x", "E1", 1, 4, 0, 0, ACC, led(("M2", 148))) == []      # other lines don't count
