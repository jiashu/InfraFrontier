PYTHON ?= python3
.PHONY: qualify

ROOT ?= .
PROFILE ?= generic
CLI = $(PYTHON) infrafrontier --root "$(ROOT)"
.PHONY: test engineering-bootstrap specification-check architecture-check contract-test simulator-test example-transfer hardware-test benchmark verify-change dashboard
test:
	$(PYTHON) -m unittest discover -v
engineering-bootstrap:
	$(CLI) --owner-key "$(OWNER_KEY)" bootstrap "$(PROFILE)"
specification-check:
	$(CLI) validate
	$(CLI) trace
architecture-check:
	$(CLI) architecture
contract-test:
	$(PYTHON) -m unittest tests.test_generic tests.test_controls tests.test_engineering -v
simulator-test:
	$(CLI) collect "$(CHECKOUT)" "$(PLAN)" "$(OUTPUT)" --environment simulator
example-transfer:
	$(CLI) protocol examples/reference/pull.yaml
hardware-test benchmark:
	$(CLI) collect "$(CHECKOUT)" "$(PLAN)" "$(OUTPUT)" --environment $@
verify-change: specification-check architecture-check
	$(CLI) --actor-key "$(CI_KEY)" integrate "$(MANIFEST)"
dashboard:
	$(CLI) dashboard
qualify:
	$(CLI) qualify "$(ARCHIVE)" "$(MANIFEST_SHA256)" "$(PILOT)"
