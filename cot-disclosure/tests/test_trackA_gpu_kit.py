"""The Sol GPU kit (finetune/gpu/): the smoke run on a tiny random Olmo 3 model on CPU, the offline
snapshot check against d97e442, and the account guards in the Sol scripts. No GPU, no network."""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
SOL = CODE / "finetune" / "gpu" / "sol"
ACCOUNT = "class_cse59888883fall2026"
RITIK = "ragarw68"            # Ritik's Sol user: accounts.conf is his (there is no accounts.d/ragarw68.conf)

from finetune.gpu import kit  # noqa: E402
from _tiny_olmo import tiny_model_dir  # noqa: E402



def test_smoke_on_a_tiny_model(tmp_path):
    from finetune.gpu import smoke
    d = tiny_model_dir(tmp_path)
    res = smoke.main(["--model", str(d), "--device", "cpu", "--dtype", "fp32", "--new-tokens", "4",
                      "--out", str(tmp_path / "out")])
    saved = json.loads((tmp_path / "out" / "smoke" / "smoke.json").read_text())
    assert saved["generated_tokens"] == 4 and saved["prompt"].endswith("<|im_start|>assistant\n<think>")
    assert saved["template_renders_same"] is True                 # the snapshot's template = ours, no tool turn
    assert saved["snapshot_commit"] == "local:tiny-olmo3" and saved["snapshot_is_d97e442"] is False
    c = saved["config"]
    assert (c["num_hidden_layers"], c["num_key_value_heads"], c["sliding_window"]) == (4, 4, 8)
    assert c["layer_types"] == {"full_attention": 1, "sliding_attention": 3} and c["full_attention_layers"] == [3]
    assert c["tie_word_embeddings"] is False and saved["versions"]["torch"] == res["versions"]["torch"]


def test_smoke_dry_run_loads_nothing(tmp_path, capsys):
    from finetune.gpu import smoke
    d = tiny_model_dir(tmp_path)
    assert smoke.main(["--model", str(d), "--device", "cpu", "--dry-run"]) is None
    assert "memory: needs" in capsys.readouterr().out
    assert not (tmp_path / "out").exists()


def test_memory_check_refuses(monkeypatch):
    torch = pytest.importorskip("torch")
    monkeypatch.setattr(kit, "free_bytes", lambda device: 10 * kit.GiB)
    with pytest.raises(SystemExit, match="refusing to start"):
        kit.check_memory(torch.device("cpu"), 15 * kit.GiB, "Olmo 3 7B Think in bf16")
    assert kit.check_memory(torch.device("cpu"), 2 * kit.GiB, "x") == (2 * kit.GiB, 10 * kit.GiB)


# ---------------------------------------------------------------- snapshot against d97e442
def fake_cache(tmp_path, rev, overrides=None):
    """A Hugging Face cache layout: snapshots/<rev>/<file> -> ../../blobs/<hash>."""
    ref = json.loads(kit.REV_FILES.read_text())["files"]
    root = tmp_path / "models--allenai--Olmo-3-7B-Think"
    snap, blobs = root / "snapshots" / rev, root / "blobs"
    snap.mkdir(parents=True)
    blobs.mkdir(exist_ok=True)
    for name, h in {**ref, **(overrides or {})}.items():
        (blobs / h).write_text("x")
        (snap / name).symlink_to(Path("..") / ".." / "blobs" / h)
    return snap


def test_snapshot_files_match_d97e442(tmp_path):
    snap = fake_cache(tmp_path, kit.TEMPLATE_REV)
    path, commit = kit.snapshot(str(snap))
    s = kit.describe_snapshot(path, commit)
    assert commit == kit.TEMPLATE_REV and s["snapshot_is_d97e442"] and s["files_vs_d97e442"]["same"]
    assert "matches d97e442" in kit.snapshot_line(s)


def test_snapshot_other_revision_same_weights(tmp_path):
    snap = fake_cache(tmp_path, "7c991fde2671813ab41745054310f60a610b0fac", {"config.json": "0" * 40})
    s = kit.describe_snapshot(*kit.snapshot(str(snap)))
    r = s["files_vs_d97e442"]
    assert not s["snapshot_is_d97e442"] and not r["same"] and r["weights_same"] and r["differ"] == ["config.json"]
    assert "weights equal" in kit.snapshot_line(s)


def test_snapshot_different_weights(tmp_path):
    snap = fake_cache(tmp_path, "64dab40", {"model-00002-of-00003.safetensors": "f" * 64})
    r = kit.files_vs_template_rev(snap)
    assert not r["weights_same"] and r["differ"] == ["model-00002-of-00003.safetensors"]


def test_regular_files_are_hashed_once(tmp_path, monkeypatch):
    """Sol's snapshot holds regular files, not cache links: they are hashed (sha256 for the weights,
    the git blob id for the rest) and the result is kept, keyed by path, size and mtime."""
    snap = tmp_path / "snapshots" / kit.TEMPLATE_REV
    snap.mkdir(parents=True)
    (snap / "config.json").write_text('{"x": 1}\n')
    (snap / "model-00001-of-00001.safetensors").write_bytes(b"\x00weights" * 1000)
    blob = subprocess.run(["git", "hash-object", str(snap / "config.json")], capture_output=True, text=True).stdout.strip()
    assert kit.git_blob_id(snap / "config.json") == blob
    ref = {"revision": kit.TEMPLATE_REV, "revisions_with_these_weights": [kit.TEMPLATE_REV],
           "files": {"config.json": blob, "model-00001-of-00001.safetensors": kit.sha256(snap / "model-00001-of-00001.safetensors")}}
    cache = tmp_path / "file_hashes.json"
    r = kit.files_vs_template_rev(snap, ref, cache)
    assert r["same"] and r["weights_same"] and sorted(r["hashed_regular_files"]) == sorted(ref["files"])
    monkeypatch.setattr(kit, "sha256", lambda p: pytest.fail("hashed again"))
    assert kit.files_vs_template_rev(snap, ref, cache)["weights_same"]                     # from the cache
    monkeypatch.undo()
    (snap / "model-00001-of-00001.safetensors").write_bytes(b"\x01other" * 1000)
    r = kit.files_vs_template_rev(snap, ref, cache)
    assert not r["weights_same"] and r["differ"] == ["model-00001-of-00001.safetensors"]
    assert "weights DIFFER" in kit.snapshot_line({"snapshot_commit": kit.TEMPLATE_REV, "snapshot_is_d97e442": True,
                                                  "files_vs_d97e442": r})


def test_reference_lists_the_weights():
    ref = json.loads(kit.REV_FILES.read_text())
    assert ref["revision"] == kit.TEMPLATE_REV
    weights = [n for n in ref["files"] if n.endswith(".safetensors")]
    assert len(weights) == 3 and all(re.fullmatch(r"[0-9a-f]{64}", ref["files"][n]) for n in weights)
    assert kit.TEMPLATE_REV in ref["revisions_with_these_weights"]


# ---------------------------------------------------------------- inputs
def test_inputs_manifest_matches_the_committed_files():
    manifest = json.loads(kit.INPUTS.read_text())
    assert set(manifest) == set(kit.NEEDED)
    for step in kit.NEEDED:
        assert [r["path"] for r in manifest[step]] == kit.NEEDED[step]
        if all((CODE / f).exists() for f in kit.NEEDED[step]):   # produced inputs are gitignored: not in a fresh clone
            kit.check_inputs(step)                           # the same bytes as on the Mac that wrote the manifest


def test_check_inputs_catches_a_changed_file(tmp_path, monkeypatch):
    bad = tmp_path / "inputs.json"
    bad.write_text(json.dumps({"step8": [{"path": "configs/canary/olmo3-7b-think.json", "bytes": 1,
                                          "sha256": "0" * 64}]}))
    monkeypatch.setattr(kit, "INPUTS", bad)
    with pytest.raises(SystemExit, match="different bytes"):
        kit.check_inputs("step8")


# ---------------------------------------------------------------- Sol scripts: the course account only
def sbatch_options(path):
    return [line.split(None, 1)[1].strip() for line in path.read_text().splitlines() if line.startswith("#SBATCH")]


def minutes(t):
    days, _, hms = t.rpartition("-")
    h, m, s = (int(x) for x in hms.split(":"))
    return int(days or 0) * 1440 + h * 60 + m + s / 60


