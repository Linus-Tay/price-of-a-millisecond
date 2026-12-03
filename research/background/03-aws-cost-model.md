# 3. What speed costs: AWS prices, exchange fees, and a cost-per-microsecond model

**Short version:** on AWS, the cheapest latency improvements are free (placement
groups, pinning, better code) and the expensive ones (bigger or bare-metal
instances) buy very little extra speed. Real exchange co-location costs hundreds
of times more than a cloud instance. The model at the end turns any latency
improvement into one number, dollars per microsecond saved per month, that can be
compared directly with the extra profit the simulator reports.

Prices were collected on 2026-11-29 for US East (N. Virginia), Linux, On-Demand,
and checked against AWS's own Price List API on 2026-12-03. [S41]
**Prices change. Re-check them on the day of the final run.** See section 3.6 for
how each price was verified.

## 3.1 EC2 instance prices

The study uses compute-optimised Intel instances (the C7i family), because the
workload is single-threaded, CPU-bound and small in memory.

| Instance | vCPU | Memory | On-Demand per hour | Per day (x24) | Per month (x730 h) | Source |
|---|---|---|---|---|---|---|
| c7i.large | 2 | 4 GiB | $0.08925 | $2.14 | $65 | [S41] |
| c7i.xlarge | 4 | 8 GiB | $0.1785 | $4.28 | $130 | [S41] |
| c7i.2xlarge | 8 | 16 GiB | $0.3570 | $8.57 | $261 | [S41] |
| c7i.24xlarge | 96 | 192 GiB | $4.2840 | $102.82 | $3,127 | [S41] |
| c7i.metal-24xl (bare metal) | 96 | 192 GiB | $4.2840 | $102.82 | $3,127 | [S41] |
| c6in.24xlarge (network-optimised, 150 Gbit) | 96 | 192 GiB | $5.4432 | $130.64 | $3,974 | [S41] |

The per-day and per-month columns are derived from the hourly price.

Things a Solutions Architect would point out:

- **Billing is per second** with a 60-second minimum for Linux. [S22] A 20-minute
  benchmark on c7i.large costs about 3 cents (derived: $0.08925 x 20/60). The whole
  study can be run for less than the price of a coffee.
- **Bare metal costs the same per hour as the largest virtual size** in this
  family, but only comes in the 96-vCPU size. Getting rid of the hypervisor means
  paying for 96 vCPUs to use one or two. That is a 48x jump in price from c7i.large.
- **Spot prices are much lower** (for example about $0.02 per hour for c7i.large
  on the day checked [S20]) but Spot instances can be interrupted, so they are not
  suitable for timing measurements that need to finish undisturbed.
- **Commitments cut the price.** For the one instance where commitment prices were
  confirmed (c6in.24xlarge), a 1-year Savings Plan or Reserved Instance was listed
  at about 28% to 37% below On-Demand. [S21] This matters for a production
  system, not for a study that runs for hours.

## 3.2 Placement options and what they cost

| Option | What it does | Extra cost | Source |
|---|---|---|---|
| Cluster placement group | "Packs instances close together inside an Availability Zone." Recommended by AWS "for applications that benefit from low network latency". Cannot span Availability Zones. | None. "There is no charge for creating a placement group." | [S23] |
| Dedicated Instances | Your instances run on hardware not shared with other customers | $2 per hour per Region while at least one is running, plus the per-instance price | [S24] |
| Dedicated Hosts | You rent the whole physical server and control which cores your instances use | Billed per host per second (60-second minimum), "regardless of the quantity or the size of instances". Cannot be placed in a placement group. | [S23][S25] |
| Local Zones | AWS capacity placed in a metro area, closer to users or to an exchange | Paid for On-Demand, with Savings Plans or as Spot. No dollar price was found on the pages read. | [S26] |
| Outposts | AWS racks installed in your own or a third-party data centre | Not priced in the sources read | [S27] |

**Gap.** An hourly price for a C7i Dedicated Host could not be read from the AWS
pricing page (the table loads dynamically). It is left out instead of estimated.

## 3.3 Network latency figures AWS and its partners have published

AWS does not publish a guaranteed latency between two instances. These are the
public figures that exist. Note who is making each claim.

| Path | Published figure | Who says so | Source |
|---|---|---|---|
| Between servers in the same Availability Zone | about 50 microseconds | A trading firm (Proof Trading), quoted in an AWS blog | [S28] |
| Across Availability Zones in one Region | about 400 microseconds | Same | [S28] |
| Between Availability Zones, AWS's own wording | "single-digit millisecond latency" | AWS whitepaper | [S18] |
| AWS Local Zone to an exchange co-location facility | about 1 ms ("Local Zones are 1ms from Exchange collocation facilities") | AWS blog, 2022 | [S28] |
| Messaging round trip between two c6in.16xlarge in a cluster placement group, 100,000 messages a second, open-source Aeron | p50 21 µs, p99 32 µs, p99.9 46 µs | AWS and Aeron benchmark, 2026 | [S29] |
| Same test at 1,000,000 messages a second | p50 30 µs, p99 57 µs, p99.9 206 µs | Same | [S29] |
| Same test with kernel-bypass networking (paid Aeron Premium), 1,000,000 messages a second | p50 30 µs, p99 39 µs, p99.9 43 µs | Same | [S29] |
| Nasdaq's own matching system running on AWS Outposts inside its data centre | "low double-digit microsecond latency" end to end | Nasdaq, quoted by AWS, 2025 | [S27] |

What stands out:

