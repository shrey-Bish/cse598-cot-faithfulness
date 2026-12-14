"""Research v2, the startup measurements (research_v2/startup.py, sol/startup.sbatch, sol/pack_env.sh): the phases'
arithmetic, and the job script's rules (its account check, v2-only writes, vLLM's own sampler)."""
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
    for var in ("VLLM_CACHE_ROOT", "TORCHINDUCTOR_CACHE_DIR", "TRITON_CACHE_DIR"):
        assert f"{var}=$C/" in joined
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