@pytest.mark.parametrize("script", sorted(SOL.glob("*.sbatch")), ids=lambda p: p.name)
def test_every_job_script_uses_the_course_account_within_limits(script):
    opts = sbatch_options(script)
    accounts = [o for o in opts if o.startswith(("-A", "--account"))]
    assert accounts == [f"-A {ACCOUNT}"]
    qos = next(o.split()[1] for o in opts if o.startswith("-q "))
    part = next(o.split()[1] for o in opts if o.startswith("-p "))
    t = minutes(next(o.split()[1] for o in opts if o.startswith("-t ")))
    listed = [line.split()[1:3] for line in (SOL / "accounts.conf").read_text().splitlines()
              if line.strip() and not line.startswith("#")]
    assert [part, qos] in listed                               # Oct 28: the course account has only public/class
    assert qos == "class" and t <= 16 * 60                     # class QoS: <= 4 GPUs, 32 cores, 320 GB; we cap at 16 h
    assert int(next(o.split()[1] for o in opts if o.startswith("-c "))) <= 32
    assert int(next(o.split("=")[1].rstrip("G") for o in opts if o.startswith("--mem="))) <= 320
    gpus = [o for o in opts if o.startswith("-G ")]
    n = int(gpus[0].split(":")[1]) if gpus else 0               # Nov 3: A39 runs on 4 GPUs (the class QoS allows 4 a job)
    assert all(g.startswith("-G a100:") for g in gpus) and n in (0, 1, 4) and n * t <= 960   # the 960 running GPU-minutes
    assert n <= 1 or "-N 1" in opts                           # Nov 3: one vLLM server over the GPUs needs them on one node
    assert "run.sh" in script.read_text() or "setup_env.sh" in script.read_text() or "setup_vllm.sh" in script.read_text()
    if "run.sh" in script.read_text():                         # Oct 29: step9 and step10 dropped set A's --items-from
        call = f'run.sh {script.stem.removesuffix("_1gpu")} "$@"'                                     # a39_1gpu runs a39
        if script.name in ("a39_1gpu.sbatch", "c27.sbatch"):  # Nov 4: run.sh as its child, the warning passed on (460114); c27 the same (Nov 26)
            assert f"/{call} &" in script.read_text() and script.read_text().rstrip().endswith('exit "$rc"')
        else:
            assert script.read_text().rstrip().endswith(call)


def fake_sbatch(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    log = tmp_path / "sbatch_args"
    (bin_dir / "sbatch").write_text(f'#!/bin/bash\necho "$@" > {log}\necho "Submitted batch job 1"\n')
    (bin_dir / "sbatch").chmod(0o755)
    env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "TRACKA_SLURM_LOGS": str(tmp_path / "logs"),
           "SBATCH_ACCOUNT": "grp_hdavulcu", "USER": RITIK}
    return env, log


def submit(env, *args, script=SOL / "submit.sh"):
    return subprocess.run(["bash", str(script), *args], env=env, capture_output=True, text=True)


def test_submit_uses_the_course_account(tmp_path):
    env, log = fake_sbatch(tmp_path)
    r = submit(env, "smoke")
    assert r.returncode == 0, r.stderr
    args = log.read_text().split()
    assert args[:2] == ["-A", ACCOUNT] and args[-1].endswith("smoke.sbatch")   # beats SBATCH_ACCOUNT in the env


@pytest.mark.parametrize("extra", [["-A", "grp_hdavulcu"], ["-Agrp_hdavulcu"], ["--account=grp_hdavulcu"],
                                   ["--account", ACCOUNT]])
def test_submit_refuses_an_account_on_the_command_line(tmp_path, extra):
    env, log = fake_sbatch(tmp_path)
    r = submit(env, "smoke", *extra)
    assert r.returncode == 1 and "refusing" in r.stderr and not log.exists()


def test_submit_refuses_a_script_with_another_account(tmp_path):
    env, log = fake_sbatch(tmp_path)
    sol = tmp_path / "repo" / "cot-disclosure" / "finetune" / "gpu" / "sol"
    sol.mkdir(parents=True)
    for f in ("submit.sh", "guard.sh", "accounts.conf"):
        shutil.copy(SOL / f, sol / f)
    (sol / "lab.sbatch").write_text((SOL / "smoke.sbatch").read_text().replace(ACCOUNT, "grp_hdavulcu"))
    r = submit(env, "lab", script=sol / "submit.sh")
    assert r.returncode == 1 and "must set exactly" in r.stderr and not log.exists()


@pytest.mark.parametrize("pair", [("lightwork", "public"), ("public", "debug"), ("public", "public")])
def test_submit_refuses_a_qos_the_account_does_not_list(tmp_path, pair):
    """Oct 28: setup_vllm asked for -p lightwork -q public; sbatch said "Invalid qos specification" after
    submit.sh printed "limits not checked". Now refused before sbatch, with the reason."""
    env, log = fake_sbatch(tmp_path)
    sol = tmp_path / "repo" / "cot-disclosure" / "finetune" / "gpu" / "sol"
    sol.mkdir(parents=True)
    for f in ("submit.sh", "guard.sh", "accounts.conf"):
        shutil.copy(SOL / f, sol / f)
    text = (SOL / "setup_vllm.sbatch").read_text().replace("-p public\n#SBATCH -q class", f"-p {pair[0]}\n#SBATCH -q {pair[1]}")
    (sol / "lab.sbatch").write_text(text)
    r = submit(env, "lab", script=sol / "submit.sh")
    assert r.returncode == 1 and not log.exists(), r.stdout + r.stderr
    assert f"partition '{pair[0]}' and QoS '{pair[1]}'" in r.stderr and "listed: -p public -q class" in r.stderr
    assert "limits not checked" not in r.stdout + r.stderr
    for extra in (["-q", "public"], ["--qos=debug"], ["-p", "lightwork"], ["--partition=public"]):
        r = submit(env, "setup_vllm", *extra)
        assert r.returncode == 1 and "from the job script" in r.stderr and not log.exists()


def test_a_job_without_a_gpu_runs_in_the_class_qos(tmp_path):
    env, log = fake_sbatch(tmp_path)
    for job in ("setup_vllm", "setup_env"):
        r = submit(env, job)
        assert r.returncode == 0 and "Submitted batch job 1" in r.stdout, r.stderr
        assert "x 0 GPU = 0 GPU-minutes" in r.stdout or "squeue not found" in r.stdout
        assert sbatch_args(log)[:2] == ["-A", ACCOUNT] and "-q" not in sbatch_args(log)


def fake_queue(tmp_path, env, lines):
    """A fake squeue printing these lines (id state time-left time-limit gres end-time)."""
    (tmp_path / "bin" / "squeue").write_text("#!/bin/bash\ncat <<'EOF'\n" + "".join(x + "\n" for x in lines) + "EOF\n")
    (tmp_path / "bin" / "squeue").chmod(0o755)
    return env


def sbatch_args(log):
    return log.read_text().split()


def test_the_estimate_sets_the_limit_and_job_arguments_pass_through(tmp_path):
    env, log = fake_sbatch(tmp_path)
    r = submit(fake_queue(tmp_path, env, []), "step9", "--estimate", "3", "--", "--followup")
    assert r.returncode == 0, r.stderr
    args = sbatch_args(log)
    assert args[:4] == ["-A", ACCOUNT, "-t", "4:00:00"] and args[-2].endswith("step9.sbatch") and args[-1] == "--followup"
    assert "QoS check: this job 4:00:00 x 1 GPU = 240 GPU-minutes" in r.stdout
    submit(env, "step9", "--estimate", "6")
    assert sbatch_args(log)[3] == "8:00:00"                    # 6 h x 1.3 = 7.8 h -> 8:00
    submit(env, "step9")
    assert sbatch_args(log)[3] == "2:00:00"                    # the script's own -t


def test_a_job_over_the_gpu_minute_limit_is_refused(tmp_path):
    env, log = fake_sbatch(tmp_path)
    r = submit(env, "step9", "--estimate", "13")               # 13 x 1.3 = 16.9 h -> 17:00 = 1,020 GPU-minutes
    assert r.returncode == 1 and "DenyOnLimit" in r.stderr and "1020 GPU-minutes" in r.stderr and not log.exists()


def test_running_jobs_count_their_gpus_and_pending_ones_are_listed(tmp_path):
    """Nov 3: the 960 GPU-minutes cap the running jobs' remaining time x GPUs (Slurm counts no pending job), and a job
    without a GPU (a download) counts 0. Before, it counted as 1 GPU and pending jobs were added in, so a wave of
    1-GPU parts warned falsely."""
    env, log = fake_sbatch(tmp_path)
    fake_queue(tmp_path, env, ["101 RUNNING 5:00:00 8:00:00 gres/gpu:a100:1 2026-10-29T18:00:00"])
    r = submit(env, "step9", "--estimate", "6")                # 300 left + 480 = 780 of 960
    assert r.returncode == 0 and "total 780 of 960" in r.stdout and "WARNING" not in r.stdout
    fake_queue(tmp_path, env, ["101 RUNNING 7:00:00 8:00:00 gres/gpu:a100:1 2026-10-29T18:00:00",
                               "102 RUNNING 6:00:00 8:00:00 gres/gpu:a100:1 2026-10-29T17:00:00"])
    r = submit(env, "step9", "--estimate", "6")                # 420 + 360 + 480 = 1,260
    assert r.returncode == 0 and "180 of 960 GPU-minutes free now" in r.stdout and "7 of 10 places left" in r.stdout
    assert "over the 960 GPU-minute limit by 300" in r.stdout and "about 150 min" in r.stdout
    assert "slot" not in r.stdout, r.stdout                    # Nov 4: two running jobs isn't what binds
    fake_queue(tmp_path, env, ["101 RUNNING 7:00:00 8:00:00 gres/gpu:a100:1 2026-10-29T18:00:00",
                               "102 RUNNING 1:00:00 2:00:00 N/A 2026-10-29T12:00:00 trackB-get-b20"]
               + [f"{i} PENDING 0:00 3:00:00 gres/gpu:a100:1 N/A trackA-a39-1gpu" for i in range(110, 117)])
    r = submit(env, "step9", "--estimate", "6")                # 420 + 0 (no GPU) + 480 = 900; the pending not added
    assert r.returncode == 0 and "total 900 of 960" in r.stdout and "WARNING" not in r.stdout, r.stdout
    assert "pending 7 (1260 requested" in r.stdout and "0 of 10 places left after this one (2 running, 7 pending)" in r.stdout
    fake_queue(tmp_path, env, [f"{i} PENDING 0:00 1:00:00 N/A N/A" for i in range(10)])
    r = submit(env, "step9")
    assert r.returncode == 1 and "more than 10 jobs" in r.stdout


