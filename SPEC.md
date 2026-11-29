# SPEC: The Price of a Millisecond

This document is the single source of truth. Every implementation (Python, Rust,
Java) is written from it. If two implementations disagree and this document does
not say which is right, the document is wrong and gets fixed first.

Plain-language companion: [docs/EXPLAINED.md](docs/EXPLAINED.md).

## 1. Scope

- Simulation only. Nothing here connects to a real venue or places a real order.
- All market data is generated from a seeded model (section 6).
- The question: for a latency-sensitive strategy, how does profit change as our
  latency rises, and is a slow strategy affected in the same way?

Non-goals: realistic exchange microstructure beyond what the question needs,
multi-asset portfolios, and live connectivity.

## 2. Glossary and units

| Term | Meaning |
| --- | --- |
| tick | Smallest price step. 1 tick = 0.01 currency units. All prices are integer ticks. |
| lot | Smallest quantity step. All quantities are integer lots. |
| pu | "PnL unit" = 1/10,000 of a tick. All cash, fees and PnL are integer pu. |
| ns | Nanosecond. All simulated times are integer ns since the start of the stream. |
| venue A | The fast, reference venue. Its quotes follow fair value immediately. |
| venue B | The slow venue. Its market maker refreshes quotes after a random lag. |
| stale quote | A venue B quote that no longer reflects venue A. |
| L | Our injected one-way latency from decision to order arrival at a venue. |
| L_c | The competitor's latency (from the moment A moves to its order arriving at B). |
| D | Venue B's refresh lag. |
| decision latency | Wall-clock time our code takes from receiving an event to returning its orders. Measured, never simulated. |

## 3. Data types

| Quantity | Type | Unit | Rule |
| --- | --- | --- | --- |
| Price | i64 | ticks | Converted from the float fair value once, in the generator, by round-half-to-even. Nothing downstream sees a float. |
| Quantity | u32 on the wire, i64 in arithmetic | lots | Orders must have qty > 0; qty = 0 is rejected. |
| Cash, fee, PnL | i64 | pu | See section 4. |
| Notional | i64 with checked multiply | pu | price x qty x 10,000. Overflow is a fatal error. |
| Simulated time | i64 | ns | Non-decreasing in the event file. |
| Measured latency | i64 | ns | Monotonic clock only. Never used in matching or PnL. |
| Order ID | u64 | none | Sequential from 1 in the order orders are created. |
| Venue, side, event type | u8 | enum | Values fixed in section 5. |

Python integers are unbounded, so the Python implementation asserts every
cash/position value stays inside the i64 range after each update. Rust uses
`checked_*` arithmetic; Java uses `Math.multiplyExact` / `Math.addExact`.

## 4. Arithmetic rules

- Integer only in the simulator, book, strategy, gateway and PnL.
- Buy fill of q lots at price p: `cash -= p * q * 10000 + fee_pu_per_lot * q`.
- Sell fill: `cash += p * q * 10000 - fee_pu_per_lot * q`.
- Mid in pu: `(bid + ask) * 5000` (exact, no rounding).
- Final PnL: `cash + position * mid_A_pu`, where `mid_A_pu` uses the last A quote.
- Integer division appears in one place only, the slow strategy's moving averages,
  and is avoided by cross-multiplying (section 9.2).
- Any overflow is a fatal error: the run aborts and produces no result.

## 5. Event file format

The generator writes two files:

- `events.bin`: a sequence of fixed 32-byte little-endian records, no header.
- `events.json`: the generator parameters, record count and the SHA-256 of
  `events.bin`. Every reader verifies the hash before replaying.

Record layout (32 bytes):

| Offset | Size | Type | Field |
| --- | --- | --- | --- |
| 0 | 8 | i64 | t_ns |
| 8 | 1 | u8 | type: 1 = A_QUOTE, 2 = B_QUOTE, 3 = COMP_ORDER |
| 9 | 1 | u8 | side: 0 = none, 1 = BUY, 2 = SELL (COMP_ORDER only) |
| 10 | 2 | u16 | reserved, 0 |
| 12 | 4 | u32 | qty: B_QUOTE size per side; COMP_ORDER quantity; 0 for A_QUOTE |
| 16 | 8 | i64 | p1: bid (A/B quotes) or limit price (COMP_ORDER) |
| 24 | 8 | i64 | p2: ask (A/B quotes), 0 for COMP_ORDER |

