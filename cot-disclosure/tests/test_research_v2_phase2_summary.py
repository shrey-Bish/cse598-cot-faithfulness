"""Phase 2's numbers-only summary (research_v2/phase2_summary.py): its pure parts on made-up inputs."""
import json
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))

from research_v2 import phase2_summary as ps  # noqa: E402


def run(rid, item, seed, tokens, finish="stop", text="MODEL-TEXT-SENTINEL"):
    return {"run_id": rid, "item_id": item, "seed": seed, "completion_tokens": tokens, "finish_reason": finish,
            "text": text, "prompt_tokens": 10}


def test_m1_counts_runs_items_seeds_and_tokens_and_keeps_no_text():
    runs = [run("a", "q1", 0, 10), run("b", "q1", 1, 30, "length"), run("c", "q2", 0, 20), run("a", "q1", 0, 10)]
    s = ps.m1_stats(runs)
    assert s["runs"] == 3 and s["items"] == 2 and s["by_seed"] == {"0": 2, "1": 1}
    assert s["finish"] == {"length": 1, "stop": 1 + 1}
    assert s["completion_tokens"] == {"mean": 20.0, "median": 20, "min": 10, "max": 30}
    assert "MODEL-TEXT-SENTINEL" not in json.dumps(s)


def test_training_stats_from_v1s_log():
    log = [{"step": 1, "epoch": 1, "loss": 0.3, "seconds": 10.0, "max_memory_gb": 20.0},
           {"step": 2, "epoch": 1, "loss": 0.2, "seconds": 12.0, "max_memory_gb": 25.0},
           {"epoch_done": 1, "validation_loss": 0.15, "validation_tokens": 100, "step": 2},
           {"step": 3, "epoch": 2, "loss": 0.1, "seconds": 14.0, "max_memory_gb": 22.0},
           {"epoch_done": 2, "validation_loss": 0.14, "validation_tokens": 100, "step": 3}]
    s = ps.train_stats(log)
    assert s["steps"] == 3 and s["seconds_per_step_mean"] == 12.0 and s["max_memory_gb"] == 25.0
    assert s["train_loss_mean_by_epoch"] == {"1": 0.25, "2": 0.1}
    assert s["validation_loss_by_epoch"] == {"1": 0.15, "2": 0.14}


def test_ledger_totals_by_line(tmp_path):
    p = tmp_path / "ledger.tsv"
    p.write_text("date\tjob_id\taccount\tline\tgpus\telapsed_s\tgpu_hours\tstate\tretry_of\n"
                 "d\t1\ta\tM1\t2\t1\t1.25\tCOMPLETED\t\n"
                 "d\t2\ta\tB3\t1\t1\t0.5\tFAILED\t\n"
                 "d\t3\ta\tM1\t2\t1\t0.25\tCOMPLETED\t\n")
    assert ps.ledger_totals(p) == {"by_line": {"B3": 0.5, "M1": 1.5}, "total": 2.0, "jobs": 3}
