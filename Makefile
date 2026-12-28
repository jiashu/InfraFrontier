PYTHON ?= python3
ROOT ?= .
CLI = $(PYTHON) infrafrontier --root "$(ROOT)"
.PHONY: test engineering-bootstrap specification-check architecture-check contract-test simulator-test hardware-test benchmark verify-change dashboard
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
	$(PYTHON) -m unittest tests.test_protocol -v
simulator-test:
	$(CLI) protocol examples/reference/pull.yaml
hardware-test benchmark:
	$(CLI) collect "$(CHECKOUT)" "$(PLAN)" "$(OUTPUT)" --environment $@
verify-change: specification-check architecture-check
	$(CLI) --actor-key "$(CI_KEY)" integrate "$(MANIFEST)"
dashboard:
	$(CLI) dashboard
