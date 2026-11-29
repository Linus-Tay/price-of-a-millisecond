# SPEC: The Price of a Millisecond

One question, asked simply: **if you are slower than a rival, how much money do you
lose, and what does speed cost on AWS?**

This file is the single source of truth for the model and the code. The
plain-English version is [docs/ARTICLE.md](docs/ARTICLE.md).

## 1. The toy market

- One asset, quoted on two venues: a **fast venue** that always shows the fair price,
  and a **slow venue** whose quote takes a moment to catch up.
- The fair price follows a **jump-diffusion**: small random wiggles all the time,
  plus occasional sudden jumps (the model in Hull, *Options, Futures, and Other
  Derivatives*, chapter on jump-diffusion). Both venues keep up with the wiggles.
  Only the jumps leave the slow venue's quote **stale**.
- After each jump, two traders race to the stale quote: **us**, with a fixed delay L,
  and a **rival**, whose delay varies from jump to jump.
- We win if we arrive before the rival *and* before the slow venue fixes its quote.
  A tie goes to the rival. The winner buys (or sells) the stale quote and makes
  the difference. The loser's order simply does not fill, so it costs nothing.

## 2. Parameters (python/poam/config.py)

| Name | Value | Meaning |
| --- | --- | --- |
| `SEED` | 20261129 | Seed for the generator |
| `TRADING_DAY_S` | 23,400 | One trading day, 6.5 hours |
| `S0_CENTS` | 10,000 | Starting price, $100.00 |
| `SIGMA_ANNUAL` | 0.20 | Size of the small wiggles (20% a year) |
| `JUMPS_PER_S` | 1.0 | Average number of jumps per second |
| `JUMP_SIGMA` | 0.00015 | Typical jump size, 0.015% (about 1.5 cents at $100); jumps add about 36% a year of movement |
| `HALF_SPREAD_CENTS` | 1 | Slow venue quotes 1 cent either side of its price |
| `SHARES` | 100 | Shares per trade |
| `FEE_CENTS` | 30 | Fee per trade (0.3 cents a share) |
| `STALE_MEAN_NS` | 2,000,000 | Slow venue fixes its quote after 2 ms on average |
| `RIVAL_MEDIAN_NS` | 1,000,000 | Rival's typical delay, 1 ms |
| `RIVAL_SPREAD` | 0.5 | How much the rival's delay varies (lognormal sigma) |

Every value is a choice for a toy market, not an estimate of a real one.

## 3. Generator (Python only, run once)

The only code that uses floating point or a library random number generator.
`numpy.random.default_rng(SEED)` draws, in this order:

1. Jump times: a Poisson process with rate `JUMPS_PER_S` over the day.
2. The fair price just before each jump, by stepping the log-price exactly from
   one jump to the next:
   `ln S <- ln S + (-sigma^2/2 - lambda*k) dt + sigma sqrt(dt) Z`, with
   `sigma = SIGMA_ANNUAL / sqrt(252 * 23,400)`, `k = exp(JUMP_SIGMA^2/2) - 1`.
3. Jump sizes: `ln J ~ Normal(0, JUMP_SIGMA^2)`; the price after the jump is `S * J`.
4. The slow venue's lag `D ~ Exponential(mean STALE_MEAN_NS)` for each jump.
5. The rival's delay `R ~ LogNormal(ln RIVAL_MEDIAN_NS, RIVAL_SPREAD^2)` for each jump.

Prices are rounded to whole cents (round half to even) and times to whole
nanoseconds (rounded up, at least 1). From then on everything is an integer.

For each jump, with `before` and `after` the rounded prices in cents:

    edge_cents = (|after - before| - HALF_SPREAD_CENTS) * SHARES - FEE_CENTS

This is the profit if we win. A jump with `edge_cents <= 0` is not worth taking.

## 4. Data file

`data/opportunities.bin`: one 24-byte little-endian record per jump,
`i64 edge_cents, i64 rival_ns, i64 stale_ns`.
`data/opportunities.json`: parameters, record count and the SHA-256 of the `.bin`.
Readers check the hash before using the file.

## 5. The race (the hot loop, in Python and Rust)

    profit(L) = sum over jumps of edge_cents,  for jumps where
                edge_cents > 0  and  L < rival_ns  and  L < stale_ns

`profit_curve(opportunities, delays)` returns one `i64` profit in cents per delay.
Two algorithms exist in each language: the simple loop above, and a sorted version
(sort the worthwhile races by `min(rival_ns, stale_ns)`, keep suffix sums, answer
each delay with a binary search). All four must return byte-identical arrays for
the same inputs; the check compares SHA-256 hashes of the output.

## 6. Closed-form check

With R lognormal and D exponential and independent, the chance we win a race is

    P(win | L) = [1 - Phi((ln L - ln RIVAL_MEDIAN_NS) / RIVAL_SPREAD)] * exp(-L / STALE_MEAN_NS)

and the expected profit for a day is `P(win | L)` times the total edge of the
profitable jumps. Chart 1 draws this curve over the simulated points.

## 6a. AWS setups (chart 4)

`research/aws_setups.csv` gives a one-way network delay per setup. Our race delay is
a round trip (the jump's news reaches us, then our order reaches the venue), so
`L = 2 x one_way_latency_ms`. Monthly cost is `usd_per_hour x 730`; monthly profit is
the simulated day's profit x 21 trading days. The "co-located rival" divides every
rival delay by 100 (integer division, at least 1 ns).

## 7. Types

| Quantity | Type | Unit |
| --- | --- | --- |
| Price, edge, profit | i64 | cents |
| Time, delay | i64 | nanoseconds |
| Counts | i64 | jumps |

A day's total profit is at most about 10^5 jumps x 10^5 cents = 10^10, far inside i64 (about 9 x 10^18). The
Rust code still uses `checked_add` so an overflow would stop the run, not wrap.

## 8. Code layout

| Module | Job |
| --- | --- |
| `config.py` | Every constant, and nothing else |
| `market.py` | Generates the jump-diffusion path and the opportunities |
| `store.py` | Writes and reads the data file, checks its hash |
| `race.py` | The hot loop: `profit_curve` (pure Python and NumPy versions) |
| `theory.py` | The closed-form P(win) and expected profit |
| `aws.py` | Reads the sourced AWS figures and works out cost against profit |
| `bench.py` | Times Python, NumPy and Rust on the same job |
| `charts.py` | Draws the four charts |
| `pipeline.py` | Runs everything in order and writes `results/summary.json` |
| `rust/` | `profit_curve` and `profit_curve_sorted` in Rust, plus a small command-line wrapper |

`make all` runs the whole thing from a clean clone.
