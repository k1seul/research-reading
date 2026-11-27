PYTHON ?= python3
PACK ?= papers/uniskill/pack.json

.PHONY: install pdf check test
install:
	$(PYTHON) -m pip install -r requirements.txt

pdf:
	$(PYTHON) scripts/build_pack.py $(PACK)

check:
	$(PYTHON) scripts/build_pack.py $(PACK) --validate-only

test:
	$(PYTHON) -m unittest discover -s tests -v