- **The median barely moves; the tail does.** Going from 100,000 to 1,000,000
  messages a second moved the median from 21 to 30 microseconds but the p99.9 from
  46 to 206. Kernel bypass left the median unchanged at 30 and pulled the p99.9
  from 206 back to 43. This is why a benchmark should report p99 and p99.9 and
  not only an average: the tail is where engineering choices show up.
- **Same-AZ latency (about 50 µs) is still 5 to 10 times the margin of a real
  race** (5 to 10 µs, see note 1). And a Local Zone at 1 ms from the exchange is
  100 to 200 times that margin.
- AWS can measure this for you. Network Manager Infrastructure Performance
  publishes median round-trip latency between Regions, between Availability Zones
  and within one Availability Zone, in five-minute intervals. [S30]

## 3.4 What real co-location costs, for comparison

Nasdaq publishes its co-location and market-data fees in its rulebook and price
list. These are the list prices for its Carteret, New Jersey data centre.

| Item | Fee | Source |
|---|---|---|
| Cabinet, one-off installation | $3,850 | [S31] |
| Cabinet power, smallest option (2 x 20 A, 110/120 V) | $1,320 a month, plus $2,200 installation | [S31] |
| Cabinet power, large option (2 x 60 A, 208 V) | $6,864 a month | [S31] |
| Fibre connection to the exchange, 1 Gb | $2,750 a month | [S31] |
| Fibre connection to the exchange, 10 Gb | $11,000 a month | [S31] |
| Fibre connection to the exchange, 10 Gb Ultra (lower latency) | $18,500 a month | [S31] |
| Fibre connection to the exchange, 40 Gb | $22,000 a month | [S31] |
| Full order-book data, direct access (2026 price) | $3,340 a month per firm | [S32] |
| Using that data in a trading program instead of on a screen ("non-display"), per trading platform (2026 price) | $5,480 a month | [S32] |

**Derived, illustrative only.** A minimal real footprint of one cabinet's smallest
power option, one 10 Gb connection, direct data access and one non-display licence
comes to $1,320 + $11,000 + $3,340 + $5,480 = **about $21,100 a month** before
buying any servers, network cards, staff or regulatory registration. One c7i.large
is about $65 a month. That is a ratio of roughly 320 to 1.

Note the step from 10 Gb to 10 Gb Ultra: **$7,500 a month extra for the faster
version of the same link.** The exchange has put a public price on a small latency
improvement. The size of that improvement in microseconds is not stated in the
fee schedule read here, so no per-microsecond price is derived from it.

## 3.5 The cost-per-saved-microsecond model

This is the calculation the results section should use. It needs only numbers
that the benchmarks and the simulator produce, plus the prices above.

**Step 1. Cost of a change.** For any change from setup A to setup B:

```
extra_cost_per_month = monthly_cost(B) - monthly_cost(A)
microseconds_saved   = latency(A) - latency(B)        # use p99, not the mean
cost_per_us          = extra_cost_per_month / microseconds_saved
```

**Step 2. Value of a change.** From the simulator, run with each latency:

```
extra_profit_per_month = profit(latency B) - profit(latency A)
value_per_us           = extra_profit_per_month / microseconds_saved
```

**Step 3. Decision rule.** The change is worth buying only if
`value_per_us > cost_per_us`. Equivalently, `extra_profit > extra_cost`.

**Why p99.** A race is lost on the slow occasions, not the typical ones. A setup
with a good median and a bad tail loses the races that matter.

**Worked example of step 1, using real prices.** Moving from c7i.large to
c7i.metal-24xl costs $3,127 - $65 = $3,062 a month extra. If the benchmark showed
that this saved, say, 10 microseconds at p99, the cost would be about $306 per
microsecond per month. **The 10 microseconds is a placeholder to show the
arithmetic. The real figure must come from this project's own benchmark.**

**Free changes divide by zero cost.** A cluster placement group, CPU pinning,
avoiding memory allocation in the hot path, or a better data structure cost $0 a
month in infrastructure. Their cost per microsecond is zero (ignoring the
engineer's time), so they should always be tried before anything that is billed.
This is likely to be the surprising, well-supported result of the study: the
largest and cheapest savings come from how the code and placement are arranged,
not from the size of the machine.

**Three honest limits of the model**

1. Simulated profit is in simulated dollars. It shows the *shape* of the
   relationship (where the cliff is), not a forecast of real income.
2. The simulated competitor's speed is an assumption. Section 1 shows real
   competitors are within 5 to 10 microseconds of each other at the exchange, a
   level a cloud instance about 1 ms away cannot reach.
3. Engineering time is the largest real cost and is not in the AWS bill. Note 4
   returns to this.

## 3.6 How these prices were checked

- First pass, 2026-11-29: the AWS On-Demand pricing page was read, but its price
  tables load dynamically and did not appear in the text. The page did confirm
  per-second billing. [S22] Prices were taken from third-party trackers instead.
  [S20][S21][S38][S40]
- Second pass, 2026-12-03: every EC2 price in this folder was checked against
  AWS's own Price List API (offer file published 2026-12-01, prices effective
  2026-11-01), filtered to On-Demand, Linux, shared tenancy, no pre-installed
  software. [S41] All of them matched. The only difference is rounding: AWS lists
  c7i.large at $0.08925 an hour, which earlier drafts wrote as $0.0892.
- The c6in.16xlarge price used in chart 4 ($3.6288) was first derived as 32 x the
  c6in.large price. AWS lists it directly at the same figure.
- Prices change. Re-run the check on the day of any final publication.
