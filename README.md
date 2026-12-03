# The Price of a Millisecond

**If you are slower than a rival, how much money do you lose, and what does speed
cost on AWS?**

A small, honest simulation of two traders racing for the same stale price, built
in Python and Rust, checked against a closed-form formula, and costed against real
AWS prices. Simulation only: nothing here connects to a market.

**Read the article:** [docs/ARTICLE.md](docs/ARTICLE.md) (four charts, one page each).

| | |
|---|---|
| ![Chart 1](results/chart1_profit_vs_delay.png) | ![Chart 2](results/chart2_where_speed_stops.png) |
| ![Chart 3](results/chart3_python_vs_rust.png) | ![Chart 4](results/chart4_aws_cost_vs_profit.png) |

## Run it

You need Python 3.11+ and a recent Rust toolchain (1.87+, `cargo`). Then:

```
make all
```

That installs the Python packages, builds Rust, runs every test (Python and Rust),
regenerates the seeded market, checks that Rust and Python give byte-identical
answers, benchmarks them, and redraws the four charts into `results/`. It takes
under a minute after the first Rust build.

Other targets: `make test`, `make charts`, `make clean`.

## What's where

| Path | What it is |
|---|---|
| [SPEC.md](SPEC.md) | The model, the data format and the rules every implementation follows |
| [docs/ARTICLE.md](docs/ARTICLE.md) | The write-up |
| `python/poam/` | Python reference: `config`, `market`, `store`, `race`, `theory`, `aws`, `bench`, `charts`, `pipeline` |
| `python/tests/` | Unit tests, property tests (Hypothesis), the formula check, and the Rust-matches-Python check |
| `rust/` | The hot loop in Rust, with its own unit tests |
| [research/](research/) | Sourced real-world figures: AWS prices and delays, and facts about real latency races |
| `results/` | The four charts and `summary.json`, every number the article quotes |

## Design choices and trade-offs

- **Integers everywhere after generation.** Prices are whole cents and times whole
  nanoseconds, stored as 64-bit integers. Floating point appears only in the
  generator, which runs once and writes a file. That is what lets Python and Rust
  agree to the last byte. The cost: a little rounding when the price is turned
  into cents, done once, in one place (round half to even).
- **One generator, one file, one hash.** The seeded market is written to
  `data/opportunities.bin` with its SHA-256 in a JSON sidecar. Both languages
  refuse a file whose hash does not match. Neither language has to reproduce
  NumPy's random number generator.
- **Constants live in one module.** `python/poam/config.py` holds every parameter.
  Tests import it rather than repeating numbers, and build their own small inputs.
- **Small modules with one job each.** The market, the race, the formula, the AWS
  arithmetic, the benchmark and the charts do not know about each other. Only the
  benchmark reads a clock.
- **Python as the reference, Rust for the hot loop only.** Python is quicker to
  write and read, so it is the version everything is checked against. Rust gets
  only the loop that runs 19.5 million times, which is where compiled speed shows.
  The price is a second build system and a file-based hand-off between the two.
- **A simple loop and a smarter algorithm, in both languages.** The readable loop
  is the reference. The sorted version is hundreds of times faster but harder to
  check by eye, so it is tested against the loop on random inputs (Hypothesis in
  Python, a scrambled-input test in Rust) and every run checks all four outputs
  share one SHA-256.
- **A toy on purpose.** One asset, one rival, no queues. Small enough to explain in
  two minutes and to check against a formula. The limits are spelled out at the end
  of the article.

## Credits

The price model is the jump-diffusion model described in John C. Hull,
*Options, Futures, and Other Derivatives*.

## License

MIT. See [LICENSE](LICENSE).
