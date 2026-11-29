# The Price of a Millisecond

Does execution speed earn money? A controlled latency study, in simulation only.

This project tests a simple hypothesis instead of assuming it: for latency-sensitive
strategies, profit falls as latency rises, while slower strategies are largely
unaffected. It looks for where the effect appears, where it does not, and what
speed costs.

The test bed is a two-venue latency-arbitrage simulator. Fair value follows a
jump-diffusion process, venue B's quotes lag venue A's, and our orders race a
competitor to the stale quote. A Python reference implementation and a compiled
port replay the same seeded event stream and must produce identical trades and
PnL before any speed number counts.

## Status

Design stage. `SPEC.md`, the implementations, results and the write-up will be
added once the design is agreed.

## Ground rules

- Simulation only: no live trading and no connection to real venues.
- Generated or public data only.
- No claim without a number, and every external figure labelled with its source.