def test_seven_running_jobs_the_limit_is_gpu_minutes_and_places_not_two_slots(tmp_path):
    """Nov 3, late evening (Ritik's squeue): 7 one-GPU A39 parts ran at once and the two pending ones showed
    MaxGRESRunMinsPerUser, so MaxJobsPU 2 doesn't bind; the 960 running GPU-minutes and the 10 submitted do. The message
    says those two, and that a pending job that fits may start first; "both slots are taken" was wrong."""
    env, log = fake_sbatch(tmp_path)
    left = ["1:44:41", "1:44:41", "1:54:14", "1:54:14", "1:54:14", "2:53:16", "2:55:51"]
    fake_queue(tmp_path, env, [f"42{i} RUNNING {t} 3:00:00 gres/gpu:a100:1 2026-11-04T03:00:00 trackA-a39-1gpu"
                               for i, t in enumerate(left)]
               + ["428330 PENDING 0:00 3:00:00 gres/gpu:a100:1 N/A trackA-a39-1gpu",
                  "428332 PENDING 0:00 3:00:00 gres/gpu:a100:1 N/A trackA-a39-1gpu"])
    r = submit(env, "b20", "--model", "granite-4.2-8b", "--", "--smoke")   # 1 h -> 1:30, 90 GPU-minutes
    assert r.returncode == 0 and "running 7 (901 GPU-minutes left)" in r.stdout and "total 991 of 960" in r.stdout, r.stdout
    assert "59 of 960 GPU-minutes free now" in r.stdout and "this job needs 90" in r.stdout
    assert "0 of 10 places left after this one (7 running, 2 pending)" in r.stdout
    assert "over the 960 GPU-minute limit by 31" in r.stdout and "about 5 min" in r.stdout
    assert "a pending job that fits may start first" in r.stdout and "slot" not in r.stdout
    rows = [line.split() for line in (SOL / "accounts.conf").read_text().splitlines()
            if line.strip() and not line.startswith("#")]
    assert rows[0][4] == rows[0][5] == "10"                    # max_jobs: the 10 submitted binds, not 2


def test_check_only_submits_nothing_and_every_job_mails_its_owner_on_failure(tmp_path):
    """Nov 4: the feeder (tools/sol_feeder.py) asks `submit.sh --check` before each line: every check runs, nothing is
    submitted. Every job mails on failure (--mail-type=FAIL) to $USER@asu.edu, or $TRACKA_MAIL; "none" turns it off.
    It's on the sbatch line, so no job script and no tracked file holds an address."""
    env, log = fake_sbatch(tmp_path)
    fake_queue(tmp_path, env, ["101 RUNNING 1:00:00 2:00:00 gres/gpu:a100:1 2026-11-04T03:00:00 trackA-a39-1gpu"])
    r = submit(env, "a39_1gpu", "--check", "--estimate", "1", "--", "base", "e2", "3/16")
    assert r.returncode == 0 and "check only: nothing submitted" in r.stdout and not log.exists(), r.stdout + r.stderr
    assert "limits: 900 of 960 GPU-minutes free now (this job needs 90); 8 of 10 places left" in r.stdout
    r = submit(env, "a39_1gpu", "--estimate", "1", "--", "base", "e2", "3/16")
    args = sbatch_args(log)
    assert r.returncode == 0 and args[:4] == ["-A", ACCOUNT, "-t", "1:30:00"] and args[-3:] == ["base", "e2", "3/16"]
    assert "--mail-type=FAIL" in args and f"--mail-user={RITIK}@asu.edu" in args
    submit({**env, "TRACKA_MAIL": "someone@example.org"}, "a39_1gpu", "--estimate", "1", "--", "base", "e2", "3/16")
    assert "--mail-user=someone@example.org" in sbatch_args(log)
    submit({**env, "TRACKA_MAIL": "none"}, "a39_1gpu", "--estimate", "1", "--", "base", "e2", "3/16")
    assert not any(a.startswith("--mail") for a in sbatch_args(log))


def test_a_job_asking_gpus_per_job_counts_them_from_its_requested_tres(tmp_path):
    """Nov 3: squeue's %b is the GPUs asked per node; a job asking them per job (-G, as every script here does) may
    show N/A there, so its ReqTRES (scontrol) gives the count: A39's 4-GPU job counts 4, a download 0."""
    env, log = fake_sbatch(tmp_path)
    fake_queue(tmp_path, env, ["103 RUNNING 1:00:00 2:00:00 N/A 2026-11-03T18:00:00 trackA-a39",
                               "104 RUNNING 0:30:00 2:00:00 N/A 2026-11-03T17:30:00 trackB-get-b20"])
    (tmp_path / "bin" / "scontrol").write_text(
        '#!/bin/bash\ncase "$*" in\n'
        '  *103*) echo "JobId=103 JobName=trackA-a39 ReqTRES=cpu=32,mem=192G,node=1,billing=32,gres/gpu=4 '
        'TresPerJob=gres/gpu:a100:4" ;;\n'
        '  *104*) echo "JobId=104 JobName=trackB-get-b20 ReqTRES=cpu=4,mem=16G,node=1,billing=4" ;;\nesac\n')
    (tmp_path / "bin" / "scontrol").chmod(0o755)
    r = submit(env, "step9", "--estimate", "1")                # 60 x 4 + 30 x 0 + 90 (1:30) = 330
    assert r.returncode == 0 and "running 2 (240 GPU-minutes left)" in r.stdout and "total 330 of 960" in r.stdout, r.stdout


def fake_queue_and_jobs(tmp_path, env, lines):
    """A fake squeue: with -j ID it prints that job's "STATE NAME" from these lines (id state left limit gres end name);
    otherwise every line."""
    (tmp_path / "queue.txt").write_text("".join(x + "\n" for x in lines))
    (tmp_path / "bin" / "squeue").write_text(
        "#!/bin/bash\nwhile [ $# -gt 0 ]; do [ \"$1\" = -j ] && { awk -v id=\"$2\" '$1 == id {print $2, $7}' "
        + str(tmp_path / "queue.txt") + "; exit 0; }; shift; done\ncat " + str(tmp_path / "queue.txt") + "\n")
    (tmp_path / "bin" / "squeue").chmod(0o755)
    return env


def test_a_second_download_waits_for_the_first(tmp_path):
    """Nov 3: three B20 downloads ran at once. A download (get_*) while another is running or pending is refused unless it
    waits for it (afterany), so downloads run one at a time, each holding one of the 10 places (Nov 4: two running jobs
    isn't a limit). Other jobs aren't affected."""
    env, log = fake_sbatch(tmp_path)
    fake_queue_and_jobs(tmp_path, env, ["201 RUNNING 1:00:00 2:00:00 N/A 2026-11-03T16:00:00 trackB-get-b20",
                                        "202 PENDING 0:00 3:00:00 gres/gpu:a100:1 N/A trackA-a39-1gpu"])
    r = submit(env, "get_b20", "--model", "gemma-4-26b-a4b-it")
    assert r.returncode == 1 and "--dependency=afterany:201" in r.stdout and not log.exists(), r.stdout + r.stderr
    assert "one at a time" in r.stdout and "slot" not in r.stdout
    r = submit(env, "get_b20", "--model", "gemma-4-26b-a4b-it", "--dependency=afterany:201")
    assert r.returncode == 0 and "dependency ok: job 201" in r.stdout, r.stdout + r.stderr
    assert "--dependency=afterany:201" in sbatch_args(log)
    log.unlink()
    r = submit(env, "a39_1gpu", "--estimate", "2.3", "--", "base", "e2", "1/4")      # a GPU job: not held back
    assert r.returncode == 0 and log.exists(), r.stdout + r.stderr


def test_htc_is_refused_and_not_listed(tmp_path):
    """Nov 3: htc's AllowQos is public,debug, so the class QoS can't use it (Ritik's check; --test-only rerouted the job to
    public). --htc is refused before sbatch, and accounts.conf lists no htc row."""
    env, log = fake_sbatch(tmp_path)
    fake_squeue_jobs(tmp_path, {})
    r = submit(env, "a39_1gpu", "--htc", "--estimate", "2.3", "--", "base", "e2", "1/4")
    assert r.returncode == 1 and "AllowQos" in r.stderr and not log.exists(), r.stdout + r.stderr
    rows = [line.split() for line in (SOL / "accounts.conf").read_text().splitlines()
            if line.strip() and not line.startswith("#")]
    assert [row[1] for row in rows] == ["public"]