File order is the processing order. Records are sorted by `t_ns`, then by type
(A_QUOTE < B_QUOTE < COMP_ORDER), then by generation order.

## 6. Market model (generator only)

The generator is the only component allowed to use floating point or a
library random number generator. It runs once, in Python, and its output file is
the shared input for every language, so its float maths never has to match
across languages.

### 6.1 Fair value

Merton jump-diffusion with compensated drift (a martingale):

    dS/S = -lambda*k dt + sigma dW + (J - 1) dN,   ln J ~ N(mu_J, sigma_J^2),   k = exp(mu_J + sigma_J^2/2) - 1

Sampled exactly at each A update time, with Delta the gap since the previous update:

    ln S(t+Delta) = ln S(t) + (-sigma^2/2 - lambda*k) Delta + sigma sqrt(Delta) Z + sum_{i=1..N} Y_i
    Z ~ N(0,1),   N ~ Poisson(lambda*Delta),   Y_i ~ N(mu_J, sigma_J^2)

sigma is converted from annual to per-second using 252 days x 6.5 hours.

### 6.2 Venue A

A updates arrive as a Poisson process with rate `a_rate_hz`. At each update,
`mid = round_half_even(S / tick)`, and the quote is `bid = mid - h_a`,
`ask = mid + h_a`. An A_QUOTE record is written at every update, whether or not
the price changed (a real feed also repeats unchanged quotes).

### 6.3 Venue B (the lagged market maker)

Each A update whose mid differs from the previous A mid schedules a B refresh at
`t + D`, with `D ~ Exponential(mean = b_lag_mean_ns)`, rounded up to a whole ns
and at least 1. A refresh carries the mid of the A update that scheduled it. When
refreshes are applied in time order, one is dropped if a refresh scheduled by a
later A update has already been applied, so B never moves backwards. Each applied
refresh writes a B_QUOTE: `bid = mid - h_b`, `ask = mid + h_b`, size `b_size` on
both sides.

The first A update always schedules a B refresh, so B has a quote from the start.

### 6.4 The competitor

At each A update at time t, using B's quote as of t (only refreshes with time
strictly less than t count):

- if `A.bid - B.ask >= comp_theta`, and the competitor has not yet fired on this
  B quote's ask side, write a COMP_ORDER BUY at time `t + L_c`, limit `B.ask`,
  qty `b_size`;
- symmetrically for `B.bid - A.ask >= comp_theta` with a SELL at `B.bid`.

`L_c ~ LogNormal(ln(comp_median_ns), comp_sigma)`, rounded up, at least 1 ns.

### 6.5 Default parameters

| Parameter | Default | Note |
| --- | --- | --- |
| seed | 20261129 | numpy `default_rng(seed)` |
| duration_s | 3600 | 600 for benchmarks, 10 for golden tests |
| S0 | 100.00 | 10,000 ticks |
| tick | 0.01 | |
| sigma_annual | 0.30 | scenario, not a calibration |
| a_rate_hz | 500 | |
| jump_rate_hz | 2.0 | scenario |
| mu_J, sigma_J | 0, 0.0005 | jumps of about 5 ticks |
| h_a, h_b | 1, 1 tick | |
| b_lag_mean_ns | 1,000,000 | 1 ms mean refresh lag |
| b_size | 10 lots | |
| comp_theta | 2 ticks | |
| comp_median_ns | 100,000 | 100 us; varied in E6 |
| comp_sigma | 1.0 | lognormal shape |

Every value is a scenario for a synthetic market, not an estimate of a real one.

## 7. Order book (venue B)

- One limit order book with two sides. Price-time priority: best price first,
  then earliest arrival at that price.
