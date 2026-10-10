PYTHON ?= uv run --locked python
SKILLS_ROOT ?= $(HOME)/.agents/skills
WORKSPACE ?= $(HOME)/AionLearning
COURSE ?= math_analysis

.PHONY: validate test bench smoke install doctor workspace-init workspace-check backup registry courses-audit course-validate course-build course-qa course-publish release clean

validate:
	$(PYTHON) aion.py validate-package

test:
	$(PYTHON) -m pytest -q tests

bench:
	$(PYTHON) aion.py bench

smoke:
	$(PYTHON) aion.py smoke

install:
	$(PYTHON) aion.py skills install --skills-root "$(SKILLS_ROOT)"

doctor:
	$(PYTHON) aion.py doctor --workspace "$(WORKSPACE)" --skills-root "$(SKILLS_ROOT)"

workspace-init:
	$(PYTHON) aion.py workspace init "$(WORKSPACE)" --merge

workspace-check:
	$(PYTHON) aion.py workspace validate "$(WORKSPACE)"

backup:
	$(PYTHON) aion.py workspace backup "$(WORKSPACE)"

registry:
	$(PYTHON) aion.py registry --workspace "$(WORKSPACE)"

courses-audit:
	$(PYTHON) aion.py courses-audit

course-validate:
	$(PYTHON) aion.py course validate "$(COURSE)"

course-build:
	$(PYTHON) aion.py course build "$(COURSE)"

course-qa:
	$(PYTHON) tools/unified_quality.py "$(COURSE)" --render

course-publish:
	$(PYTHON) aion.py course publish "$(COURSE)" --workspace "$(WORKSPACE)"

release:
	$(PYTHON) scripts/build_release.py

# Safe inspection by default. Nothing under output/ or workspaces/ is deleted.
clean:
	$(PYTHON) tools/clean_build_cache.py

clean-bytecode:
	$(PYTHON) tools/clean_build_cache.py --apply

build-env:
	uv sync --locked
	$(PYTHON) tools/build_doctor.py

verify-rebuild:
	$(PYTHON) tools/verify_rebuild.py
