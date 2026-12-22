"""Research v2's submission gate (research_v2/sol/gate.py): accounts, the job name, up to 8 jobs submitted (Ritik,
Dec 22; 4 from Dec 14: at most 2 running, the QoS's own limit, the rest queued), the account's limits, the budget with every live
job's GPU-hours counted in advance (the 800 and each method's 150), squeue's listing, and each model's chain."""
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE / "research_v2" / "sol"))

import gate  # noqa: E402

ACC = {"class_x": {"account": "class_x", "partition": "public", "qos": "class", "gpu_run_min": 960.0,
                   "max_jobs": 2.0, "max_submit": 10.0, "max_wall_h": 24.0, "max_gpus": 4.0}}
HEADER = ("JOBID        NAME                                     STATE      TRES_PER_JOB                             "
          "TIME_LIMIT     TIME_LEFT      QOS          COMMENT                                 ")


def led(*rows):
    return [{"line": line, "gpu_hours": str(h)} for line, h in rows]


def job(jid, name="v2-gen-m1conf-olmo", state="PENDING", gpus=2, hours=4.0, line="M1"):
    return {"id": jid, "name": name, "state": state, "gpus": gpus, "hours": hours, "line": line}


def ref(line="smoke", gpus=1, hours=1, live=(), ledger=(), account="class_x", accounts=ACC, **kw):
    return gate.refusals(account, line, gpus, hours, list(live), accounts, list(ledger), **kw)


def test_tracked_accounts_are_cse598s_only(tmp_path):
    """Dec 13, 18:58: only the accounts with a recorded basis (CSE 598's); CSE 572's and 579's aren't confirmed."""
    acc = gate.load_accounts()
    assert set(acc) == {"class_cse59888883fall2026", "class_cse598fall2026"}
    assert all(a["max_jobs"] == 2 and a["max_submit"] == 10 and a["gpu_run_min"] == 960 and a["max_gpus"] == 4
               for a in acc.values())
    sq = tmp_path / "squeue.txt"
    sq.write_text(HEADER + "\n")
    base = ["--line", "smoke", "--gpus", "1", "--hours", "0.5", "--squeue", str(sq)]
    assert gate.main(["--account", "class_cse59888883fall2026", "--name", "v2-smoke-olmo", *base]) == 0
    assert gate.main(["--account", "grp_hdavulcu", "--name", "v2-smoke-olmo", *base]) == 1
    assert gate.main(["--account", "class_cse59888883fall2026", "--name", "trackA-feeder", *base]) == 1
    for other in ("class_cse57268549fall2026", "class_cse579spring2026"):
        assert gate.main(["--account", other, "--name", "v2-smoke-olmo", *base]) == 1


def test_lab_account_is_never_used_even_if_listed():
    acc = dict(ACC, grp_hdavulcu=dict(ACC["class_x"], account="grp_hdavulcu"))
    assert any("never used" in w for w in ref(account="grp_hdavulcu", accounts=acc))
    assert any("never used" in w for w in ref(account="grp_davalcu", accounts=acc))


def test_a_listed_account_within_every_limit_passes():
    assert ref(gpus=1, hours=2) == []


def test_up_to_eight_jobs_submitted_and_the_rest_wait_for_the_qos():
    """Ritik, Dec 22 (question 28; 4 from Dec 14): at most 8 submitted (running + pending), so short chunks can be
    chained; the QoS itself runs at most 2 and holds the rest."""
    seven = [job(1, "v2-a", "RUNNING", line="E1"), job(2, "v2-b", "RUNNING", line="E1")] + \
        [job(i, f"v2-{i}", line="E1") for i in range(3, 8)]
    assert ref(live=seven) == []                                        # an eighth, queued behind two running
    eight = seven + [job(8, "v2-h", line="E1")]
    assert any("past the 8 places" in w for w in ref(live=eight))
    small = {"class_x": dict(ACC["class_x"], max_submit=7.0)}
    assert any("max_submit" in w for w in ref(live=seven, accounts=small))


