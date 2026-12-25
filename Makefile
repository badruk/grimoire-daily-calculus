CARGO_TARGET_DIR ?= target
export CARGO_TARGET_DIR

CARGO := $(shell command -v cargo 2>/dev/null || echo $(HOME)/.cargo/bin/cargo)
WASM := $(CARGO_TARGET_DIR)/wasm32-unknown-unknown/release/grimoire_daily_calculus.wasm
# Folder with checkouts of arechnitzer/CLP1 and arechnitzer/CLP2
CLP ?= $(CARGO_TARGET_DIR)/clp

.PHONY: build package test check problems headless

build:
	$(CARGO) build --release --target wasm32-unknown-unknown

package: build
	cp $(WASM) daily-calculus.bin
	python3 tools/package.py

test:
	$(CARGO) test

check:
	python3 tools/package.py --check

# Write data/problems.txt again from data/selection.txt and the CLP sources
problems:
	mkdir -p $(CLP)
	for b in CLP1 CLP2; do test -d $(CLP)/$$b || git clone --depth 1 https://github.com/arechnitzer/$$b $(CLP)/$$b; done
	python3 tools/clp.py $(CLP)

# Run the package in Grimoire's headless runner (GRIMOIRE_SRC, default ../grimoire-scribe, needs
# `make headless` built there); screenshots land in $(CARGO_TARGET_DIR)/shots
headless: package
	sh tools/headless.sh daily
	sh tools/headless.sh daily-classic
