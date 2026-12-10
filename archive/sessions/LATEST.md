# Session log: the README restructured (2026-12-10 10:48 MST)

**By:** Ritik. Branch `trackA-nosol`, from `3843e40` (on `main`; CI run #6 passed). The daily:
[DAILY_2026-12-10](2026-12-10/DAILY_2026-12-10.md). The previous log: [1017](2026-12-10/2026-12-10_1017_ALL_readme-diagram-gif.md). The
results are frozen: the tag `results-freeze-2026-11-18` on `7e1fdc0`.

## 0. Input

Ritik: "do not put report material on the readme as link, at the start, and also need to structure the readme in a
better way." Acted on as his. The tag `v1.0.0` waits for this commit's CI, so that the release has this README.

**Dated note (Dec 10, 10:48): documentation after the freeze. No frozen number, figure or verdict changed; no run.**

## 1. CI run #6

- Run `48606071289` on `3843e40` (the diagram and the animation) passed:
  - `make reproduce`: 60 of 60;
  - the tests: 1,096 passed, 107 skipped;
  - links and summaries pass.

## 2. The README

- **The header's links:**
  - "Report material" (`docs/paper/REPORT.md`) removed, and "Claims and evidence" with it.
  - Now: Read the report (PDF), Explore the project, Key results, How it works, Reproduce, Findings, Cite.
  - `CLAIMS.md` stays linked under Scope.
- **The order, for a reader:**
  1. Overview (the summary and the architecture diagram);
  2. Final report;
  3. Key results (the three-levels map, the table, the talk's matched numbers, what it means for deployment);
  4. How it works (the studies, the 26-second animation, rigour);
  5. Explore the project;
  6. Reproduce and run, three parts: the report's numbers in a minute; tests, figures and the report; from the
     runs, with why the runs aren't here;
  7. Scope (what's new, limitations);
  8. Repository layout;
  9. Team, with AI use;
  10. How to cite;
  11. License;
  12. Acknowledgments;
  13. Where to read next.
- **Wording changed:**
  - the Quick start's pip and pytest commands became the Makefile's (`make test`, `make figures`, `make report`),
    and the demo's rebuild is kept;
  - the fresh-clone timing is today's (`make setup` 23 s with no pip cache, `make reproduce` 0.2 s);
  - the layout table no longer says "Report material", and names the submitted PDF and `docs/figures/`;
  - the course badge points at `#team`.
- **Checked:** every other line of the old README is in the new one (a line-by-line comparison). `check_links`: 0
  broken.

## 3. Checks before the commit

- `check_links`: 0 broken.
- The 108 tests that read these files pass: links, hygiene, paths, submission, the animation, the Gantt.
- The README changed only in its text and order; no code changed since the full suite's 1,539 passed (10:35).