def test_a_job_queued_behind_running_ones_may_pass_the_running_cap_but_never_alone():
    # two running 2 GPUs x 4 h hold the QoS's 960 running GPU-minutes: a third waits in the queue, as it should
    running = [job(1, "v2-a", "RUNNING", line="E1"), job(2, "v2-b", "RUNNING", line="E1")]
    assert ref(gpus=2, hours=4, live=running) == []
    assert any("never start" in w for w in ref(gpus=4, hours=5))       # 1,200 GPU-minutes alone > 960
    assert ref(gpus=4, hours=4) == []                                   # 960, the cap
    assert any("doesn't start" in w for w in ref(name="bench"))
    assert any("max wall" in w for w in ref(hours=30))
    assert any("max (4)" in w for w in ref(gpus=8))


def test_every_live_jobs_gpu_hours_count_against_the_800_and_its_lines_150_in_advance():
    assert any("over 800" in w for w in ref("E1", 1, 4, ledger=led(("B", 797))))                # 801
    assert any("over 800" in w for w in ref("E1", 1, 4, live=[job(1, line="B")], ledger=led(("B", 789))))   # 801
    assert ref("E1", 1, 4, live=[job(1, line="B")], ledger=led(("B", 787))) == []           # 787 + 8 + 4 = 799
    assert any("M2 would reach" in w for w in ref("M2", 1, 4, ledger=led(("M2", 148))))
    assert ref("M2", 1, 4, ledger=led(("M2", 148)), verdict_done=True) == []
    assert ref("E1", 1, 4, ledger=led(("M2", 148))) == []                                    # other lines don't count
    # queued and running jobs on the line count before they end: 130 + 8 + 8 + 8 = 154 > 150
    live = [job(1, state="RUNNING"), job(2)]
    assert any("M1 would reach 154.0" in w for w in ref("M1", 2, 4, live=live, ledger=led(("M1", 130))))
    assert ref("M1", 2, 4, live=[job(1, line="M3a")], ledger=led(("M1", 130))) == []        # 138
    # a live job with no line recorded counts against every line
    assert any("M1 would reach" in w for w in ref("M1", 2, 4, live=[job(1, line=None), job(2, line=None)],
                                                    ledger=led(("M1", 130))))


def test_each_models_next_job_is_chained_after_its_newest_live_one():
    live = [job(4033879, state="RUNNING"), job(4033901), job(4033902, "v2-gen-m1conf-qwen3-8b")]
    chain = [w for w in ref("M1", 2, 4, live=live, name="v2-gen-m1conf-olmo") if "chain" in w]
    assert chain and "afterany:4033901" in chain[0]                    # not chained: refused, naming the job
    assert any("chain" in w for w in ref("M1", 2, 4, live=live, name="v2-gen-m1conf-olmo", after=4033879))
    assert ref("M1", 2, 4, live=live, name="v2-gen-m1conf-olmo", after=4033901) == []
    assert ref("M1", 2, 4, live=live[:1], name="v2-gen-m1conf-qwen3-8b") == []      # no live job of its name


def test_squeue_listing_gives_each_live_jobs_gpus_time_limit_and_line():
    text = "\n".join([
        HEADER,
        "4033879      v2-gen-m1conf-olmo                       RUNNING    gres/gpu:a100:2                          "
        "4:00:00        3:10:00        class        line=M1                                 ",
        "4033880      v2-gen-m1conf-qwen3-8b                   PENDING    gres/gpu:a100:2                          "
        "4:00:00        4:00:00        class        line=M1                                 ",
        "4033881      v2-bench-x                               PENDING    gres/gpu:1                               "
        "45:00          45:00          class        (null)                                  ",
        "4033882      trackA-feeder                            PENDING    N/A                                      "
        "1-00:00:00     1-00:00:00     class                                                ",
    ]) + "\n"
    jobs = gate.parse_squeue(text)
    assert [(j["id"], j["state"], j["gpus"], j["hours"], j["line"]) for j in jobs] == [
        (4033879, "RUNNING", 2, 4.0, "M1"), (4033880, "PENDING", 2, 4.0, "M1"), (4033881, "PENDING", 1, 0.75, None),
        (4033882, "PENDING", 0, 24.0, None)]
    # every live job at its full time limit (the ledger has only ended jobs), the unlabelled one on every line:
    # 130 + 8 + 8 + 0.75 + 0 + 8 = 154.75
    assert any("M1 would reach 154.8" in w for w in ref("M1", 2, 4, live=jobs, ledger=led(("M1", 130))))