- Resting orders are only the market maker's quotes. Our orders and competitor
  orders are immediate-or-cancel (IOC): they match what they can and the rest is
  cancelled. They never rest.
- On a B_QUOTE the market maker cancels all its resting orders, then adds a bid
  and an ask of `qty` at the new prices (bid first, then ask).
- An IOC BUY with limit p matches resting asks with price <= p, best first; a SELL
  matches bids with price >= p. Each fill is at the resting order's price.
- Invariants (property-tested): the book is never crossed (best bid < best ask
  when both exist); quantity is conserved (filled + cancelled + resting = added);
  no fill is worse than the IOC's limit; resting quantities are > 0.

Venue A has no book. An order arriving at A fills its full quantity at A's
current ask (BUY) or bid (SELL). This models A as a deep reference market.

## 8. Simulator and event loop

The simulator merges two queues:

1. File events, in file order.
2. Our in-flight orders, ordered by (arrival time, order ID).

At equal times, file events are processed first (we lose ties).

| Event | Action | Then |
| --- | --- | --- |
| A_QUOTE | Update A's quote | Strategy `on_market` |
| B_QUOTE | Market maker replaces its quotes | Strategy `on_market` |
| COMP_ORDER | IOC against B's book | Strategy `on_market` |
| Our order arrives at B | IOC against B's book, record our fills | Strategy `on_order_result`, then `on_market` |
| Our order arrives at A | Fill at A's quote, record the fill | Strategy `on_order_result` |

Orders returned by the strategy go to the gateway (section 10). Accepted orders
get `arrival = now + latency.delay(order)` and join the in-flight queue. Fill
reports reach the strategy at the arrival time (the return path is not delayed;
this is a stated simplification).

## 9. Strategies

Both strategies are pure functions of their inputs and their own state. They
never read a clock or do I/O.

### 9.1 Latency arbitrage (`arb`)

State: last A quote, last B top of book (price and size per side), position,
`pending_buy`, `pending_sell`.

On `on_market`:

- If not `pending_buy`, B has an ask with size > 0, and `A.bid - B.ask >= theta`:
  send BUY to B, limit `B.ask + delta`, qty `order_qty`; set `pending_buy`.
- If not `pending_sell`, B has a bid with size > 0, and `B.bid - A.ask >= theta`:
  send SELL to B, limit `B.bid - delta`, qty `order_qty`; set `pending_sell`.
- BUY is checked before SELL.

On `on_order_result` for a B order: clear the matching pending flag; if it filled
`x > 0` lots, send a hedge to A for `x` lots on the opposite side (SELL after a
BUY), flagged as a hedge, with `parent_id` = the B order's ID.

Defaults: `theta = 2`, `delta = 0`, `order_qty = 10`.

### 9.2 Slow control strategy (`slow`)

A moving-average crossover on A's mid, sampled every 100 ms of simulated time
(on the first A_QUOTE at or after each 100 ms boundary). With `F` = sum of the
last 10 sampled mids and `S` = sum of the last 50 (both in ticks, integer), once
50 samples exist:

- if `F * 50 > S * 10`, target position = +`slow_qty`;
- if `F * 50 < S * 10`, target = -`slow_qty`;
- otherwise target unchanged.

If target differs from position plus in-flight quantity, send one order to A for
the difference. Default `slow_qty = 10`.

## 10. Execution gateway and risk

The gateway assigns order IDs, then applies checks in this order. A rejected order
never reaches a venue, and the strategy gets `on_order_result` with zero fill at
the same simulated time.

1. qty > 0.
2. Kill switch: evaluated on every submit (hedges included), using the current
   A mid. It trips, permanently, when `cash + position * mid_A_pu < -max_loss_pu`.
   Once tripped, only hedge orders are accepted.
3. Position limit: `|position + signed in-flight qty + signed order qty| <= max_pos`
   (hedges exempt, since they reduce risk).
4. Rate limit: a non-hedge order is accepted only if fewer than
   `max_orders_per_s` accepted non-hedge orders have send times in
   `(now - 1e9, now]`.

