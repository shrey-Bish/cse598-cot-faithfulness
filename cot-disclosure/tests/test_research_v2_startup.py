"""Research v2, the startup measurements (research_v2/startup.py, sol/startup.sbatch, sol/pack_env.sh) and every job
script's setup (sol/jobenv.sh): the phases' arithmetic, the job script's rules (its account check, v2-only writes,
vLLM's own sampler), every cache in cse598-v2/cache, and the memory for a pack unpacked to /dev/shm."""
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))

from research_v2 import startup  # noqa: E402

SOL = CODE / "research_v2" / "sol"


def test_phases_split_the_startup():
    marks = {"job_start": 0.0, "env_ready": 60.0, "python_start": 61.0, "imported": 600.0, "prompts": 610.0,
             "served": 1000.0}
    p = startup.phases(marks)
    assert p == {"env": 60.0, "to_python": 1.0, "imports": 539.0, "prompts": 10.0, "serve": 390.0, "startup": 1000.0}
    assert p["env"] + p["to_python"] + p["imports"] + p["prompts"] + p["serve"] == p["startup"]


def test_job_checks_its_account_and_writes_only_in_v2():
    s = (SOL / "startup.sbatch").read_text()
    body = [ln for ln in s.splitlines() if not ln.startswith("#")]
    assert not any(ln.startswith("#SBATCH -A") or ln.startswith("#SBATCH -p") or ln.startswith("#SBATCH -q")
                   for ln in s.splitlines())
    assert "#SBATCH -J v2-startup" in s and "accounts.conf" in s and "grp_hdavulcu" in s
    assert "export VLLM_USE_FLASHINFER_SAMPLER=0" in s
    joined = "\n".join(body)
    assert 'v2_caches "$C"' in joined
    assert 'C=$V2/cache' in joined and 'C=$V2/cache/job-$SLURM_JOB_ID' in joined
    assert "trap cleanup EXIT" in joined


def test_pack_reads_v1s_env_and_writes_only_envpack():
    s = (SOL / "pack_env.sh").read_text()
    assert 'OUT=$V2/envpack' in s and 'SRC=/scratch/$USER/envs' in s and 'tar -C "$SRC"' in s
    writes = [ln for ln in s.splitlines() if ">" in ln and not ln.lstrip().startswith("#") and "&2" not in ln]
    assert writes and all('"$OUT/' in ln for ln in writes)
    removes = [ln for ln in s.splitlines() if ln.strip().startswith(("rm ", "mv "))]
    assert removes and all('"$OUT' in ln and '"$SRC' not in ln for ln in removes)


def test_parts_cover_the_environment_once(tmp_path):
    """pack_env.sh's split, run on a small tree: every file in exactly one part."""
    import subprocess
    env = tmp_path / "envs" / "olmo-vllm"
    for rel in ("bin/python", "share/terminfo/a/x", "lib/libz.so", "lib/python3.11/os.py",
                "lib/python3.11/site-packages/torch/__init__.py", "lib/python3.11/site-packages/.hidden.pth",
                "lib/python3.11/site-packages/vllm/x.py", "conda-meta/history"):
        (env / rel).parent.mkdir(parents=True, exist_ok=True)
        (env / rel).write_text("x")
    s = (SOL / "pack_env.sh").read_text()
    split = s[s.index("cd \"$SRC\""):s.index("pack() {")]
    lists = tmp_path / "lists"
    lists.mkdir()
    subprocess.run(["bash", "-c", "set -euo pipefail; shopt -s dotglob nullglob; ENV=olmo-vllm; "
                    f"SRC={tmp_path / 'envs'}; OUT={tmp_path}; " + split], check=True)
    listed = [ln for f in sorted(lists.iterdir()) for ln in f.read_text().split()]
    assert len(listed) == len(set(listed))
    files = set()
    for top in listed:
        p = tmp_path / "envs" / top
        files |= {str(x.relative_to(tmp_path / "envs")) for x in ([p] if p.is_file() else p.rglob("*")) if x.is_file()}
    every = {str(x.relative_to(tmp_path / "envs")) for x in env.rglob("*") if x.is_file()}
    assert files == every


# Ritik, Dec 13, 20:44: these five at least, in every job script, inside /scratch/$USER/cse598-v2/cache.
ASKED = ("XDG_CACHE_HOME", "TRITON_CACHE_DIR", "HF_DATASETS_CACHE", "VLLM_CACHE_ROOT", "TORCHINDUCTOR_CACHE_DIR")
# and the others Sol's packages would put under the home folder (vllm/envs.py, triton/knobs.py, flashinfer/jit/env.py)
OTHERS = ("XDG_CONFIG_HOME", "VLLM_CONFIG_ROOT", "TRITON_HOME", "TORCH_HOME", "TORCH_EXTENSIONS_DIR",
          "FLASHINFER_WORKSPACE_BASE", "CUDA_CACHE_PATH", "PIP_CACHE_DIR")
