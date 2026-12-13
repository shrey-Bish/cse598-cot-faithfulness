# Research v2: a fix for tool deference, and the wider study

This is work after v1.0.0, on the branch `research-v2`. v1 (the tag `v1.0.0`, `main` and the frozen results) is
unchanged.

**Start with [`STATE.md`](STATE.md).** It gives the phase, what is running, what's next and the open questions.

| File or folder | What |
|---|---|
| [`STATE.md`](STATE.md) | The phase, the running jobs, the next steps, the open questions and the rules |
| [`COMPUTE.md`](COMPUTE.md) | The GPU budget, the Sol accounts and their limits, and every job's GPU-hours |
| [`RELATED.md`](RELATED.md) | Seven related papers: what each did and didn't do, and what our methods add |
| [`prereg/`](prereg/) | One pre-registration per experiment, committed before its first run |
| [`designs/`](designs/) | Method designs: prompts' structure, targets, training settings and unit-test plans |
| [`results/`](results/) | Numbers-only summaries, figures and a short results note after each phase |

**Raw outputs never come here:** runs, replies, probes and checkpoints stay on Sol's scratch and in
`cot-disclosure/results/research_v2/` (gitignored, refused by the pre-push hook).