def test_squeue_listing_without_its_header_or_with_an_unknown_time_is_refused():
    with pytest.raises(ValueError, match="header"):
        gate.parse_squeue("")                                          # ssh failed: nothing read, nothing assumed
    with pytest.raises(ValueError, match="time"):
        gate.parse_squeue(HEADER + "\n1  v2-a  PENDING  gres/gpu:1  UNLIMITED  UNLIMITED  class  line=M1\n")


def test_the_cli_reads_squeue_and_the_chain(tmp_path, capsys):
    sq = tmp_path / "squeue.txt"
    sq.write_text(HEADER + "\n4033879  v2-gen-m1conf-olmo  RUNNING  gres/gpu:a100:2  4:00:00  3:00:00  class  line=M1\n")
    base = ["--account", "class_cse59888883fall2026", "--name", "v2-gen-m1conf-olmo", "--line", "M1", "--gpus", "2",
            "--hours", "4", "--squeue", str(sq)]
    assert gate.main(base) == 1 and "afterany:4033879" in capsys.readouterr().err
    assert gate.main(base + ["--after", "4033879"]) == 0
    out = capsys.readouterr().out
    assert "--comment=line=M1" in out and "--dependency=afterany:4033879,singleton" in out


def test_a_job_gated_on_the_last_one_passing_is_chained_afterok(tmp_path, capsys):
    # B3's full run starts only after a dry run whose own check passed (Ritik, Dec 14, 14:15): --ok prints afterok, so
    # a failed dry run leaves the full run pending, never started. --ok means nothing without --after: refused.
    sq = tmp_path / "squeue.txt"
    sq.write_text(HEADER + "\n4108707  v2-gen-b3p2dry-qwen3-8b  PENDING  gres/gpu:a100:1  0:30:00  0:30:00  class  line=B3\n")
    base = ["--account", "class_cse59888883fall2026", "--name", "v2-gen-b3p2-qwen3-8b", "--line", "B3", "--gpus", "1",
            "--hours", "3", "--squeue", str(sq)]
    assert gate.main(base + ["--after", "4108707", "--ok"]) == 0
    out = capsys.readouterr().out
    assert "--dependency=afterok:4108707,singleton" in out and "afterany" not in out
    assert gate.main(base + ["--ok"]) == 1 and "--ok" in capsys.readouterr().err


OTHER_QOS = [                                  # Dec 15: another project's jobs, on the lab account under QoS public
    "4204645  molt-data  RUNNING  N/A  8:00:00  7:49:59  public  (null)",
    "4204840  molt-pretrain  PENDING  gres/gpu:a100:1  1:30:00  1:30:00  public  (null)",
]


def v2_rows(n):
    return [f"42051{i:02d}  v2-gen-x{i}-olmo  PENDING  gres/gpu:a100:1  1:00:00  1:00:00  class  line=Bval"
            for i in range(n)]


def test_jobs_under_another_qos_dont_count_against_research_v2s_class_limits(tmp_path, capsys):
    """Dec 15: two jobs of another project (the lab account, QoS public) held 2 of research v2's 4 places. The class
    QoS's limits are its own (2 running, 10 submitted, 960 running GPU-minutes), so only jobs under the QoS of
    accounts.conf's accounts count: the cap, the account's limits and the budget (Ritik, Dec 15)."""
    sq = tmp_path / "squeue.txt"
    base = ["--account", "class_cse59888883fall2026", "--name", "v2-gen-fdryb3-qwen3-8b", "--line", "Bval",
            "--gpus", "1", "--hours", "1", "--squeue", str(sq)]
    sq.write_text("\n".join([HEADER, *OTHER_QOS, *v2_rows(2)]) + "\n")
    assert gate.main(base) == 0
    out = capsys.readouterr().out
    assert "Live: 2 (0 running)" in out and "not counted: 2 not research v2's (molt-data, molt-pretrain)" in out
    sq.write_text("\n".join([HEADER, *OTHER_QOS, *v2_rows(8)]) + "\n")
    assert gate.main(base) == 1 and "past the 8 places" in capsys.readouterr().err


