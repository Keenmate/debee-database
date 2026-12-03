.PHONY: help setup update test sql check check-py check-sh check-ps1 list

# debee under development, not a copy: changes are tested as soon as they are saved
DEBEE_DIR ?= ../debee/postgresql
# implementation used by setup/update/test/sql: py | sh | ps1
IMPL ?= py

ifeq ($(IMPL),ps1)
DEBEE      = pwsh -NoProfile -ExecutionPolicy Bypass -File $(DEBEE_DIR)/debee.ps1
OPS        = -Operations
FILTER_ARG = -TestFilter
else ifeq ($(IMPL),sh)
DEBEE      = bash $(DEBEE_DIR)/debee.sh
OPS        = -o
FILTER_ARG = --test-filter
else
DEBEE      = python $(DEBEE_DIR)/debee.py
OPS        = -o
FILTER_ARG = --test-filter
endif

help:
	@echo "Usage: make [target] [IMPL=py|sh|ps1] [FILTER=name] [SCENARIO=name]"
	@echo ""
	@echo "Playground (this project, database debee_test):"
	@echo "  setup        fullService (recreate + pre-update + migrations + post-update)"
	@echo "  update       Run migrations"
	@echo "  test         runTests (FILTER=name for a subset)"
	@echo "  sql          Interactive psql session"
	@echo ""
	@echo "Scenario checks (databases debee_check_*):"
	@echo "  list         List scenarios"
	@echo "  check        All scenarios x all implementations (SCENARIO=name for one)"
	@echo "  check-py     Only debee.py   (also check-sh, check-ps1)"

setup:
	$(DEBEE) $(OPS) fullService

update:
	$(DEBEE) $(OPS) updateDatabase

test:
ifdef FILTER
	$(DEBEE) $(OPS) runTests $(FILTER_ARG) $(FILTER)
else
	$(DEBEE) $(OPS) runTests
endif

sql:
	$(DEBEE) $(OPS) execSql

list:
	python check.py --list

check:
	python check.py --debee-dir $(DEBEE_DIR) $(SCENARIO)

check-py:
	python check.py --debee-dir $(DEBEE_DIR) -i py $(SCENARIO)

check-sh:
	python check.py --debee-dir $(DEBEE_DIR) -i sh $(SCENARIO)

check-ps1:
	python check.py --debee-dir $(DEBEE_DIR) -i ps1 $(SCENARIO)
