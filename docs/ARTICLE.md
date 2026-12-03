# The Price of a Millisecond

*Linus Tay*

People who build trading systems love to argue about the algorithm. This project
asks something plainer: **if you are slower than a rival, how much money do you
lose, and what does speed cost on AWS?**

I built a small market where two traders race for the same prize. I ran it in
Python and in Rust, and checked the results against a formula. Here are four
charts and what each one says.

> **The two-minute version**
>
> 1. When a price jumps, a slow trading venue keeps showing the old price for a
>    moment. Whoever gets there first takes the difference. In my toy market,
>    being as slow as a typical rival (1 ms) keeps only **30%** of the best possible
>    day. Around that speed, every extra tenth of a millisecond costs about **$730 a
>    day**.
> 2. Speed only pays inside a window. Below about **110 µs** you already keep 95% of
>    the prize, so going faster earns almost nothing. Above about **1.8 ms** you keep
>    under 5%, so it hardly matters how slow you are.
> 3. Rust ran the same simple loop **11 times faster** than Python. But a better
>    algorithm made each language **hundreds of times faster** (930x in Python with
>    NumPy, 260x in Rust). The algorithm mattered more than the language.
> 4. On AWS, *where* you put the machine buys most of the speed for almost nothing.
>    The same $65-a-month machine earns $0 in Ohio and 96% of the best month in the
>    right Virginia zone. But against a rival sitting inside the exchange, only the
>    most expensive setup earns anything, and only 6%.

Everything here comes from one command, `make all`. It rebuilds the data, runs
the tests, checks that Rust and Python agree to the last byte, and redraws the
charts. Every number is in [results/summary.json](../results/summary.json).

> **Words used here**
> - **Venue**: a place where shares are bought and sold, such as a stock exchange.
> - **Latency** or **delay**: the time between something happening and your
>   order arriving. 1 ms (millisecond) = 1,000 µs (microseconds) =
>   1,000,000 ns (nanoseconds).
> - **Stale quote**: a price a venue is still showing after the market has moved.
> - **Co-located**: a trader whose computers sit in the exchange's own building.
> - **Availability Zone (AZ)**: one of the separate data centre groups inside an
>   AWS region, such as Virginia.
> - **Cluster placement group**: an AWS option that puts your machines physically
>   close together inside one zone, for a faster network between them.

---

## The toy market, in one paragraph

There is one stock, quoted on two venues. The fast venue always shows the fair
price. The slow venue takes a moment to catch up. The fair price moves the way
Hull describes in *Options, Futures, and Other Derivatives*: **small random
wiggles all the time, plus occasional sudden jumps**. This is called a
jump-diffusion. Both venues keep up with the wiggles, but a jump leaves the slow
venue showing an old, wrong price for a couple of milliseconds. Two traders see
this and race to buy (or sell) at the stale price: **us**, with a fixed delay, and
a **rival**, whose delay is usually about 1 ms but varies. If we arrive first, and
before the slow venue fixes its price, we pocket the difference minus a fee. If
not, our order simply misses, which costs nothing.

One simulated trading day (6.5 hours) has **23,267 jumps**. **7,826** of them are big
enough to be worth chasing after fees, with an average prize of **$1.12** for a
100-share trade. A trader who won every one of those races would make **$8,728**
that day. That "best possible day" is the yardstick for everything below.

---

## Chart 1: what being slower costs you

![Profit per day falls from $8,728 at zero delay to $2,635 at 1 ms and almost zero by 3 ms](../results/chart1_profit_vs_delay.png)

**What it shows.** The same simulated day, replayed with our delay set to 0 ms,
0.1 ms, 0.2 ms and so on up to 5 ms. Each dot is one replay. The orange line is the
formula from the maths box below.