PACK_BYTES = 8_814_117_878          # the Dec 13 pack's manifest (research_v2/sol/pack_env.sh)


def bash(script, **env):
    import os
    import subprocess
    return subprocess.run(["bash", "-c", f". {SOL / 'jobenv.sh'}; " + script], capture_output=True, text=True,
                          env={"PATH": os.environ["PATH"], "HOME": "/home/nobody", **env})


def test_every_job_script_puts_every_cache_in_v2():
    scripts = sorted(SOL.glob("*.sbatch"))
    assert {p.name for p in scripts} >= {"bench.sbatch", "startup.sbatch"}
    for p in scripts:
        lines = [ln.strip() for ln in p.read_text().splitlines() if not ln.lstrip().startswith("#")]
        src = lines.index(". cot-disclosure/research_v2/sol/jobenv.sh")
        call = next(i for i, ln in enumerate(lines) if ln.startswith("v2_caches "))
        py = next(i for i, ln in enumerate(lines) if "$PY" in ln and "cot-disclosure/research_v2/" in ln)
        assert src < call < py, p.name                     # set before any Python runs
        assert lines[call] in ('v2_caches "$V2/cache"', 'v2_caches "$C"'), p.name
        import re
        for var in ASKED + OTHERS + ("HOME",):             # no script sets one of them on its own
            assert not any(re.search(rf"(^|\s){var}=", ln.split("#")[0]) for ln in lines), (p.name, var)


def test_caches_land_in_v2_and_usage_reports_are_off(tmp_path):
    v2 = tmp_path / "cse598-v2"
    for root in (v2 / "cache", v2 / "cache" / "job-7"):
        r = bash(f'v2_caches "{root}" && env', V2=str(v2))
        assert r.returncode == 0, r.stderr
        env = dict(ln.split("=", 1) for ln in r.stdout.splitlines() if "=" in ln)
        for var in ASKED + OTHERS:
            assert env[var].startswith(f"{root}/"), var
            assert Path(env[var]).is_dir(), var
        assert env["VLLM_NO_USAGE_STATS"] == "1" and env["DO_NOT_TRACK"] == "1"
        assert env["PYTHONDONTWRITEBYTECODE"] == "1"
    for outside in ("/home/nobody/.cache", str(tmp_path / "elsewhere"), f"{v2}/cachex"):
        r = bash(f'v2_caches "{outside}"', V2=str(v2))
        assert r.returncode != 0 and "refused" in r.stderr


def test_unpacking_to_dev_shm_needs_the_memory_for_it():
    need = PACK_BYTES // 1024
    gb = 1048576

    def base(tmp, shm, mem_mb, serve_mb=65536):
        r = bash(f"v2_unpack_base {need} {tmp} {shm} {mem_mb} {serve_mb}")
        return r.stdout.strip() if r.returncode == 0 else "refused"
    assert base(need + 3 * gb, 100 * gb, 65536) == "/tmp"                 # room on local disk: no memory used
    assert base(4 * gb, 100 * gb, 74 * 1024) == "/dev/shm"               # the benches' 64 GB + 10 GB
    assert base(4 * gb, 100 * gb, 64 * 1024) == "refused"                # 64 GB alone: the pack would push it over
    assert base(4 * gb, need + gb, 200 * 1024) == "refused"              # /dev/shm too full


def test_startup_job_asks_for_the_pack_on_top_of_the_benches_memory():
    def mem_gb(name):
        line = next(ln for ln in (SOL / name).read_text().splitlines() if ln.startswith("#SBATCH --mem="))
        return int(line.split("=")[1].rstrip("G"))
    assert mem_gb("startup.sbatch") >= mem_gb("bench.sbatch") + 10
    s = (SOL / "startup.sbatch").read_text()
    assert "v2_unpack_base" in s and "SLURM_MEM_PER_NODE" in s and "df -Pk /dev/shm" in s


def test_several_engines_one_a_gpu():
    s = (SOL / "startup.sbatch").read_text()
    assert 'CUDA_VISIBLE_DEVICES=$i "$PY"' in s and '--label "$LABEL-g$i"' in s
    assert 'for pid in "${PIDS[@]}"; do wait "$pid" || FAILED=1; done' in s       # every engine's failure counts
    assert '$((65536 * PROCS))' in s                                                 # memory scales with engines
    assert '"${SLURM_GPUS_ON_NODE:-1}" -ge "$PROCS"' in s
