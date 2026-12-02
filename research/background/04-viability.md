# 4. Viability: what a real system would need, and when faster is not worth it

**Short version:** speed is only one line in the budget. A real trading system
also has to be safe when it goes wrong, visible while it runs, legal, and licensed
to use the data. Each of those adds cost and, usually, latency. For most
strategies the sensible answer is "fast enough", and this note explains how to
tell where that point is.

This project is a simulation. Nothing here is built or needed for it to run. The
purpose is to show what the simulation leaves out, honestly.

## 4.1 Reliability: what happens when the fast path fails

- **Fast links are fragile links.** Microwave is the fastest way between cities,
  and it fades in rain. One operator reported being down 1% of trading hours over
  two winter months, against a fibre competitor advertising 99.999% availability. [S14]
  A real design needs a slower fallback path and a rule for what the strategy does
  while it is on the fallback (usually: stop trading the latency-sensitive
  strategy).
- **A cluster placement group trades resilience for speed.** It "can't span
  multiple Availability Zones" [S23], so an outage of that one zone stops
  everything. The standard AWS advice of spreading across zones costs about 400
  microseconds per hop [S28], which is fatal for a latency race. This is a real
  architecture trade-off with no free answer: **you choose between being fast and
  being highly available, and a latency strategy has to choose fast.**
- **Replication costs microseconds.** In the AWS and Aeron benchmark, adding a
  three-node replicated cluster with disk persistence raised the median round trip
  from about 21 microseconds to about 95 at the same message rate. [S29] Safety
  against losing state has a measurable latency price.

## 4.2 Kill switches and risk limits

The best-known lesson is Knight Capital. On 1 August 2012 a faulty software
deployment sent more than 4 million orders into the market in 45 minutes while
trying to fill 212 customer orders. The firm lost more than $460 million. The SEC
later fined it $12 million in the first enforcement action under the market access
rule. The SEC found the firm had no adequate control at the point just before
orders left for the market, weak deployment and testing controls, and no written
procedures for responding to incidents. It also noted 97 automated warning emails
that nobody acted on. [S33]

Two points for this project:

1. The failure was not slowness. It was a fast system with nothing in front of it.
2. The warnings existed. Nobody was required to act on them. An alert that does
   not trigger an action is not a control.

What regulation expects (EU rules, used here as a concrete checklist; the US
market access rule covers similar ground):

| Requirement | Where it comes from |
|---|---|
| A kill switch: be able to "cancel immediately, as an emergency measure, any or all of its unexecuted orders" | MiFID II RTS 6, Article 12 [S34] |
| Pre-trade limits on every order: price collars, maximum order value, maximum order volume, maximum message rate | RTS 6, Article 15 [S34] |
| Real-time monitoring, with alerts "generated within five seconds after the relevant event" | RTS 6, Article 16 [S34] |
| Testing in an environment separated from production | RTS 6, Article 7 [S34] |
| Controlled, limited roll-out of new algorithms | RTS 6, Article 8 [S34] |
| A yearly self-assessment and validation | RTS 6, Article 9 [S34] |

**The latency cost of safety.** Every pre-trade check sits in the hot path between
decision and order. A large market-making firm says in its annual report that its
risk-management layer "adds a layer of latency to our process". [S35] For
exactly this reason, any risk checks should be counted inside the
measured decision latency: a benchmark that skips the risk checks is measuring a system
nobody would be allowed to run.

## 4.3 Observability: you cannot manage what you cannot time

- **Clocks.** EU rules require high-frequency traders to keep their clocks within
  100 microseconds of UTC and to timestamp at 1 microsecond granularity or better. [S36]
  (This figure is from a report on the draft rule and should be checked against
  the final text before being quoted in the article.) AWS describes its
  trading-oriented Outposts racks as using the Precision Time Protocol to
  synchronise systems "to nanosecond accuracy". [S27]
- **Measuring without slowing down.** Logging in the hot path adds latency and
  jitter. A sensible pattern for any benchmark is to record timestamps
  into pre-allocated memory and write them out after the run.
- **Report the tail.** Note 3 shows two setups with the same 30 microsecond
  median whose p99.9 were 43 and 206 microseconds. A dashboard that shows only
  the average would have missed that completely.