| Our delay | Profit that day | Share of the best day |
|---|---|---|
| 0 ms | $8,728 | 100% |
| 0.5 ms | $6,304 | 72% |
| 1 ms (the rival's typical delay) | $2,635 | 30% |
| 2 ms | $254 | 3% |

**So what.** Being "about as fast as the rival" is not good enough. It keeps 30%,
not 50%, because two clocks run against you: the rival, and the slow venue fixing
its price. Between 0.5 ms and 1 ms, each extra 0.1 ms of delay costs about $730 a
day ($3,670 lost over that half millisecond).

> **Maths box: the chance of winning a race**
>
> We win if our delay L is shorter than the rival's delay R **and** shorter than
> the time D the stale price survives. In the model, R is lognormal (median
> m = 1 ms, spread s = 0.5) and D is exponential (mean τ = 2 ms), and the two are
> independent, so
>
>     P(win | L) = P(R > L) · P(D > L)
>                = [1 − Φ((ln L − ln m) / s)] · e^(−L/τ)
>
> where Φ is the standard normal curve. Expected profit for the day is P(win | L)
> times the total prize on offer, $8,728.
>
> **Check against the simulation** (7,826 races at each delay):
>
> | Delay | Win rate, simulated | Win rate, formula |
> |---|---|---|
> | 0.1 ms | 95.5% | 95.1% |
> | 0.5 ms | 72.2% | 71.4% |
> | 1 ms | 30.4% | 30.3% |
> | 2 ms | 2.9% | 3.0% |
>
> The gaps are within what 7,826 races would give by chance (at 0.5 ms one
> standard error is 0.5 points). A test in the repo fails if any gap is larger than
> four standard errors.
>
> **The price model.** Between jumps, the log-price moves by
> (−σ²/2 − λk)·Δt + σ·√Δt·Z. Here σ is 20% a year, converted to seconds over a
> 252-day, 6.5-hour trading year. Z is a standard normal draw, λ is one jump a
> second, and k = E[J] − 1 is the average jump. At each jump the price is
> multiplied by J, with ln J ~ Normal(0, 0.00015²), about 1.5 cents at $100. The
> −λk term cancels the jumps' average effect, so the price has no built-in trend.
> The jumps add about 36% a year of movement (√(λ·0.00015²·seconds per year)), for a
> total of about 41%, which is a volatile but not unusual stock. Only the jumps
> create races; the wiggles just move the price level between them.

---

## Chart 2: where speed stops mattering

![Profit stays near 100% below about 110 µs, collapses between 110 µs and 1.8 ms, and is near zero beyond](../results/chart2_where_speed_stops.png)

**What it shows.** The same curve on a log scale, from one microsecond to a tenth
of a second. Each step to the right is ten times slower.

**So what.** There are three zones, and only the middle one matters:

- **Faster than about 110 µs**, you already keep 95% of the prize. Spending money
  to go from 100 µs to 10 µs buys at most the last few percent.
- **Between about 110 µs and 1.8 ms**, the race is decided. This is where speed is
  worth paying for.
- **Slower than about 1.8 ms**, you keep under 5%. Being 14 ms away or 220 ms away
  makes no difference: both earn nothing.

The useful engineering question is never "how do we get faster?" It is "which
zone are we in, and where does the rival sit?"

> **Maths box: why the curve flattens at both ends**
>
> When L is much smaller than m, P(R > L) is almost 1 and e^(−L/τ) ≈ 1 − L/τ, so
> profit only falls by about L/τ: 0.5% at 10 µs. When L is much larger than m,
> P(R > L) shrinks faster than any power of L (a lognormal tail), so there is
> nothing left to lose. The zone edges in the chart are where the simulated profit
> crosses 95% and 5% of the best day.

---

## Chart 3: Python vs Rust

![Four versions: Python loop 33 ns per race, Rust loop 2.9 ns, NumPy 0.036 ns, Rust with the smarter algorithm 0.011 ns](../results/chart3_python_vs_rust.png)

**What it shows.** The job behind charts 1 and 2: for 837 different delays, check
all 23,267 races and add up the winnings. That is 19.5 million race checks. Four
versions do the job, and all four give **byte-for-byte identical answers**. This is
checked with a SHA-256 hash, a fingerprint of the output, and speed numbers only
count if the fingerprints match.

| Version | Time for the whole job (median of runs) |
|---|---|
| Python, simple loop | 650 ms |
| Rust, the same simple loop | 57 ms |
| Python + NumPy, smarter algorithm | 0.70 ms |
| Rust, the same smarter algorithm | 0.22 ms |

**So what.** Rust made the same loop **11 times faster**, which is what most people
expect. The bigger win came from rethinking the job. Sort the races by their
deadline once, and each delay becomes a single lookup. That made Python **930
times faster** and Rust **260 times faster**. With the smarter algorithm, Rust is
still about **3 times faster** than NumPy (a Python library whose number-crunching
runs as compiled C code). Both levers are real, but the algorithm was the bigger one.

> **Maths box: why the smarter version is so much faster**
>
> The simple loop does work proportional to jumps × delays: 23,267 × 837 checks.
> The smarter version uses the fact that a race is won exactly when
> L < min(R, D). Sort the races by that deadline once (about n·log n steps), keep a
> running total of prizes from the latest deadline down, and answer each delay with
> one binary search (about log n steps). Total: n·log n + delays·log n instead of
> n × delays. Same answer, far less work.

---

## Chart 4: what speed costs on AWS

![Toy profit per month at five AWS setups, against a 1 ms rival and a co-located rival](../results/chart4_aws_cost_vs_profit.png)

**What it shows.** Five ways to deploy on AWS, imagining the venue sits in US East
(N. Virginia). Our delay in the race is a **round trip**: the news of the jump
travels to us, then our order travels back. Our own code's time is left out
because, as chart 3 shows, it is tiny by comparison. Each bar is the toy profit
for a month (21 trading days) as a share of the best possible month ($183,292),
against a rival at about 1 ms (blue) and a co-located rival at about 10 µs (orange).

| Setup | Round-trip delay | AWS cost a month | Toy profit a month, rival at 1 ms | Toy profit a month, rival at 10 µs |
|---|---|---|---|---|
| Singapore region | about 220 ms | $75 | $0 | $0 |
| Ohio region | about 14 ms | $65 | $0 | $0 |
| Virginia, other zone | about 0.8 ms | $65 | $82,331 | $0 |
| Virginia, same zone | about 0.1 ms | $65 | $175,535 | $0 |
| Same zone, cluster placement group, network-optimised machine | about 0.021 ms | $2,649 | $181,749 | $11,838 |

Delays and prices come from [research/aws_setups.csv](../research/aws_setups.csv).
Every source is listed in [research/sources.md](../research/sources.md).

**So what.**

- **Location is almost free speed.** The first four setups use the same small
  machine and cost about the same, yet the delay falls about 2,000 times. Moving
  from Ohio to the right zone in Virginia takes the toy trader from $0 to 96% of the
  best month for **no extra cost**.
- **The last step costs real money and barely pays.** The placement-group setup
  costs $2,584 a month more to save 0.08 ms, which is about **$32,700 per millisecond
  saved**. Against the 1 ms rival it earns about **$78,700 per millisecond saved**
  ($6,214 a month). That pays, but only by a factor of about 2.4, on a toy market's
  prizes.
- **The rival decides everything.** Against a rival inside the exchange, every
  ordinary setup earns nothing. Even the fastest one keeps only 6% of the prize. The
  cloud cannot beat someone standing next to the exchange.

> **Maths box: the cost model**
>
>     race delay          = 2 × one-way network delay
>     monthly cost        = price per hour × 730 hours
>     monthly profit      = simulated day's profit × 21 trading days
>     cost per ms saved   = (cost of faster setup − cost of slower one) / ms saved
>     profit per ms saved = (profit of faster setup − profit of slower one) / ms saved
>
> Buy the faster setup when profit per ms saved is bigger than cost per ms saved.
> The co-located rival uses the same races, with every rival delay divided by 100.

---

## Why this matters for architecture

Built on the jump-diffusion ideas from Hull, which I read cover to cover.

As a solutions architect, I find the lesson useful well beyond trading:

- **Find the race you are in before you optimise.** Chart 2 shows that speed only
  pays inside one window. Real markets are far tighter than my toy. On the London
  Stock Exchange, the winner of a race typically beats the runner-up by **5 to 10
  microseconds** ([S2](../research/sources.md)). An AWS hop between zones of about
  400 µs ([S28](../research/sources.md)) is in a different league.
- **Physics sets a floor no code can beat.** Light in optical fibre covers about
  **204 km per millisecond** (derived from Corning's fibre data,
  [S13](../research/sources.md)). Chicago to New Jersey is 1,179 km, which takes
  light 3.93 ms even in a vacuum ([S7](../research/sources.md)), and about 5.8 ms
  in fibre. Location beats languages.
- **Cheap wins first.** Putting the machine in the right zone and choosing the
  right algorithm cost nothing, and gave the biggest gains here. A cluster placement
  group itself is free ([S23](../research/sources.md)). The expensive part is the
  large machine that the fastest benchmarked setup used.
- **Speed trades against resilience.** A cluster placement group packs machines
  into one Availability Zone. That is fast, but it gives up the backup in other
  zones that AWS normally recommends ([S23](../research/sources.md)).
- **Fast needs brakes.** In 2012 a faulty software release at Knight Capital sent
  more than 4 million orders in 45 minutes and lost more than $460 million
  ([S33](../research/sources.md)). A real system needs a kill switch (an automatic
  stop) and trading limits before it needs another microsecond.

## Honest limits

This is a toy model, not a trading system, and the numbers should be read that way.

- **The profit levels come from my settings.** One jump a second, 100 shares a
  trade, a 1 ms rival. The average prize of $1.12 is in the same range as the real
  study, which puts a typical race at about £2 ([S2](../research/sources.md)), but
  real races are far tighter. The shapes of the curves and the reasoning carry
  over; the dollar amounts do not.
- **The market is simplified.** One stock, one rival, losers pay nothing, we can
  always sell at the fair price afterwards, and the slow venue's delay is random but
  well behaved. Real markets have queues, partial fills (getting only part of the
  shares you asked for), many rivals, and losing a race can cost money.
- **The AWS latency figures are estimates.** The prices are AWS's own On-Demand
  list prices, checked against the AWS Price List API on 3 December 2026; they
  leave out discounts, tax and data transfer. The latency figures are vendor and
  customer claims, not guarantees. Three of the one-way figures were halved from round-trip
  numbers and are doubled back here; the two zone figures did not say which they
  were and are treated as one-way, so their round trips may be overstated by up
  to 2x. That moves those two bars, not the shape of the result. See the notes in
  [research/aws_setups.csv](../research/aws_setups.csv).
- **The benchmark ran on one shared cloud machine** with 4 virtual CPUs. Times will
  differ on other hardware, and from run to run by a few percent; the ratios are
  the point.
- **Nothing here trades.** It is a simulation with generated data only.
