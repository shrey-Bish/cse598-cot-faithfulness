"""Tests never reach the network or wait on a real run:
- any real HTTP request fails (a test that needs one installs its own fake urlopen)
- each test gets its own request-slot lock files, so a live run holding the 4 real slots
  can't block a test
- the client's Voyager guards (catalog check, identity canary) are off unless a test turns
  them back on with fakes
- a test that reaches a GPU-only package (torch, transformers, peft) where it isn't installed is skipped, naming it
  (Dec 8: the CI workflow and a laptop install without them); where they are installed, every such test runs
- produced_or_skip: a test that reads produced data skips where that gitignored file is absent"""
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

GPU_ONLY = ("torch", "transformers", "peft")
MISSING_GPU = frozenset(m for m in GPU_ONLY if importlib.util.find_spec(m) is None)


def _skip_if_gpu_only(err):
    name = (getattr(err, "name", None) or "").split(".")[0]
    if name in MISSING_GPU:
        pytest.skip(f"needs {name}, a GPU-only package not installed here")


def _gitignored(path):
    return subprocess.run(["git", "-C", str(CODE), "check-ignore", "-q", str(path)], capture_output=True).returncode == 0


@pytest.fixture
def produced_or_skip():
    """produced_or_skip(fn, *args): fn's result; skipped if fn needs a gitignored file (produced data: results/...) that
    isn't on this machine (Dec 8: CI and a fresh clone). A missing tracked file still fails."""
    def run(fn, *a, **k):
        try:
            return fn(*a, **k)
        except FileNotFoundError as err:
            if err.filename and _gitignored(err.filename):
                pytest.skip(f"gitignored source not on this machine: {os.path.relpath(err.filename, CODE.parent)}")
            raise
    return run


@pytest.hookimpl(wrapper=True)
def pytest_runtest_setup(item):
    try:
        return (yield)
    except ModuleNotFoundError as err:
        _skip_if_gpu_only(err)
        raise


@pytest.hookimpl(wrapper=True)
def pytest_runtest_call(item):
    try:
        return (yield)
    except ModuleNotFoundError as err:
        _skip_if_gpu_only(err)
        raise


@pytest.fixture(autouse=True)
def _offline_and_isolated(monkeypatch, tmp_path):
    import urllib.request

    import client
    import common

    def no_network(*a, **k):
        raise AssertionError("a test tried to reach the network")
    monkeypatch.setattr(urllib.request, "urlopen", no_network)
    slots = tmp_path / "slots"
    slots.mkdir()
    monkeypatch.setattr(common, "_SLOTS", slots)
    monkeypatch.setattr(client, "GUARDS", False)
    monkeypatch.setattr(client, "HALT_FILE", tmp_path / "voyager_halted")
    monkeypatch.setattr(client, "_halted", None)
    monkeypatch.setattr(client, "_catalog_ok", set())
    monkeypatch.setattr(client, "_canary_at", {})