- **On AWS specifically.** Network Manager Infrastructure Performance gives median
  latency between and within Availability Zones in five-minute intervals. [S30]
  That is useful for spotting a bad day, and far too coarse to see a microsecond
  problem. Fine-grained timing has to be measured in the application.

## 4.4 Regulation

Not legal advice. These are the areas a real project would need a lawyer for.

- **Market access.** In the US, the market access rule (SEC Rule 15c3-5, adopted
  in 2010) requires brokers with access to the markets to have risk controls in
  place before orders are sent. Knight Capital was the first firm charged under
  it. [S33]
- **Algorithmic trading rules.** In the EU, MiFID II RTS 6 sets the organisational
  requirements listed above. [S34]
- **Market design is moving against pure speed.** IEX, approved by the SEC as a
  national exchange on 17 June 2016, delays every incoming and outgoing message by
  350 microseconds. [S19] The study in note 1 estimates that market designs which
  eliminate latency arbitrage would cut the cost of liquidity by 17%. [S1] A business built only on being
  first carries the risk that the rules change.
- **This project stays outside all of this** by being simulation-only with
  generated data. It places no orders and connects to no venue.

## 4.5 Data licensing

Real market data is not free to use in a trading program, and the fast version
costs more than the slow one.

- Exchanges sell direct feeds that are faster than the public consolidated feed.
  One study found the two feeds disagreed on price more than 120 million times in
  a year for just the 30 Dow stocks. [S12] A strategy on the slow feed is trading
  on stale prices by design.
- Nasdaq's full order-book feed costs $3,340 a month for direct access (2026
  price), plus $5,480 a month per trading platform to use it in a program instead
  of on a screen ("non-display" use), with further fees for redistribution. [S32]
- Passing the data on is a separate, charged licence: external distribution of
  the same feed is listed at $4,230 a month (2026 price). [S32] Anyone planning
  to publish a dataset built from a licensed feed needs to read the exchange's
  data policy first.
- **This is why the study uses generated data.** A seeded stream of random price jumps
  costs nothing, can be published in full, and is reproducible by anyone. The
  trade-off is realism: generated data has only the features we put into it.

## 4.6 When a faster system is not worth paying for

Pulling the four notes together, faster is **not** worth it when any of these hold.

1. **Your edge lasts longer than your latency by a wide margin.** If a signal
   stays valid for seconds, saving microseconds changes nothing. Chart 2
   (where the curve flattens) shows the same idea from the other side.
2. **You cannot reach the front of the queue anyway.** Races are won by 5 to 10
   microseconds between a handful of firms [S1][S2], and research finds that
   *relative* rank is what pays [S11]. Moving from 10 ms to 1 ms while the winners
   are at tens of microseconds buys no additional wins. Spending in the middle of
   the pack is wasted. The value of speed is a cliff, not a slope.
3. **You are already at the physical limit.** On Chicago to New Jersey the best
   link is within about 1.3% of the speed of light (note 2). The next dollar
   there buys almost nothing.
4. **The cost per microsecond exceeds the value per microsecond.** This is the
   test in note 3. It is the only one of these five that needs the simulator's
   numbers.
5. **The speed removes a safety control.** After Knight Capital, a faster system
   with fewer checks is not a better system. [S33]

And faster **is** worth it, usually for free, when the saving comes from
engineering choices that cost nothing to run: placement, pinning, avoiding
allocation, choosing the right data structure, and removing work from the hot
path.

## 4.7 A Solutions Architect's summary of the trade-offs

| Goal | What pulls against it |
|---|---|
| Lowest latency | Single Availability Zone, no replication, minimal checks, bare metal, co-location |
| High availability | Multiple zones (about 400 µs per hop [S28]), replication (tens of microseconds [S29]) |
| Low cost | Small shared instances, cloud instead of co-location (about $65 a month against about $21,100 a month, note 3) |
| Safety and compliance | Pre-trade checks and monitoring in the hot path |
| Reproducible research | Generated data instead of licensed real data |

No design gets all five. This study picks low cost and reproducibility on
purpose, and measures what that choice gives up.