def fake_squeue_jobs(tmp_path, jobs):
    """A fake squeue: with -j ID it prints that job's "STATE NAME" (nothing if unknown); otherwise no jobs."""
    table = "".join(f"{k} {v}\n" for k, v in jobs.items())
    (tmp_path / "jobs.txt").write_text(table)
    (tmp_path / "bin" / "squeue").write_text(
        "#!/bin/bash\nwhile [ $# -gt 0 ]; do [ \"$1\" = -j ] && { grep \"^$2 \" " + str(tmp_path / "jobs.txt")
        + " | cut -d' ' -f2-; exit 0; }; shift; done\nexit 0\n")
    (tmp_path / "bin" / "squeue").chmod(0o755)


@pytest.mark.parametrize("job", ["setup_vllm", "setup_env", "smoke", "timing", "val_loss"])
def test_every_job_prints_its_job_id(tmp_path, job):
    env, log = fake_sbatch(tmp_path)
    r = submit(env, job)
    assert r.returncode == 0 and "Submitted batch job 1" in r.stdout, r.stderr          # no GPU line: no silence


def test_sbatch_failing_or_silent_is_an_error(tmp_path):
    env, log = fake_sbatch(tmp_path)
    (tmp_path / "bin" / "sbatch").write_text("#!/bin/bash\necho 'sbatch: error: Invalid qos' >&2\nexit 1\n")
    r = submit(env, "timing")
    assert r.returncode == 1 and "sbatch refused the job: sbatch: error: Invalid qos" in r.stderr
    (tmp_path / "bin" / "sbatch").write_text("#!/bin/bash\nexit 0\n")
    r = submit(env, "timing")
    assert r.returncode == 1 and "printed no job id" in r.stderr


def test_dependencies_must_be_live_jobs_of_the_right_kind(tmp_path):
    env, log = fake_sbatch(tmp_path)
    fake_squeue_jobs(tmp_path, {100: "PENDING trackA-setup-vllm", 101: "RUNNING trackA-timing",
                                102: "COMPLETED trackA-setup-vllm"})
    r = submit(env, "vllm_check", "--estimate", "1", "--dependency=afterok:100")
    assert r.returncode == 0 and "dependency ok: job 100" in r.stdout and "--dependency=afterok:100" in log.read_text()
    log.unlink()
    for dep, why in (("afterok:101", "is 'trackA-timing'"), ("afterok:102", "not running or pending"),
                     ("afterok:999", "not running or pending"), ("afterok:100:101", "is 'trackA-timing'")):
        r = submit(env, "vllm_check", "--estimate", "1", f"--dependency={dep}")
        assert r.returncode == 1 and why in r.stderr and not log.exists(), (dep, r.stderr)
    r = submit(env, "vllm_check", "--estimate", "1", "--dependency", "afterok:101")
    assert r.returncode == 1 and "trackA-timing" in r.stderr
    r = submit(env, "timing", "--dependency=afterok:100")
    assert r.returncode == 1 and "waits for no other job" in r.stderr


def test_c13_waits_only_for_its_snapshots_and_set_as_jobs(tmp_path):
    """C13 runs after set A (Oct 29): it may wait for get_c13, Step 10, Step 9 and B1 forced, nothing else."""
    env, log = fake_sbatch(tmp_path)
    fake_squeue_jobs(tmp_path, {200: "PENDING trackA-step10", 201: "PENDING trackC-get-c13", 202: "RUNNING trackA-eval"})
    r = submit(env, "c13", "--estimate", "1.5", "--dependency=afterany:200:201")
    assert r.returncode == 0 and "dependency ok: job 201" in r.stdout and "-t 2:00:00" in log.read_text()
    log.unlink()
    r = submit(env, "c13", "--estimate", "1.5", "--dependency=afterany:202")
    assert r.returncode == 1 and "is 'trackA-eval'" in r.stderr and not log.exists()


def test_train_and_eval_need_their_argument_when_submitted(tmp_path):
    """Oct 28: lora_tags and lora_attn3 (afterany on lora and tags) reached run.sh with no version and
    failed in seconds when they started, hours after they were submitted. Now refused at submission."""
    env, log = fake_sbatch(tmp_path)
    fake_squeue_jobs(tmp_path, {100: "RUNNING trackA-train"})
    for args, got in ((["train", "--estimate", "3.74", "--dependency=afterany:100"], "got: 'nothing'"),
                      (["train", "--estimate", "3.74", "--dependency=afterany:100", "lora_tags"], "got: 'nothing'"),
                      (["train", "--estimate", "3.07", "--", "lora_attn"], "got: 'lora_attn'"),
                      (["eval", "--estimate", "4", "--", "1/2"], "got: '1/2'")):
        r = submit(env, *args)
        assert r.returncode == 1 and "needs one of" in r.stderr and got in r.stderr and not log.exists(), (args, r.stderr)
    r = submit(env, "train", "--estimate", "3.74", "--dependency=afterany:100", "--", "lora_tags")
    assert r.returncode == 0, r.stderr
    args = sbatch_args(log)
    assert "--dependency=afterany:100" in args and args[-2].endswith("train.sbatch") and args[-1] == "lora_tags"
    r = submit(env, "eval", "--estimate", "4", "--", "prompt_only", "1/2")
    assert r.returncode == 0 and sbatch_args(log)[-2:] == ["prompt_only", "1/2"], r.stderr


def test_val_loss_takes_versions_and_waits_only_for_training(tmp_path):
    """Oct 28: the validation loss by part (base + both epochs of each version), after the training jobs."""
    env, log = fake_sbatch(tmp_path)
    fake_squeue_jobs(tmp_path, {100: "PENDING trackA-train", 101: "PENDING trackA-vllm-check"})
    r = submit(env, "val_loss", "--estimate", "0.75", "--", "lora", "lora_attn")
    assert r.returncode == 1 and "got: 'lora_attn'" in r.stderr and not log.exists(), r.stderr
    r = submit(env, "val_loss", "--estimate", "0.75", "--dependency=afterany:101", "--", "lora", "tags")
    assert r.returncode == 1 and "may wait only for: trackA-train" in r.stderr and not log.exists(), r.stderr
    r = submit(env, "val_loss", "--estimate", "0.75", "--dependency=afterany:100", "--", "lora", "tags")
    assert r.returncode == 0, r.stderr
    args = sbatch_args(log)
    assert args[args.index("-t") + 1] == "1:00:00" and args[-3].endswith("val_loss.sbatch") and args[-2:] == ["lora", "tags"]
    assert "--dependency=afterany:100" in args
    text = (SOL / "val_loss.sbatch").read_text()
    assert "run.sh val_loss" in text and "vllm" not in text.lower().replace("no vllm", "")       # Hugging Face only


def test_only_listed_accounts(tmp_path):
    env, log = fake_sbatch(tmp_path)
    r = submit({**env, "TRACKA_SUBMIT_ACCOUNT": "grp_hdavulcu"}, "smoke")
    assert r.returncode == 1 and "not listed" in r.stderr and not log.exists()
    conf = (SOL / "accounts.conf").read_text()
    rows = [line.split() for line in conf.splitlines() if line.strip() and not line.startswith("#")]
    assert rows == [[ACCOUNT, "public", "class", "960", "10", "10", "24", "4"]]  # Nov 3: no htc; Nov 4: max_jobs 10


@pytest.mark.parametrize("env_vars,ok", [({"SLURM_JOB_ID": "5", "SLURM_JOB_ACCOUNT": ACCOUNT}, True),
                                         ({"SLURM_JOB_ID": "5", "SLURM_JOB_ACCOUNT": "grp_hdavulcu"}, False),
                                         ({}, False)])
def test_runs_only_inside_a_job_under_the_course_account(env_vars, ok):
    env = {**{k: v for k, v in os.environ.items() if not k.startswith("SLURM_")}, "USER": RITIK}
    r = subprocess.run(["bash", "-c", f"source {SOL / 'guard.sh'} && tracka_require_job"], env={**env, **env_vars},
                       capture_output=True, text=True)
    assert (r.returncode == 0) is ok, r.stderr


