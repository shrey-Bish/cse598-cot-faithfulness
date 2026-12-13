"""Research v2 (Dec 13, 2026; branch research-v2): a fix for tool deference, and the wider study.

The tracker is docs/research_v2/STATE.md. Raw outputs go to results/research_v2/ (gitignored); numbers-only summaries go
to docs/research_v2/results/.

  power.py     F's sample size from v1's E2 runs            ea.py         EA, its clustered bootstrap, F's rules
  draw.py      F's and E1's items (items/items_v2.json)     e2.py         v2's E2: scoring, corruption, items_e2.json
  methods.py   the decision logic of M1-M4, B5, B6          m1_build.py   M1's builder rules, M3b's targets
  f_runs.py    F's runs per system, wordings, prompts       f_report.py   F's read: parsed answers to F's numbers
  e1.py        E1's cells and wordings                      hooks.py      steering, probe features, masking (HF)
  probe.py     M4's probe (numpy)                           bench.py      the smoke check and throughput bench
  sol/         gate.py (run before every sbatch), accounts.conf, ledger.tsv, bench.sbatch

items/ holds ids and letters only, each file written once: items_v2.json (F's 80 validation and 160 test questions,
E1's 120) and items_e2.json (v2's E2: 40 validation and 120 test per dataset).
"""
