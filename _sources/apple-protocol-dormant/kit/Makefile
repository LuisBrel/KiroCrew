# Use the activated virtual environment; bootstrap refuses a global install.
PYTHON ?= python3
PYTHONPATH_VALUE := packages/apple-agents-core/src:packages/apple-agents-cli/src:apps/control-plane-api/src:packages/apple-project-generator/src:packages/knowledge-updater/src:packages/device-quality-lab/src
export PATH := $(CURDIR)/node_modules/.bin:$(PATH)
export PYTHONPATH := $(PYTHONPATH_VALUE):$(PYTHONPATH)

.PHONY: bootstrap doctor lint typecheck test test-integration evals demo api dashboard dashboard-build node-test backend-up backend-test apple-test swift-test security validate package clean

bootstrap:
	$(PYTHON) -c "import sys; assert sys.prefix != sys.base_prefix, 'Activate a virtual environment before bootstrap'"
	$(PYTHON) -m pip install -e ".[dev]"
	npm ci --no-audit --no-fund
	$(PYTHON) scripts/generate_catalog.py

doctor:
	$(PYTHON) scripts/doctor.py

lint:
	$(PYTHON) scripts/check_placeholders.py
	$(PYTHON) scripts/check_python_style.py

typecheck:
	$(PYTHON) -m compileall -q packages apps scripts tests
	node node_modules/typescript/bin/tsc -p apps/observability-dashboard/tsconfig.json --noEmit
	node node_modules/typescript/bin/tsc -p packages/secure-mcp-gateway/tsconfig.json --noEmit

test:
	$(PYTHON) -m pytest -q

test-integration:
	$(PYTHON) -m pytest -q tests/integration

evals:
	$(PYTHON) packages/agent-eval-lab/evals/run_evals.py

demo:
	$(PYTHON) -m apple_agents_cli demo

api:
	$(PYTHON) -m uvicorn control_plane_api.app:app --host 127.0.0.1 --port 8765

dashboard-build:
	node apps/observability-dashboard/build.mjs

dashboard: dashboard-build
	$(PYTHON) -m uvicorn control_plane_api.app:app --host 127.0.0.1 --port 8765

node-test:
	node scripts/run_node_tests.mjs

backend-up:
	@command -v docker >/dev/null || { echo "Docker unavailable; use packages/reference-backend/README.md mock mode"; exit 2; }
	docker compose -f packages/reference-backend/docker-compose.yml up -d

backend-test:
	cd packages/reference-backend && swift test

apple-test:
	$(PYTHON) scripts/test_apple.py

swift-test:
	cd packages/AppleProductCore && swift test
	cd packages/AppleProductUI && swift test
	cd packages/reference-backend && swift test

security:
	$(PYTHON) scripts/scan_secrets.py
	node --test packages/secure-mcp-gateway/tests/*.test.mjs

validate:
	$(PYTHON) scripts/validate_repository.py
	$(PYTHON) scripts/check_content_quality.py
	$(PYTHON) scripts/check_links.py

package:
	$(PYTHON) scripts/build_packages.py

clean:
	rm -rf .pytest_cache **/__pycache__ apps/observability-dashboard/dist packages/secure-mcp-gateway/dist docs/reports/runtime


.PHONY: integration-check app-kit-core-test app-kit-native-test
integration-check: test test-integration node-test typecheck lint validate
	$(PYTHON) app-kit/scripts/check_kit.py
	$(PYTHON) scripts/test_app_kit.py

app-kit-core-test:
	cd app-kit/starter/FieldBriefCore && swift test

app-kit-native-test:
	@test -n "$(SIMULATOR_ID)" || { echo "Provide SIMULATOR_ID for an explicit available iOS simulator"; exit 2; }
	$(PYTHON) app-kit/scripts/mac_validate.py generate --execute --trust-code
	$(PYTHON) app-kit/scripts/mac_validate.py test --execute --trust-code --simulator-id "$(SIMULATOR_ID)"