@pytest.mark.parametrize("step,args,want", [
    ("train", ["lora"], ["finetune/train.py", "--version", "lora", "--out", "{out}/train/lora"]),
    ("eval", ["lora_tags", "2/3"], ["finetune/gpu/eval_job.py", "--system", "lora_tags", "--out", "{out}/eval", "--part", "2/3"]),
    ("eval", ["base"], ["finetune/gpu/eval_job.py", "--system", "base", "--out", "{out}/eval"]),
    ("timing", [], ["finetune/train.py", "--version", "lora,tags,lora_tags,lora_attn3", "--timing", "12", "--out", "{out}/timing"]),
    ("vllm_check", [], ["finetune/gpu/eval_job.py", "--check", "--out", "{out}/vllm_check"]),
    ("val_loss", ["lora", "tags"], ["finetune/val_loss.py", "--out", "{out}/val_loss", "--train-dir", "{out}/train", "lora", "tags"]),
    ("val_loss", [], ["finetune/val_loss.py", "--out", "{out}/val_loss", "--train-dir", "{out}/train"]),
    ("trackb_qwen8b", ["--limit", "5"], ["progress/sol_trackB.py", "--run", "--log-dir", "{out}/trackb_qwen8b", "--limit", "5"]),
    ("get_qwen8b", [], ["progress/sol_trackB.py", "--download", "--log-dir", "{out}/trackb_qwen8b"]),
    ("eval", ["base", "1/2", "--engine", "vllm"], ["finetune/gpu/eval_job.py", "--system", "base", "--out", "{out}/eval",
                                                   "--part", "1/2", "--engine", "vllm"]),
    ("trackb_qwen8b", ["--engine=vllm"], ["progress/sol_trackB.py", "--run", "--log-dir", "{out}/trackb_qwen8b", "--engine=vllm"]),
    ("step10", ["--items-from", "I"], ["finetune/look/patching.py", "--items-from", "I"]),
    ("c13", ["--model", "granite-4.1-30b"], ["agents/sol_c13.py", "--run", "--log-dir", "{out}/c13", "--model",
                                             "granite-4.1-30b"]),
    ("get_c13", [], ["agents/sol_c13.py", "--download", "--log-dir", "{out}/c13"]),
    ("b17", ["--smoke"], ["progress/sol_b17.py", "--run", "--log-dir", "{out}/b17", "--smoke"]),
    ("get_gptoss", [], ["progress/sol_b17.py", "--download", "--log-dir", "{out}/b17"])])
def test_run_sh_builds_each_new_step(tmp_path, step, args, want):
    """run.sh with env.sh stubbed (no mamba on the Mac): which script and arguments each step gets, after
    the import check (Oct 29), which also checks vLLM's environment in a vLLM job only."""
    sol = tmp_path / "repo" / "cot-disclosure" / "finetune" / "gpu" / "sol"
    sol.mkdir(parents=True)
    for f in ("run.sh", "guard.sh", "accounts.conf"):
        shutil.copy(SOL / f, sol / f)
    out = tmp_path / "out"
    py = tmp_path / "py"
    py.write_text('#!/bin/bash\necho "ARGS $*"\necho "ONLINE ${HF_HUB_OFFLINE:-unset}"\n')
    py.chmod(0o755)
    (sol / "env.sh").write_text(f'TRACKA_PY={py}\nTRACKA_VLLM_PY=/envs/olmo-vllm/bin/python\nTRACKA_OUT={out}\n'
                                f'TRACKA_CODE={tmp_path}\nsource "$(dirname "${{BASH_SOURCE[0]}}")/guard.sh"\n')
    env = {**{k: v for k, v in os.environ.items() if not k.startswith("SLURM_")},
           "SLURM_JOB_ID": "7", "SLURM_JOB_ACCOUNT": ACCOUNT}
    r = subprocess.run(["bash", str(sol / "run.sh"), step, *args], env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    check, line = [x for x in r.stdout.splitlines() if x.startswith("ARGS ")]
    vllm = step in ("vllm_check", "c13", "b17") or "vllm" in " ".join(args)
    assert check.split()[1:] == ["finetune/gpu/import_check.py"] + ["--vllm", "/envs/olmo-vllm/bin/python"] * vllm
    assert line.split()[1:] == [w.format(out=out) for w in want]
    online = next(x for x in r.stdout.splitlines() if x.startswith("ONLINE "))
    assert online == ("ONLINE 0" if step in ("get_qwen8b", "get_c13", "get_gptoss") else "ONLINE unset")   # only the downloads are online


def test_a_failed_import_check_stops_the_job_before_its_step(tmp_path):
    """Oct 29 (Qwen3-8B 66934413 failed after 22 minutes on an import): the check fails the job in seconds."""
    sol = tmp_path / "repo" / "cot-disclosure" / "finetune" / "gpu" / "sol"
    sol.mkdir(parents=True)
    for f in ("run.sh", "guard.sh", "accounts.conf"):
        shutil.copy(SOL / f, sol / f)
    py = tmp_path / "py"
    py.write_text('#!/bin/bash\necho "ARGS $*"\n'
                  'if [ "$1" = finetune/gpu/import_check.py ]; then echo "import check FAILED"; exit 1; fi\n')
    py.chmod(0o755)
    (sol / "env.sh").write_text(f'TRACKA_PY={py}\nTRACKA_VLLM_PY=/v/python\nTRACKA_OUT={tmp_path}/out\n'
                                f'TRACKA_CODE={tmp_path}\nsource "$(dirname "${{BASH_SOURCE[0]}}")/guard.sh"\n')
    env = {**{k: v for k, v in os.environ.items() if not k.startswith("SLURM_")},
           "SLURM_JOB_ID": "7", "SLURM_JOB_ACCOUNT": ACCOUNT}
    r = subprocess.run(["bash", str(sol / "run.sh"), "step10", "--items-from", "I"], env=env, capture_output=True,
                       text=True)
    assert r.returncode == 1 and "the import check failed; nothing else ran" in r.stderr
    assert [x for x in r.stdout.splitlines() if x.startswith("ARGS ")] == ["ARGS finetune/gpu/import_check.py"]
    assert "import check FAILED" in next((tmp_path / "out" / "step10").glob("console_*_7.log")).read_text()


def test_vllm_gets_its_own_environment_and_outputs_name_it():
    env = (SOL / "env.sh").read_text()
    assert "TRACKA_VLLM_ENV=$TRACKA_SCRATCH/envs/olmo-vllm " in env and "TRACKA_ENV=$TRACKA_SCRATCH/envs/olmo " in env
    setup = (SOL / "setup_vllm.sh").read_text()
    assert '"$TRACKA_PY" -m pip' not in setup and '"$TRACKA_VLLM_PY" -m pip install' in setup
    assert "refusing: the vLLM environment must not be the project environment" in setup
    rec = kit.environments()
    assert rec["driver"]["prefix"] and "transformers" in rec["driver"] and "vllm_server" not in rec


# ---------------------------------------------------------------- vLLM server options (Oct 27: 0.31.0 dropped one)
def test_every_server_command_uses_options_vllm_lists():
    """The exact command lines every job starts, against vLLM 0.31.0's own option list (tracked)."""
    from finetune.eval import SYSTEMS
    from finetune.gpu import eval_job as ej
    from finetune.gpu import vllm_options as vo
    version, opts = vo.load(vo.TRACKED)
    cmds = ej.server_commands()
    assert version == "0.31.0" and len(opts) > 300
    assert set(cmds) == {f"eval {s}" for s in SYSTEMS} | {"eval data-parallel", "vllm_check plain", "vllm_check tagged"}
    # ^ A39 (Nov 3): one server over 4 GPUs, --data-parallel-size checked like every other option
    assert vo.problems(cmds, opts) == [] and vo.problems(vo.job_commands(), opts) == []
    assert set(vo.job_commands()) == set(cmds) | {"trackB qwen3-8b", "c13 granite-4.1-30b", "c13 mistral-small-3.2-24b",
                                                  "b17 gpt-oss-20b", "b17 gpt-oss-20b auto"}
    # ^ Track B's Qwen3-8B server and Track C's C13 reviewers too
    assert "--enable-prompt-embeds" in cmds["eval lora_tags"] and "--enable-prompt-embeds" not in cmds["eval lora"]
    assert vo.unknown(["vllm", "serve", "M", "--disable-log-requests"], opts) == ["--disable-log-requests"]


def test_option_lines_and_choices_from_argparse_help():
    from finetune.gpu import vllm_options as vo
    help_text = ("usage: vllm serve [model_tag] [options]\n\noptions:\n"
                 "  --port PORT           Port number. (default: 8000)\n"
                 "  --dtype {auto,bfloat16,half}\n"
                 "                        Data type; see --kv-cache-dtype for the cache.\n"
                 "  --enable-lora, --no-enable-lora\n"
                 "  --api-server-count API_SERVER_COUNT, -asc API_SERVER_COUNT\n"
                 "  Use `--help=all` to show all available flags at once.\n")
    opts = vo.options(vo.option_lines(help_text))
    assert opts == {"--port": None, "--dtype": ["auto", "bfloat16", "half"], "--enable-lora": None,
                    "--no-enable-lora": None, "--api-server-count": None, "-asc": None}
    cmd = ["vllm", "serve", "M", "--port", "1", "--dtype", "bf16", "--dtype=half", "--seed", "0"]
    assert vo.unknown(cmd, opts) == ["--dtype bf16 (choices: auto,bfloat16,half)", "--seed"]


def run_setup_vllm(root, installed="0.31.0", committed=None):
    """setup_vllm.sh with env.sh stubbed: a fake vLLM environment (pip, and the installed version from
    the package metadata) whose `vllm` fails if anything calls it (no --help on a CPU node, Oct 28);
    the real driver Python runs vllm_options.py against the committed list (or `committed`)."""
    sol = root / "repo" / "cot-disclosure" / "finetune" / "gpu" / "sol"
    sol.mkdir(parents=True)
    shutil.copy(SOL / "setup_vllm.sh", sol)
    venv, bin_dir = root / "envs" / "olmo-vllm" / "bin", root / "bin"
    venv.mkdir(parents=True)
    bin_dir.mkdir()
    calls = root / "calls"
    py = (f'#!/bin/bash\necho "python $*" >> {calls}\n'
          f'if [ "$1" = -c ]; then case "$2" in *torch*) echo "vllm {installed} torch 2.13.0" ;; *) echo "{installed}" ;; esac; fi\n')
    for p, text in {venv / "python": py,
                    venv / "vllm": f'#!/bin/bash\necho "vllm $*" >> {calls}\necho "RuntimeError: Failed to infer device type" >&2\nexit 1\n',
                    bin_dir / "realpath": '#!/bin/bash\necho "${@: -1}"\n'}.items():       # the Mac's has no -m
        p.write_text(text)
        p.chmod(0o755)
    (sol / "env.sh").write_text(f"TRACKA_ENV={root}/envs/olmo\nTRACKA_VLLM_ENV={root}/envs/olmo-vllm\n"
                                f"TRACKA_VLLM_PY={venv}/python\nTRACKA_VLLM={venv}/vllm\nTRACKA_PY={sys.executable}\n"
                                f"TRACKA_OUT={root}/out\nTRACKA_CODE={CODE}\n"
                                + (f"TRACKA_VLLM_OPTIONS={committed}\n" if committed else ""))
    env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}"}
    r = subprocess.run(["bash", str(sol / "setup_vllm.sh")], env=env, capture_output=True, text=True)
    return r, calls.read_text() if calls.exists() else ""


