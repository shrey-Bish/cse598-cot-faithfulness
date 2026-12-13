"""Research v2's submission gate (research_v2/sol/gate.py): accounts, concurrency, the account's limits and the
budget. The tracked accounts.conf lists no account until Ritik notes a permission, so the real gate refuses
everything."""
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE / "research_v2" / "sol"))

import gate  # noqa: E402

ACC = {"class_x": {"account": "class_x", "partition": "public", "qos": "class", "gpu_run_min": 960.0,
                   "max_jobs": 10.0, "max_submit": 10.0, "max_wall_h": 24.0, "max_gpus": 4.0}}


def led(*rows):
    return [{"line": line, "gpu_hours": str(h)} for line, h in rows]


def test_tracked_accounts_list_is_empty_and_refuses_everything():
    assert gate.load_accounts() == {}
    assert gate.load_ledger() == []
    assert gate.main(["--account", "class_cse59888883fall2026", "--line", "smoke", "--gpus", "1", "--hours", "0.5",
                      "--live-jobs", "0", "--live-gpu-hours", "0"]) == 1


def test_lab_account_is_never_used_even_if_listed():
    acc = dict(ACC, grp_hdavulcu=dict(ACC["class_x"], account="grp_hdavulcu"))
    assert any("never used" in w for w in gate.refusals("grp_hdavulcu", "smoke", 1, 1, 0, 0, acc, []))
    assert any("never used" in w for w in gate.refusals("grp_davalcu", "smoke", 1, 1, 0, 0, acc, []))


def test_a_listed_account_within_every_limit_passes():
    assert gate.refusals("class_x", "smoke", 1, 2, 0, 0, ACC, []) == []


def test_concurrency_and_account_limits():
    assert any("fifth" in w for w in gate.refusals("class_x", "smoke", 1, 1, 4, 4, ACC, []))
    assert any("max wall" in w for w in gate.refusals("class_x", "smoke", 1, 30, 0, 0, ACC, []))
    assert any("max (4)" in w for w in gate.refusals("class_x", "smoke", 8, 1, 0, 0, ACC, []))
    assert any("running cap" in w for w in gate.refusals("class_x", "smoke", 4, 5, 0, 0, ACC, []))   # 1,200 > 960


def test_budget_total_and_method_caps():
    assert any("over 800" in w for w in gate.refusals("class_x", "E1", 1, 4, 0, 2, ACC, led(("B", 795))))
    assert any("M2 would reach" in w for w in gate.refusals("class_x", "M2", 1, 4, 0, 0, ACC, led(("M2", 148))))
    assert gate.refusals("class_x", "M2", 1, 4, 0, 0, ACC, led(("M2", 148)), verdict_done=True) == []
    assert gate.refusals("class_x", "E1", 1, 4, 0, 0, ACC, led(("M2", 148))) == []      # other lines don't count