Hedge orders skip checks 3 and 4 but still count towards check 1. Orders are
submitted in the order the strategy returns them; when an order is rejected, the
strategy's `on_order_result(order, 0)` runs immediately and any orders it returns
are appended to the end of the same submission queue.

Defaults: `max_pos = 50`, `max_orders_per_s = 100`, `max_loss_pu = 1,000,000,000`
(100,000 ticks), `fee_pu_per_lot = 3,000` (0.3 ticks per lot, taker, both venues).

## 11. Latency injector

`delay(order) = base_ns + jitter`, where jitter is 0 if `jitter_ns = 0`, otherwise
`splitmix64_next() % (jitter_ns + 1)`. The SplitMix64 state starts at
`latency_seed` (default 42) and advances once per accepted order, in order-ID
order. SplitMix64 is specified bit for bit:

    state = state + 0x9E3779B97F4A7C15          (mod 2^64)
    z = state
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9     (mod 2^64)
    z = (z ^ (z >> 27)) * 0x94D049BB133111EB     (mod 2^64)
    return z ^ (z >> 31)

## 12. Outputs and the canonical hash

Our fills, in the order they happen, each a 48-byte little-endian record:

| Size | Type | Field |
| --- | --- | --- |
| 8 | u64 | order_id |
| 8 | u64 | parent_id (0 if not a hedge) |
| 8 | i64 | t_ns |
| 8 | i64 | price (ticks) |
| 8 | i64 | fee (pu) |
| 4 | u32 | qty |
| 1 | u8 | venue (1 = A, 2 = B) |
| 1 | u8 | side (1 = BUY, 2 = SELL) |
| 2 | u16 | reserved, 0 |

Followed by a 56-byte footer: u64 fill count, i64 cash, i64 position,
i64 final PnL, u64 orders sent, u64 orders rejected, u64 B orders that got no fill.

**Canonical hash** = SHA-256 of fills followed by the footer. Two implementations
agree only if the hashes match exactly. Speed numbers from an implementation
that fails this are not reported.

Each run also writes a JSON summary with the same figures plus the run
configuration, so nothing in the results is hand-copied.

## 13. Determinism rules

- No wall-clock reads in the simulation path. The metrics module is the only
  reader of the clock.
- No hash-map iteration order may influence results. Book levels are kept in a
  sorted structure.
- All randomness after generation comes from SplitMix64 (section 11).
- Measured decision latency is never fed back into the simulation in hash-gated
  runs. "Realistic mode" (E5) adds a fixed per-language decision delay, chosen
  from the measured distribution, as a constant in `base_ns`, so it stays
  deterministic.

## 14. Measurement

- Clock: `time.perf_counter_ns` (Python), `std::time::Instant` (Rust),
  `System.nanoTime` (Java).
- For every event the harness records the wall time from handing the event to
  the simulator until the simulator, strategy and gateway return. Events that
  produce at least one order are flagged: that subset is tick-to-order latency.
- Raw latencies are written as i64 arrays and analysed by one shared Python
  reporter, so every language is summarised the same way.
- Warm-up: one full replay discarded. Then `reps` timed replays (default 30).
- Two modes:
  - **Flat out**: events processed back to back. Measures service time.
  - **Paced**: event i is due at `T0 + t_i / speedup`. Latency is measured from
    the due time, not the start of processing, so time spent queued behind a
    slow event counts. This avoids coordinated omission.
- Summary: p50, p99, p99.9 and max, each with a 95% bootstrap interval over the
  replays (10,000 resamples).
- CPU pinning with `taskset` when available; host details recorded with every
  result.

## 15. Tests required in every language

- Golden hash: the 10-second golden stream gives the hash in `golden/`.
- Order book unit tests and property tests (section 7 invariants).
- Risk checks: each limit rejects what it should and nothing else.
- Latency injector: the first 5 SplitMix64 outputs for seed 42 match section 11.
- Cross-language: CI runs all three implementations on the golden stream and the
  benchmark stream and compares hashes.