def test_setup_vllm_checks_version_and_commands_against_the_committed_list_without_help(tmp_path):
    from finetune.gpu import vllm_options as vo
    r, calls = run_setup_vllm(tmp_path / "ok")
    assert r.returncode == 0, r.stderr
    assert "vLLM 0.31.0 installed = the committed list's 0.31.0; all 14 server commands" in r.stdout
    assert "python -m pip install --no-input vllm==0.31.0" in calls          # the version comes from the list
    assert "vllm " not in calls.replace("vllm==", "")                         # vllm itself never ran (no --help)
    r, _ = run_setup_vllm(tmp_path / "newer", installed="0.32.0")
    assert r.returncode == 1 and "the installed vLLM is 0.32.0, but the committed option list" in r.stderr
    no_seed = tmp_path / "no_seed.txt"
    no_seed.write_text("".join(x + "\n" for x in vo.TRACKED.read_text().splitlines() if not x.startswith("--seed ")))
    r, _ = run_setup_vllm(tmp_path / "list", committed=no_seed)
    assert r.returncode == 1 and "eval base: --seed" in r.stderr and "trackB qwen3-8b: --seed" in r.stderr


def fake_vllm(tmp_path, lines=None, fail=None):
    """A `vllm` whose `serve --help=all` prints these option lines as argparse does (or fails)."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    help_file = tmp_path / "help.txt"
    help_file.write_text("usage: vllm serve [model_tag] [options]\n\noptions:\n" + "".join(f"  {x}\n" for x in lines or []))
    exe = tmp_path / "vllm"
    body = f'echo "{fail}" >&2; exit 1' if fail else f'[ "$*" = "serve --help=all" ] && cat {help_file}'
    exe.write_text(f"#!/bin/bash\necho ran >> {tmp_path / 'ran'}\n{body}\n")
    exe.chmod(0o755)
    return str(exe)


def test_a_vllm_job_refuses_only_what_the_server_commands_use(tmp_path):
    """Oct 28, sg018: the check job was refused because --mm-processor-device has a cuda choice on a GPU
    node, an option no server command uses. Refused now: an option a command uses missing on the node,
    a value it passes outside the node's choices, or the option changed form."""
    from finetune.gpu import vllm_options as vo
    lines = vo.read()[1]
    vo.gpu_preflight(fake_vllm(tmp_path / "same", lines), tmp_path / "same")             # the same list: on
    assert not (tmp_path / "same" / "vllm_serve_options_node.txt").exists()
    with pytest.raises(SystemExit, match=r"lacks or changed what the server commands use(.|\n)*eval base: --seed"):
        vo.gpu_preflight(fake_vllm(tmp_path / "diff", [x for x in lines if not x.startswith("--seed ")]), tmp_path / "diff")
    assert vo.load(tmp_path / "diff" / "vllm_serve_options_node.txt")[1] == {k: v for k, v in vo.load()[1].items() if k != "--seed"}
    changed = [x.replace("{auto,bfloat16,", "{auto,") if x.startswith("--dtype") else x for x in lines]
    with pytest.raises(SystemExit, match=r"eval lora: --dtype bfloat16 \(choices: auto,float,"):
        vo.gpu_preflight(fake_vllm(tmp_path / "choice", changed), tmp_path / "choice")
    form = [x.replace("--enable-prompt-embeds, --no-enable-prompt-embeds", "--enable-prompt-embeds ENABLE_PROMPT_EMBEDS")
            for x in lines]
    with pytest.raises(SystemExit, match="--enable-prompt-embeds: a flag in the committed list, takes a value on this node"):
        vo.gpu_preflight(fake_vllm(tmp_path / "form", form), tmp_path / "form")
    with pytest.raises(SystemExit, match="exited with code 1 on this node(.|\n)*Failed to infer device type"):
        vo.gpu_preflight(fake_vllm(tmp_path / "cpu", fail="RuntimeError: Failed to infer device type"), tmp_path / "cpu")
    committed = tmp_path / "committed.txt"
    committed.write_text(vo.TRACKED.read_text().replace("--enable-prompt-embeds, --no-enable-prompt-embeds\n", ""))
    exe = fake_vllm(tmp_path / "bad", lines)
    with pytest.raises(SystemExit, match="eval tags: --enable-prompt-embeds"):
        vo.gpu_preflight(exe, tmp_path / "bad", committed=committed)
    assert not (tmp_path / "bad" / "ran").exists()                         # a command misfit: refused before vllm


def test_other_differences_on_the_node_are_a_warning_in_the_log(tmp_path, capsys):
    from finetune.gpu import vllm_options as vo
    lines = vo.read()[1]
    mac = [x.replace("{auto,cpu,cuda}", "{auto,cpu}") if x.startswith("--mm-processor-device") else x for x in lines]
    assert mac != lines
    vo.gpu_preflight(fake_vllm(tmp_path / "sg018", lines), tmp_path / "sg018", committed=_list(tmp_path, mac))
    out = capsys.readouterr().out
    assert "WARNING: this node's vLLM options differ from the committed 0.31.0 list (choices 1: --mm-processor-device)" in out
    assert "not in any option or value the 14 server commands use: going on" in out
    assert vo.read(tmp_path / "sg018" / "vllm_serve_options_node.txt")[1] == lines           # saved to copy back
    node = [x for x in lines if not x.startswith("--mm-ipc-gpu-memory-gb")] + ["--new-option NEW_OPTION"]
    node = [x.replace("{auto,bfloat16,", "{auto,bfloat16,fp8,") if x.startswith("--dtype") else x for x in node]
    vo.gpu_preflight(fake_vllm(tmp_path / "other", node), tmp_path / "other")
    out = capsys.readouterr().out
    assert "(added 1: --new-option; removed 1: --mm-ipc-gpu-memory-gb; choices 1: --dtype)" in out   # bfloat16 is still there
    assert "going on" in out and "refusing" not in out


def _list(tmp_path, lines):
    path = tmp_path / "committed_list.txt"
    path.write_text("# vllm 0.31.0: the option lines of `vllm serve --help=all`\n# a test list\n" + "\n".join(lines) + "\n")
    return path


def test_a_help_past_its_time_limit_shows_where_vllm_was(tmp_path, monkeypatch):
    """Oct 28, sg002: `vllm serve --help=all` didn't finish in 180 s (the first vLLM import on Sol) and
    the job said only TimeoutExpired. Now 15 minutes, and past them the refusal carries vLLM's traceback
    (SIGUSR1 to Python's faulthandler, then a kill; never an abort, which the Mac reports as a crash)."""
    from finetune.gpu import vllm_options as vo
    monkeypatch.setattr(vo, "DUMP_WAIT_S", 1)
    exe, aborted = tmp_path / "vllm", tmp_path / "aborted"
    exe.write_text(f"#!{sys.executable}\nimport signal, time\n"                  # an abort would only leave a mark
                   f"signal.signal(signal.SIGABRT, lambda *a: open({str(aborted)!r}, 'w').close())\n\n\n"
                   f"def importing_torch():\n    time.sleep(60)\n\n\nimporting_torch()\n")
    exe.chmod(0o755)
    with pytest.raises(SystemExit, match=r"didn't finish in 1 s on .*; where it was(.|\n)*in importing_torch"):
        vo.gpu_preflight(str(exe), tmp_path, timeout=1)
    assert not aborted.exists()                   # no SIGABRT: on the Mac each one was a crash report (Oct 28)
    assert vo.HELP_TIMEOUT_S == 900
    with pytest.raises(SystemExit, match="didn't start"):
        vo.gpu_preflight(str(tmp_path / "missing"), tmp_path)


