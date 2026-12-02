# One command: `make all` builds Rust, runs every test, regenerates the data,
# checks Rust against Python, benchmarks both and redraws the four charts.

PY ?= python3
export PYTHONPATH := $(CURDIR)/python

.PHONY: all setup rust test charts clean

all: setup rust test charts

setup:
	$(PY) -m pip install --quiet -r requirements.txt

rust:
	cargo build --release --quiet --manifest-path rust/Cargo.toml

test: rust
	cargo test --quiet --manifest-path rust/Cargo.toml
	cd python && $(PY) -m pytest -q

charts: rust
	$(PY) -m poam all
	@echo "Charts and numbers are in results/"

clean:
	rm -rf data rust/target results/*.png results/summary.json