def test_another_qos_jobs_hours_dont_count_against_the_budget(tmp_path):
    jobs = gate.parse_squeue("\n".join([HEADER, "9  big  PENDING  gres/gpu:a100:4  7-00:00:00  7-00:00:00  public  (null)"]))
    assert jobs[0]["qos"] == "public"
    live, other = gate.split_counted(jobs, gate.load_accounts())
    assert live == [] and [j["name"] for j in other] == ["big"]


CLASS_NOT_V2 = ([f"43541{i:02d}  molt-transplant  PENDING  gres/gpu:a100:1  4:00:00  4:00:00  class  (null)"
                 for i in range(16)]
                + [f"43542{i:02d}  molt-probe  PENDING  gres/gpu:a100:1  30:00  30:00  class  (null)" for i in range(6)])


def test_only_research_v2s_own_jobs_count_other_class_jobs_are_named(tmp_path, capsys):
    """Dec 16: another project's 22 jobs under the class QoS (on class_cse598fall2026) filled every place and the
    max-submit count, so no v2 job could go in. Ritik, Dec 16: count only v2's jobs. The 4 places, the account's
    limits and the budget count only v2- jobs; any other job is named in the output, not counted. Slurm's own limits
    still decide what runs."""
    sq = tmp_path / "squeue.txt"
    base = ["--account", "class_cse59888883fall2026", "--name", "v2-gen-fvalm5u-olmo", "--line", "M5",
            "--gpus", "2", "--hours", "3.75", "--squeue", str(sq)]
    sq.write_text("\n".join([HEADER, *CLASS_NOT_V2, *OTHER_QOS, *v2_rows(2)]) + "\n")
    assert gate.main(base) == 0
    out = capsys.readouterr().out
    assert "Live: 2 (0 running), 2 GPU-hours requested" in out
    assert "not counted: 24 not research v2's (molt-transplant x16, molt-probe x6, molt-data, molt-pretrain)" in out
    sq.write_text("\n".join([HEADER, *CLASS_NOT_V2, *v2_rows(8)]) + "\n")
    assert gate.main(base) == 1 and "past the 8 places" in capsys.readouterr().err


def test_a_class_job_that_isnt_v2s_doesnt_count_against_the_budget():
    jobs = gate.parse_squeue("\n".join([HEADER, "9  big  PENDING  gres/gpu:a100:4  7-00:00:00  7-00:00:00  class  (null)",
                                        "8  v2-gen-a-olmo  PENDING  gres/gpu:a100:2  2:00:00  2:00:00  class  line=M5"]))
    live, other = gate.split_counted(jobs, gate.load_accounts())
    assert [j["name"] for j in live] == ["v2-gen-a-olmo"] and [j["name"] for j in other] == ["big"]


def test_a_listing_without_the_qos_column_is_refused():
    old = HEADER.replace("QOS          ", "")
    with pytest.raises(ValueError, match="header"):
        gate.parse_squeue(old + "\n")


def test_m5s_line_is_capped_at_150_before_its_verdict_like_the_methods():
    """F's amendment 3 (Dec 15): M5, role demotion, has a line of its own, capped like M1-M4."""
    assert any("M5 would reach 152.0" in w for w in ref("M5", 1, 4, ledger=led(("M5", 148))))
    assert ref("M5", 1, 4, ledger=led(("M5", 148)), verdict_done=True) == []
    assert ref("M1", 1, 4, ledger=led(("M5", 148))) == []