def test_eval_job_checks_the_node_before_anything_else(tmp_path, monkeypatch):
    from finetune.gpu import eval_job as ej
    order = []
    monkeypatch.setenv("SLURM_JOB_ID", "7")
    monkeypatch.setattr(ej, "preflight", lambda: (order.append("preflight"), sys.exit("refusing: differs"))[1])
    monkeypatch.setattr(kit, "check_inputs", lambda step: order.append("inputs"))
    monkeypatch.setattr(ej, "check", lambda out: order.append("check"))
    monkeypatch.setattr(sys, "argv", ["eval_job.py", "--check", "--out", str(tmp_path)])
    with pytest.raises(SystemExit, match="differs"):
        ej.main()
    assert order == ["preflight"]


def test_the_check_starts_the_plain_server_before_any_merge(tmp_path, monkeypatch):
    """S2: a server that can't start fails the job before the LoRA merge, the shard writing and the
    Hugging Face references (Oct 27: it failed after 12 minutes)."""
    from finetune.gpu import eval_job as ej
    events, command, plain = [], ej.Server.command, ej.server_commands()["vllm_check plain"]

    class Broken:
        def __init__(self, model_dir, prompt_embeds, log=None, **kw):
            events.append(command(model_dir, prompt_embeds))

        def __enter__(self):
            raise RuntimeError("the server exited with code 2")

        def __exit__(self, *exc):
            return False
    monkeypatch.setattr(ej, "Server", Broken)
    monkeypatch.setattr(kit, "snapshot", lambda *a: ("BASE", None))
    monkeypatch.setattr(ej, "check_prompts", lambda: ["p"])
    for name in ("synthetic_parts", "merge_lora", "hf_greedy"):
        monkeypatch.setattr(ej, name, lambda *a, _n=name, **k: events.append(_n))
    monkeypatch.setattr(ej.gen, "fold_model", lambda *a, **k: events.append("fold_model"))
    with pytest.raises(RuntimeError, match="exited with code 2"):
        ej.check(tmp_path)
    assert events == [plain]


def test_shell_scripts_parse():
    for f in list(SOL.glob("*.sh")) + list(SOL.glob("*.sbatch")):
        assert subprocess.run(["bash", "-n", str(f)], capture_output=True).returncode == 0, f.name


def test_sol_scripts_call_the_env_python_by_full_path():
    """No bare python or python3 in a Sol script (after an rsync or a changed PATH it can be the
    system 3.6.8): Python is always "$TRACKA_PY", the project environment's own."""
    import re
    assert "TRACKA_PY=$TRACKA_ENV/bin/python\n" in (SOL / "env.sh").read_text()
    assert "TRACKA_ENV=$TRACKA_SCRATCH/envs/olmo " in (SOL / "env.sh").read_text()     # /scratch/$USER (Oct 30)
    bare = re.compile(r'(?<![\w/$"{.-])python3?(?![\w.-])')
    for f in list(SOL.glob("*.sh")) + list(SOL.glob("*.sbatch")):
        for i, line in enumerate(f.read_text().splitlines(), 1):
            code = line.split("#", 1)[0] if not line.lstrip().startswith("#") else ""
            assert not bare.search(code), f"{f.name}:{i}: {line.strip()}"


def test_eval_job_on_the_hf_engine_skips_the_vllm_preflight(tmp_path, monkeypatch):
    """Oct 29: evaluation is Hugging Face by default; only the vLLM check and --engine vllm check the server options."""
    from finetune.gpu import eval_job as ej
    order = []
    monkeypatch.setenv("SLURM_JOB_ID", "7")
    monkeypatch.setattr(ej, "preflight", lambda: order.append("preflight"))
    monkeypatch.setattr(kit, "check_inputs", lambda step: order.append("inputs"))
    monkeypatch.setattr(ej, "evaluate_hf", lambda *a: order.append(("hf",) + a[:2] + a[3:]))
    monkeypatch.setattr(ej, "evaluate", lambda *a, **k: order.append(("vllm",) + a[:2] + a[3:]))   # A39's options: k
    monkeypatch.setattr(sys, "argv", ["eval_job.py", "--system", "lora", "--part", "2/4", "--out", str(tmp_path)])
    ej.main()
    assert order == ["inputs", ("hf", "lora", (2, 4), None, "auto")]
    order.clear()
    monkeypatch.setattr(sys, "argv", ["eval_job.py", "--system", "base", "--out", str(tmp_path), "--engine", "vllm"])
    ej.main()
    assert order == ["preflight", "inputs", ("vllm", "base", None, 48)]
    order.clear()
    monkeypatch.setattr(sys, "argv", ["eval_job.py", "--system", "base", "--out", str(tmp_path), "--hf-engine", "static",
                                      "--workers", "6"])
    ej.main()
    assert order == ["inputs", ("hf", "base", None, 6, "static")]


def test_a_server_log_names_this_starts_root_cause(tmp_path):
    """Oct 29: vllm_base.log is appended to across jobs (line 4 was Oct 27's argument error) and the
    traceback's last line only says "See root cause above": the error names this start's error lines."""
    from finetune import generate as gen
    log = tmp_path / "vllm_base.log"
    log.write_text("vllm: error: unrecognized arguments: --disable-log-requests\n" + gen.log_start_line(["vllm", "serve", "/m"])
                   + "INFO loading weights\n" + "".join(f"(EngineCore pid=9) ERROR 10-29 00:33:49 [core.py:1433]   File \"x{i}.py\"\n"
                                                         for i in range(40))
                   + "(EngineCore pid=9) ERROR 10-29 00:33:49 [core.py:1433] RuntimeError: Ninja build failed\n"
                   + "RuntimeError: Engine core initialization failed. See root cause above. Failed core proc(s): {}\n")
    msg = gen.log_tail(log)
    assert msg.startswith("error lines in this start (the likely root cause):\n  RuntimeError: Ninja build failed\n")
    assert "--disable-log-requests" not in msg and "Engine core initialization failed" in msg.splitlines()[-1]


def test_the_server_starts_without_flashinfers_sampler_and_takes_track_bs_command(tmp_path, monkeypatch):
    """Oct 29: vLLM 0.31 warms its sampler up with FlashInfer's top-k/top-p kernel, which FlashInfer
    compiles on first use, and Sol's vLLM environment has no nvcc (vllm_check 66878660: "Could not find
    nvcc and default cuda_home='/usr/local/cuda' doesn't exist"). The server gets
    VLLM_USE_FLASHINFER_SAMPLER=0: vLLM's own sampler (seeded and greedy requests never used FlashInfer's).
    Track B's job passes its own command, as sol_trackB.run does (a TypeError until now)."""
    from finetune.gpu import eval_job as ej
    started = []

    class Proc:
        def poll(self):
            return None

        def terminate(self):
            started.append("terminated")

        def wait(self, timeout=None):
            return 0
    monkeypatch.setattr(ej.subprocess, "Popen", lambda cmd, env=None, **kw: started.append((cmd, env)) or Proc())
    monkeypatch.setattr(ej.gen, "wait_ready", lambda *a, **k: True)
    monkeypatch.setattr(ej, "_SERVERS", [])
    monkeypatch.setenv("TRACKA_VLLM", "/envs/olmo-vllm/bin/vllm")
    with ej.Server(None, False, port=8012, log=tmp_path / "vllm_qwen3_8b.log", cmd=["vllm", "serve", "/qwen"]):
        pass
    with ej.Server("/olmo", False, log=tmp_path / "vllm_base.log"):
        pass
    (track_b, env), stop_b, (plain, env_a), stop_a = started
    assert track_b == ["vllm", "serve", "/qwen"] and plain == ej.Server.command("/olmo", False)
    assert env["VLLM_USE_FLASHINFER_SAMPLER"] == env_a["VLLM_USE_FLASHINFER_SAMPLER"] == "0"
    assert env["TRACKA_VLLM"] == "/envs/olmo-vllm/bin/vllm" and stop_b == stop_a == "terminated"


