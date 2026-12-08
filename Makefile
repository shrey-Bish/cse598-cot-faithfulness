# The report's commands (Dec 8): `make setup`, then `make reproduce`. `make help` lists the targets; REPRODUCE.md
# says what each checks. Every target prints the command it runs. Nothing here calls a model or launches a GPU job.

PYTHON ?= python3
VENV   := .venv
VPY    := $(CURDIR)/$(VENV)/bin/python
CODE   := cot-disclosure
REPORT := docs/paper/final_report
# make reproduce and make rerun need only the standard library: the .venv's Python if there is one, else $(PYTHON)
RPY    := $(if $(wildcard $(VENV)/bin/python),$(VPY),$(PYTHON))

.PHONY: help setup test reproduce figures report all rerun

help:
	@echo "make setup               a .venv with the CPU packages (requirements.txt minus torch, transformers, peft) and Chromium, as the CI"
	@echo "make test                the test suite, CPU only (the GPU-only tests skip)"
	@echo "make reproduce           recompute and check every number in the report from the tracked summaries"
	@echo "make figures             the paper's and the slides' figures from the summaries"
	@echo "make report              build $(REPORT)/report.pdf (needs pdflatex and bibtex)"
	@echo "make all                 setup, test, reproduce, figures, report"
	@echo "make rerun FINDING=F41   print a finding's rebuild and rerun commands (runs nothing)"

setup:
	$(PYTHON) -m venv $(VENV)
	grep -v -i -E '^(torch|transformers|peft)([^A-Za-z0-9_-]|$$)' $(CODE)/requirements.txt > $(VENV)/requirements-cpu.txt
	$(VPY) -m pip install --upgrade pip
	$(VPY) -m pip install -r $(VENV)/requirements-cpu.txt
	$(VPY) -m playwright install chromium

test:
	cd $(CODE) && $(VPY) -m pytest -q

reproduce:
	cd $(CODE) && $(RPY) tools/reproduce_key_results.py

figures:
	cd $(CODE) && $(VPY) tools/paper_figures.py
	cd $(CODE) && $(VPY) tools/slide_figures.py

report:
	@if command -v pdflatex >/dev/null 2>&1 && command -v bibtex >/dev/null 2>&1; then \
	  echo "cd $(REPORT) && pdflatex report && bibtex report && pdflatex report && pdflatex report"; \
	  cd $(REPORT) && pdflatex -interaction=nonstopmode -halt-on-error report >/dev/null && bibtex report >/dev/null \
	    && pdflatex -interaction=nonstopmode -halt-on-error report >/dev/null \
	    && pdflatex -interaction=nonstopmode -halt-on-error report >/dev/null && echo "wrote $(REPORT)/report.pdf"; \
	else \
	  echo "make report: pdflatex and bibtex not found (install TeX Live or MacTeX); skipped"; \
	fi

all: setup test reproduce figures report

rerun:
	@test -n "$(FINDING)" || { echo "usage: make rerun FINDING=F41"; exit 2; }
	$(RPY) $(CODE)/tools/reproduce_key_results.py --rerun $(FINDING)
