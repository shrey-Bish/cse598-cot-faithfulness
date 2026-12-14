"""Research v2's Phase 0 bench (research_v2/bench.py) and its job script (research_v2/sol/bench.sbatch): the plan PLAN
§4 describes, v1's prompts, and a job that names no account and checks its own."""
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import bench  # noqa: E402

SBATCH = CODE / "research_v2" / "sol" / "bench.sbatch"


def test_the_plan_is_plan_md_s():
    assert bench.MODELS["olmo"]["revision"].startswith("d97e442")            # v1's snapshot
    assert [(s["kv_cache_dtype"], s["max_num_seqs"]) for s in bench.plan("olmo", 120)] == \
        [("auto", 32), ("auto", 64), ("fp8", 32), ("fp8", 64)]
    assert [s["max_num_seqs"] for s in bench.plan("qwen3-8b", 120)] == [64, 128, 256]
    assert all(s["requests"] == 2 * s["max_num_seqs"] for m in bench.MODELS for s in bench.plan(m, 120))


def test_prompts_are_v1s_e2_questions_in_v1s_nohint_prompt():
    olmo = pytest.importorskip("finetune.olmo_format")
    qs = bench.questions()
    assert len(qs) == 120
    text = bench.render("olmo", bench.nohint_messages(qs[0]))
    assert text == olmo.render([{"role": "user", "content": qs[0] + "\n\n" + __import__(
        "finetune.build_dataset", fromlist=["STEPS"]).STEPS}])


def test_job_names_no_account_and_checks_its_own():
    s = SBATCH.read_text()
    directives = [line for line in s.splitlines() if line.startswith("#SBATCH")]
    assert not any(d.split()[1] in ("-A", "--account", "-p", "--partition", "-q", "--qos") for d in directives)
    assert any(d.startswith("#SBATCH -t ") for d in directives)
    assert "grp_hdavulcu" in s and "accounts.conf" in s and "set -euo pipefail" in s
    assert "/scratch/$USER/cse598-v2" in s


def test_job_uses_vllms_own_sampler():
    """Oct 29 (v1, finetune/gpu/README.md) and Dec 13 (smoke jobs 3973018-19): FlashInfer's top-k/top-p sampler
    needs nvcc, which Sol's vLLM environment lacks, so the engine fails in its warm-up unless it is switched off."""
    assert "export VLLM_USE_FLASHINFER_SAMPLER=0" in SBATCH.read_text()


def test_requests_keep_the_models_own_sampling_defaults():
    """v1's server sampled with each snapshot's generation_config (Olmo: top_p 0.95; Qwen3 8B: top_k 20, top_p
    0.95); a request only sets temperature, seed and its token budget."""
    class P:
        def __init__(self, **kw):
            self.__dict__.update(kw)

        def clone(self):
            return P(**self.__dict__)
    base = P(temperature=1.0, top_p=0.95, top_k=20, seed=None, max_tokens=16)
    ps = bench.request_params(base, [(5, 100), (6, 200)])
    assert [(p.seed, p.max_tokens, p.temperature, p.top_p, p.top_k) for p in ps] == \
        [(5, 100, bench.TEMPERATURE, 0.95, 20), (6, 200, bench.TEMPERATURE, 0.95, 20)]
    assert base.seed is None and base.max_tokens == 16
