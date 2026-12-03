# Research: the real-world numbers behind the charts

The simulator is a toy. These are the real numbers it gets compared with: what
AWS charges, how fast AWS is, and what speed is worth in real markets.

- **Every figure has a source.** IDs such as [S1] point to [sources.md](sources.md).
- **Every figure is an estimate** for the year and market its source studied.
- **"Derived"** means we did arithmetic on sourced numbers, and the sum is shown.
- The same numbers are in [data/reference_figures.csv](data/reference_figures.csv) for the chart code.
- Longer notes with the detail are in [background/](background/). You do not need
  them to follow the project.

## 1. Numbers for chart 4: what speed costs on AWS

US East (N. Virginia), Linux, On-Demand. First collected 2026-11-29 from price-tracking
sites, then checked on 2026-12-03 against AWS's own Price List API (publication
date 2026-12-01). Every price matched. [S41]

| Instance | vCPU | Per hour | Per month (x730 h, derived) | Source |
|---|---|---|---|---|
| c7i.large | 2 | $0.08925 | $65 | [S41] |
| c7i.xlarge | 4 | $0.1785 | $130 | [S41] |
| c7i.2xlarge | 8 | $0.3570 | $261 | [S41] |
| c7i.metal-24xl (bare metal, no hypervisor) | 96 | $4.2840 | $3,127 | [S41] |
| c6in.24xlarge (network-optimised) | 96 | $5.4432 | $3,974 | [S41] |

**These are AWS's own list prices**, read from the AWS Price List API, the
machine-readable source behind the AWS pricing pages. [S41] AWS lists c7i.large at
$0.08925 an hour; earlier drafts rounded it to $0.0892, which changes no figure
in the article. Prices change, so the date matters.

Three facts that shape the chart:

- **Billing is per second**, with a 60-second minimum. [S22] A 20-minute
  benchmark on c7i.large costs about 3 cents (derived: $0.08925 x 20/60).
- **A cluster placement group is free.** It "packs instances close together
  inside an Availability Zone" and AWS recommends it for low network latency.
  "There is no charge for creating a placement group." [S23]
- **Bare metal is 48 times the price of c7i.large** (derived: $4.2840 / $0.08925),
  because it only comes in the 96-vCPU size.

### Deployment setups for chart 4, slow to fast

The chart code reads these from [aws_setups.csv](aws_setups.csv). The "venue" is
imagined to sit in US East (N. Virginia).

| Setup | Instance | Per hour | One-way delay to the venue | Sources |
|---|---|---|---|---|
| Far region (Singapore) | c7i.large | $0.1029 | about 110 ms | [S41][S39] |
| Nearby region (Ohio) | c7i.large | $0.08925 | about 6.8 ms | [S41][S39] |
| Same region, different Availability Zone | c7i.large | $0.08925 | about 0.4 ms | [S41][S28] |
| Same Availability Zone | c7i.large | $0.08925 | about 0.05 ms | [S41][S28] |
| Same zone, cluster placement group, network-optimised | c6in.16xlarge | $3.6288 | about 0.01 ms | [S41][S29] |

**The surprise in this table:** the first four rows cost the same or less as
you go down, while the delay falls by a factor of about 2,000. Almost all the
speed available on AWS comes from *where* you put the machine, and that is free.
The last step is the only one that costs real money: about 40 times the hourly
price for the final 0.04 ms.

Caveats, also written in the CSV: the inter-region figures come from a
third-party site that does not say whether they are one-way or round trip, so
they were treated as round trip and halved. The two same-region figures are a
customer's numbers quoted by AWS and are used as stated. The last row is a
vendor benchmark on a large instance: its 21 microsecond median round trip was
also halved. So three of the five delays are halved round trips. Treat the delays as order-of-magnitude
figures, which is all the chart needs.

### The formula for chart 4

```
cost per ms saved   = (monthly cost of B - monthly cost of A) / (latency of A - latency of B)
profit per ms saved = (simulated profit at B - simulated profit at A) / (latency of A - latency of B)
```

Buy the faster setup only if profit per ms saved is bigger than cost per ms saved.

Chart 4 takes its network delays from the published figures in
[aws_setups.csv](aws_setups.csv) (section 2 below) and leaves out the code's own
time, because chart 3 shows it is tiny by comparison. Changes that cost nothing
to run (Rust instead of Python, a placement group, pinning a CPU core) have a
cost per millisecond of zero, so they are worth trying before anything billed.

## 2. How fast AWS is, from published figures

| Path | Figure | Who says so | Source |
|---|---|---|---|
| Two servers in the same Availability Zone | about 50 microseconds | A trading firm, quoted by AWS | [S28] |
| Across Availability Zones | about 400 microseconds | Same | [S28] |
| AWS Local Zone to a stock exchange | about 1 millisecond | AWS | [S28] |
| Messaging round trip, two instances in a cluster placement group | median 21 µs, 99th percentile 32 µs | AWS and Aeron 2025 benchmark, published February 2026 | [S29] |
| Distance between Availability Zones | up to 100 km | AWS | [S18] |

AWS does not publish a guaranteed figure. These are the best public ones.

## 3. Six facts for "Why this matters for architecture"

1. **Light is the speed limit, and fibre is slower than light.** A signal in
   optical fibre covers about 204 km in a millisecond, 68% of the speed of light
   in a vacuum. (Derived from the fibre's group index of 1.4679 [S13].) In one
   microsecond it covers about 204 metres. In one nanosecond, about 20 cm.
2. **Distance sets a floor no code can beat.** Chicago's futures market and New
   Jersey's stock market are 1,179 km apart. Light needs 3.93 ms for that. [S7]
   The best radio link does it in 3.982 ms, within about 1.3% of the limit. [S15]
3. **Real races are won by millionths of a second.** On the London Stock
   Exchange the winner typically beats the runner-up by 5 to 10 microseconds. The
   average race is worth about £2, and there are about 537 a day in each large
   stock. [S2]
4. **Small prizes add up.** The same study puts the total at about £60 million a
   year in UK shares and about $5 billion a year across world stock markets. [S1][S2]
5. **Speed does not grow the prize. It decides who gets it.** Between 2005 and
   2011 one well-studied opportunity went from lasting a median of 97 ms to 7 ms,
   while the profit per opportunity stayed flat. [S4] A fibre cable reported to
   cost about $300 million was built to cut the Chicago to New York round trip
   from 16 ms to 13 ms. [S4]
6. **Fast without brakes is dangerous.** In 2012 a faulty software release at
   Knight Capital sent more than 4 million orders in 45 minutes and lost the firm
   more than $460 million. [S33]

**The architecture lesson.** A cloud instance about 1 ms from an exchange is
roughly 100 times slower than the 5 to 10 microsecond margin that decides a real
race (derived from facts 3 and section 2). So the cloud cannot win that race at
any price, and the useful question becomes the one chart 2 asks: at what point
does more speed stop paying? Speed, cost and resilience pull against each other.
A cluster placement group is fast and free, but it lives in one Availability
Zone, so it gives up the multi-zone resilience AWS normally recommends. [S23]

## 4. Honest limits

- Most of the market evidence is from 2005 to 2016.
- The $5 billion figure is the authors' extrapolation from one exchange.
- The AWS latency figures are vendor and customer claims, not guarantees.
- The AWS prices are list prices on one date (2026-12-03), On-Demand, before any
  discount, tax or data-transfer charge.
- [sources.md](sources.md) lists what was looked for and not found.
