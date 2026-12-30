PYTHON ?= python
RUFF ?= uvx --offline ruff@0.17.8

.PHONY: check doctor test lint docs

check: doctor lint docs test
	git diff --check
	git diff --cached --check

doctor:
	$(PYTHON) -m filmkit doctor
	$(PYTHON) -m filmkit doctor --graphics

docs:
	$(PYTHON) scripts/check_docs.py

test:
	$(PYTHON) scripts/check.py all --strict -v

lint:
	$(RUFF) check .
	$(RUFF) format --check .