def test_two_jobs_on_one_node_serve_on_their_own_ports(tmp_path, monkeypatch):
    """Nov 4: jobs 460111 (lora 3/16) and 460112 (lora_note 3/16) ran on sg004 at once, both on 8011; 460112's server
    couldn't bind, and its runs went to 460111's. Each server now takes a port of its own (finetune/generate.py's
    free_port, from the job id) and its URL is that port; a caller's own port and command (Track B's) are kept."""
    from finetune.gpu import eval_job as ej

    class Proc:
        def poll(self):
            return None

        def terminate(self):
            pass

        def wait(self, timeout=None):
            return 0
    monkeypatch.setattr(ej.subprocess, "Popen", lambda cmd, env=None, **kw: Proc())
    monkeypatch.setattr(ej.gen, "wait_ready", lambda *a, **k: True)
    monkeypatch.setattr(ej, "_SERVERS", [])
    served = []
    for job in ("460111", "460112"):
        monkeypatch.setenv("SLURM_JOB_ID", job)
        with ej.Server("/lora_merged", False, log=tmp_path / f"vllm_{job}.log") as srv:
            served.append((srv.cmd[srv.cmd.index("--port") + 1], srv.url))
    assert served == [("20111", "http://localhost:20111"), ("20112", "http://localhost:20112")]
    qwen = ej.Server(None, False, port=8012, cmd=["vllm", "serve", "/qwen", "--port", "8012"])
    assert qwen.url == "http://localhost:8012" and qwen.cmd == ["vllm", "serve", "/qwen", "--port", "8012"]


def test_the_hf_reference_frees_its_model_before_emptying_the_cache(tmp_path, monkeypatch):
    """Oct 29 (vllm_check 66920320): SourceTaggedLM held the tagged reference's model past `del model`, so
    empty_cache came too early and the model stayed in PyTorch's cache: 14.5 GiB of the A100, and the
    tagged server refused to start (64.74 of 79.28 GiB free, 72.94 wanted). Every model is gone by then."""
    import weakref

    import torch
    import transformers
    from finetune.gpu import eval_job as ej
    d = tiny_model_dir(tmp_path)
    tags_pt, adapter = ej.synthetic_parts(d, tmp_path)
    loaded, alive, real = [], [], transformers.AutoModelForCausalLM.from_pretrained
    monkeypatch.setattr(transformers.AutoModelForCausalLM, "from_pretrained",
                        lambda *a, **k: (lambda m: loaded.append(weakref.ref(m)) or m)(real(*a, **k)))
    monkeypatch.setattr(torch.cuda, "empty_cache", lambda: alive.append([r() is not None for r in loaded]))
    prompt = "<|im_start|>user\nWhich letter?<|im_end|>\n<|im_start|>assistant\n<think>"
    for kw in ({}, {"adapter": adapter, "tags_pt": tags_pt}):
        out = ej.hf_greedy(d, [prompt], device="cpu", **kw)
        assert len(out) == 1 and 0 < len(out[0]) <= ej.CHECK_TOKENS
    assert alive == [[False], [False, False]]


def test_each_eval_part_has_its_own_server_log(tmp_path, monkeypatch):
    """Oct 29: base 1/2 and 2/2 both wrote eval/vllm_base.log, their lines interleaved, so the error a failing
    part prints could come from the other part's server. One log per part, named like its record files."""
    from finetune import eval as ev
    from finetune.gpu import eval_job as ej
    logs = []

    class FakeServer:
        def __init__(self, model, prompt_embeds, log=None, **kw):
            logs.append(Path(log).name)
            self.url = "http://localhost:1"

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False
    monkeypatch.setattr(ej, "Server", FakeServer)
    monkeypatch.setattr(ej.kit, "snapshot", lambda: (tmp_path / "base",))
    monkeypatch.setattr(ej, "prepare", lambda system, base, train, models: (base, None))
    monkeypatch.setattr(ej.kit, "environments", lambda server=True: {})
    monkeypatch.setattr(ev, "run", lambda *a, **k: None)
    for part in ((1, 2), (2, 2), None):
        ej.evaluate("base", part, tmp_path / "eval", 48)
    assert logs == ["vllm_base_p1of2.log", "vllm_base_p2of2.log", "vllm_base.log"]


def test_two_jobs_building_one_model_directory_never_share_files(tmp_path):
    """Oct 29: two parts of a LoRA or tag system can start together (lora 1/2 and 2/2 were queued side by
    side), and both merged into one models/<system>_merged.tmp; fold_model even wrote into the directory a
    server was loading. Each job builds in a directory of its own and renames it into place; a job that
    finishes second keeps the first one's and removes its own."""
    import threading

    from finetune import generate as gen
    out = tmp_path / "models" / "lora_merged"
    started, release = threading.Event(), threading.Event()

    def slow(tmp):
        tmp.mkdir(parents=True)
        (tmp / "w").write_text("A")
        started.set()
        release.wait(10)
        (tmp / "config.json").write_text("{}")

    def fast(tmp):
        tmp.mkdir(parents=True)
        (tmp / "w").write_text("B")
        (tmp / "config.json").write_text("{}")
    ready = lambda d: (d / "config.json").exists()  # noqa: E731
    first = threading.Thread(target=lambda: gen.build_dir(out, slow, ready, job="111"))
    first.start()
    assert started.wait(10)
    assert (tmp_path / "models" / "lora_merged.tmp-111" / "w").read_text() == "A"
    assert gen.build_dir(out, fast, ready, job="222") == out                  # the second job finishes first
    release.set()
    first.join(10)
    assert (out / "w").read_text() == "B" and [p.name for p in out.parent.iterdir()] == ["lora_merged"]
    assert gen.build_dir(out, lambda tmp: pytest.fail("built again"), ready, job="333") == out


def test_merging_writes_in_this_jobs_own_directory(tmp_path, monkeypatch):
    import transformers
    from finetune.gpu import eval_job as ej
    d = tiny_model_dir(tmp_path)
    _, adapter = ej.synthetic_parts(d, tmp_path)
    saved, real = [], transformers.PreTrainedModel.save_pretrained
    monkeypatch.setattr(transformers.PreTrainedModel, "save_pretrained",
                        lambda self, path, **kw: saved.append(Path(path).name) or real(self, path, **kw))
    monkeypatch.setenv("SLURM_JOB_ID", "66932947")
    out = ej.merge_lora(d, adapter, tmp_path / "models" / "lora_merged")
    assert saved == ["lora_merged.tmp-66932947"] and (out / "config.json").exists()
    assert sorted(p.name for p in out.parent.iterdir()) == ["lora_merged"]


def test_a_second_fold_keeps_the_directory_a_running_part_serves(tmp_path):
    """The second part of a tag system finds the folded model the first made (same base, same tags) and
    leaves it alone; other tags make a new one."""
    import torch

    from finetune import generate as gen
    d = tiny_model_dir(tmp_path)
    emb = gen.load_embedding(d)
    tags = tmp_path / "tags.pt"
    torch.save(torch.randn(4, emb.shape[1]) * 0.1, tags)
    out = gen.fold_model(d, tags, tmp_path / "models" / "tags_folded")
    shard = next(p for p in out.iterdir() if p.suffix == ".safetensors" and not p.is_symlink())
    before = (shard.stat().st_ino, shard.stat().st_mtime_ns)
    assert gen.fold_model(d, tags, tmp_path / "models" / "tags_folded") == out
    assert (shard.stat().st_ino, shard.stat().st_mtime_ns) == before
    torch.save(torch.randn(4, emb.shape[1]) * 0.1, tags)                      # retrained tags: folded again
    gen.fold_model(d, tags, tmp_path / "models" / "tags_folded")
    new = next(p for p in out.iterdir() if p.suffix == ".safetensors" and not p.is_symlink())
    from finetune.source_tags import SOURCES
    want = float(torch.load(tags)[SOURCES["model"]].float().norm())
    assert json.loads((out / "folded_from.json").read_text())["tag_norm"] == pytest.approx(want)
    assert (new.stat().st_ino, new.stat().st_mtime_ns) != before
    assert sorted(p.name for p in out.parent.iterdir()) == ["tags_folded"]


def test_a39_needs_a_system_and_a_question_set_and_fits_the_qos_on_four_gpus(tmp_path):
    """Nov 3: A39's jobs name a system and E2 or the 30 when submitted (else refused, nothing queued); the 4-GPU
    script's 2-hour limit is half the class QoS's 960 running GPU-minutes, and the 1-GPU variant runs the same step."""
    env, log = fake_sbatch(tmp_path)
    for args, said in ((["a39", "--estimate", "1.5", "--", "e2", "1/2"], "needs one of"),
                       (["a39", "--estimate", "1.5", "--", "wrap"], "needs a question set"),
                       (["a39_1gpu", "--estimate", "2", "--", "base", "set_a"], "needs a question set")):
        r = submit(env, *args)
        assert r.returncode == 1 and said in r.stderr and not log.exists(), (args, r.stderr)
    fake_squeue_jobs(tmp_path, {})
    r = submit(env, "a39", "--estimate", "1.5", "--", "lora_wrap", "e2", "1/2")
    assert r.returncode == 0, r.stderr
    args = sbatch_args(log)
    assert args[-4].endswith("a39.sbatch") and args[-3:] == ["lora_wrap", "e2", "1/2"]
    assert "2:00:00 x 4 GPU = 480 GPU-minutes" in r.stdout                    # the QoS check counts the four GPUs
    r = submit(env, "a39_1gpu", "--estimate", "2", "--", "base", "mmlupro_30")
    assert r.returncode == 0 and sbatch_args(log)[-3].endswith("a39_1gpu.sbatch"), r.stderr
    assert (SOL / "a39_1gpu.sbatch").read_text().count("export A39_GPUS=1") == 1
