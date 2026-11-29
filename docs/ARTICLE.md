# The Price of a Millisecond

*Linus Tay*

People who build trading systems love to argue about the algorithm. This project
asks something plainer: **if you are slower than a rival, how much money do you
lose, and what does speed cost on AWS?**

I built a small market where two traders race for the same prize, ran it in
Python and in Rust, and checked the results against a formula. Here are four
charts and what each one says.

> **The two-minute version**
>
> 1. When a price jumps, a slow venue keeps showing the old price for a moment.
>    Whoever gets there first takes the difference. In my toy market, arriving at
>    the same time as a typical rival (1 ms) keeps only **30%** of the best possible
>    day. Around that speed, every extra tenth of a millisecond costs roughly
>    **$5,800 a day**.
> 2. Speed only pays inside a window. Below about **110 µs** you already keep 95%
>    of the prize, so going faster earns almost nothing. Above about **1.8 ms** you
>    keep under 5%, so it hardly matters how slow you are.
> 3. Rust ran the same loop **19 times faster** than Python. But a better algorithm
>    in plain Python with NumPy was **33 times faster than Rust**. The biggest
>    speed-up came from thinking, not from the language.
> 4. On AWS, *where* you put the machine buys almost all the speed for free: the
>    same $65-a-month instance goes from earning nothing (in another region) to
>    earning almost everything (in the same zone). But against a rival sitting
>    inside the exchange, only the most expensive setup earns anything at all.

Everything in this article comes from one command, `make all`, which rebuilds the
data, runs the tests, checks that Rust and Python agree to the last byte, and
redraws the charts. The numbers are in [results/summary.json](../results/summary.json).

---

## The toy market, in one paragraph

There is one share, quoted on two venues. The fast venue always shows the fair
price. The slow venue takes a moment to catch up. The fair price moves the way
Hull describes in *Options, Futures, and Other Derivatives*: **small random
wiggles all the time, plus occasional sudden jumps** (a "jump-diffusion"). Both
venues keep up with the wiggles. A jump leaves the slow venue showing an old,
wrong price for a couple of milliseconds. Two traders see this and race to buy
(or sell) at the stale price: **us**, with a fixed delay, and a **rival**, whose
delay is usually about 1 ms but varies. If we arrive first, and before the slow
venue fixes its price, we pocket the difference minus a fee. If not, our order
simply misses, which costs nothing.

One simulated trading day (6.5 hours) has **23,267 jumps**. **17,999** of them are
big enough to be worth chasing after fees, with an average prize of **$3.88**.
A trader who won every one of those races would make **$69,842** that day. That
"best possible day" is the yardstick for everything below.

> **Words used once and explained**
> - **Latency** or **delay**: the time between seeing something and your order
>   arriving. 1 ms (millisecond) = 1,000 µs (microseconds) = 1,000,000 ns (nanoseconds).
> - **Stale quote**: a price a venue is still showing after the market has moved.
> - **Tick**: the smallest price step, here one cent.

---

## Chart 1: what being slower costs you

![Profit per day falls from $69,842 at zero delay to $21,078 at 1 ms and almost zero by 3 ms](../results/chart1_profit_vs_delay.png)

**What it shows.** Each dot is one full simulated day, run at a different delay.
The orange line is a formula worked out on paper before looking at the dots.

| Our delay | Profit that day | Share of the best day |
|---|---|---|
| 0 ms | $69,842 | 100% |
| 0.5 ms | $50,106 | 72% |
| 1 ms (the rival's typical delay) | $21,078 | 30% |
| 2 ms | $2,030 | 3% |

**So what.** Being "about as fast as the rival" is not good enough. It keeps 30%,
not 50%, because two clocks are running against you: the rival, and the slow
venue fixing its price. Between 0.5 ms and 1 ms, each extra 0.1 ms of delay costs
about $5,800 a day ($29,028 lost over 0.5 ms).

> **Maths box: the chance of winning a race**
>
> We win if our delay L is shorter than the rival's delay R **and** shorter than
> the time D the stale price survives. In the model, R is lognormal (median
> m = 1 ms, spread s = 0.5) and D is exponential (mean τ = 2 ms), independent of
> each other, so
>
>     P(win | L) = P(R > L) · P(D > L)
>                = [1 − Φ((ln L − ln m) / s)] · e^(−L/τ)
>
> where Φ is the standard normal curve. Expected profit for the day is
> P(win | L) times the total prize on offer, $69,842.
>
> **Check against the simulation** (17,999 races at each delay):
>
> | Delay | Win rate, simulated | Win rate, formula |
> |---|---|---|
> | 0.1 ms | 95.4% | 95.1% |
> | 0.5 ms | 71.7% | 71.4% |
> | 1 ms | 30.5% | 30.3% |
> | 2 ms | 2.9% | 3.0% |
>
> The gaps are the size you would expect from chance in 17,999 races. A test in the
> repo fails if they drift further than that.
>
> **The price model.** Between jumps, the log-price moves by
> (−σ²/2 − λk)·Δt + σ·√Δt·Z, with σ = 30% a year, Z a standard normal draw,
> λ = 1 jump a second and k = E[J] − 1, the average jump. At each jump the price is
> multiplied by J, with ln J ~ Normal(0, 0.0005²), about 5 cents at $100. The
> −λk term cancels the jumps' average effect, so the price has no built-in trend.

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
- **Slower than about 1.8 ms**, you keep under 5%. Being 7 ms away or 110 ms away
  makes no difference: both earn nothing.

The useful engineering question is never "how do we get faster?" It is "which zone
are we in, and where does the rival sit?"

> **Maths box: why the curve flattens at both ends**
>
> For L much smaller than m, P(R > L) is almost 1 and e^(−L/τ) ≈ 1 − L/τ, so profit
> only falls by about L/τ: 0.5% at 10 µs. For L much larger than m, P(R > L) drops
> faster than any power of L (a lognormal tail), so there is nothing left to lose.
> The zone edges in the chart are where the simulated profit crosses 95% and 5%.

---

## Chart 3: Python vs Rust

![Python loop 44 ns per race, Rust loop 2.3 ns, Python with NumPy 0.069 ns](../results/chart3_python_vs_rust.png)

**What it shows.** The job behind charts 1 and 2: for 837 different delays, check
all 23,267 races and add up the winnings, which is 19.5 million race checks.
Three versions do it, and all three give **byte-for-byte identical answers**
(checked with a SHA-256 hash; speed numbers only count if they match).

| Version | Time for the whole job (median) | Per race checked |
|---|---|---|
| Python, plain loop | 850 ms | 44 ns |
| Rust, the same loop | 45 ms | 2.3 ns |
| Python + NumPy, a smarter algorithm | 1.4 ms | 0.07 ns (on average) |

**So what.** Rust made the same loop **19 times faster**. That is real, and it is
what most people expect. The surprise is the third bar: rethinking the job (sort
the races once by their deadline, then answer each delay with one lookup)
made plain Python **33 times faster than Rust**. The language was never the
bottleneck; the algorithm was.

There is a second lesson. Even the slow Python loop spends 44 *nanoseconds* per
race, and the race itself is decided in *hundreds of microseconds*. That is
thousands of times longer. In this market, the network decides who wins, not the
code.

> **Maths box: why the smarter version is so much faster**
>
> The plain loop does work proportional to (jumps × delays): 23,267 × 837 checks.
> The NumPy version notices that a race is won exactly when L < min(R, D). Sort
> the races by that deadline once (about n log n work), keep a running total of
> prizes from the largest deadline down, and each delay becomes one binary search:
> n log n + delays × log n. Same answer, far less work.

---

## Chart 4: what speed costs on AWS

![Profit per month at each AWS setup's delay, against what the setup costs](../results/chart4_aws_cost_vs_profit.png)

**What it shows.** Five ways to deploy on AWS, imagining the venue sits in US East
(N. Virginia). The black squares are what each setup costs a month (sourced
prices). The dots are what the toy trader would earn at that setup's delay, with
a rival at about 1 ms (blue) and with a rival sitting inside the exchange at about
10 µs (orange).

| Setup | One-way delay | AWS cost a month | Toy profit a month, rival at 1 ms | Toy profit a month, rival at 10 µs |
|---|---|---|---|---|
| Singapore region | about 110 ms | $75 | $0 | $0 |
| Ohio region | about 6.8 ms | $65 | $0 | $0 |
| Same region, other Availability Zone | about 0.4 ms | $65 | $1,162,592 | $0 |
| Same Availability Zone | about 0.05 ms | $65 | $1,434,416 | $825 |
| Same zone, cluster placement group, network-optimised instance | about 0.01 ms | $2,649 | $1,460,651 | $677,519 |

Delays and prices come from [research/aws_setups.csv](../research/aws_setups.csv),
with every source listed in [research/sources.md](../research/sources.md).

**So what.**

- **Location is almost free speed.** The first four setups use the same small
  instance and cost about the same, yet the delay falls about 2,000 times. Moving
  from Ohio to the right zone in Virginia takes the toy trader from $0 to over
  $1.4 million a month for **no extra cost**.
- **The last step costs real money.** The placement group setup costs $2,584 a
  month more to save 0.04 ms: about **$65,000 per millisecond saved**. Against the
  1 ms rival it earns about **$664,000 per millisecond saved**, so it still pays,
  but only because the toy's prizes are large.
- **The rival decides everything.** Against a rival inside the exchange, every
  ordinary setup earns roughly nothing, and even the fastest one keeps under half
  of the prize. The cloud cannot beat someone standing next to the exchange.

> **Maths box: the cost model**
>
>     monthly cost        = price per hour × 730 hours
>     monthly profit      = simulated day's profit × 21 trading days
>     cost per ms saved   = (cost of faster setup − cost of slower one) / ms saved
>     profit per ms saved = (profit of faster setup − profit of slower one) / ms saved
>
> Buy the faster setup when profit per ms saved is bigger than cost per ms saved.
> The "co-located rival" uses the same races with every rival delay divided by 100.

---

## Why this matters for architecture

Built on the jump-diffusion ideas from Hull, which I read cover to cover.

As a solutions architect, I find the lesson useful well beyond trading:

- **Find the race you are in before you optimise.** Chart 2 shows that speed only
  pays inside one window. Real markets are far tighter than my toy: on the London
  Stock Exchange the winner of a race typically beats the runner-up by **5 to 10
  microseconds** ([S2](../research/sources.md)). An AWS zone-to-zone hop of about
  400 µs ([S28](../research/sources.md)) is in a different league.
- **Physics sets a floor no code can beat.** Light in optical fibre covers about
  **204 km per millisecond** (derived from Corning's fibre data,
  [S13](../research/sources.md)). Chicago to New Jersey is 1,179 km, which takes
  light at least 3.93 ms ([S7](../research/sources.md)). Location beats languages.
- **Cheap wins first.** Placing the machine in the right zone and choosing the
  right algorithm cost nothing and gave the biggest gains here. A cluster
  placement group itself is free ([S23](../research/sources.md)); the expensive
  part is the large instance that comes with the benchmarked setup.
- **Speed trades against resilience.** A cluster placement group packs machines
  into one Availability Zone. That is fast, but it gives up the multi-zone
  failover AWS normally recommends ([S23](../research/sources.md)).
- **Fast needs brakes.** In 2012 a faulty release at Knight Capital sent more than
  4 million orders in 45 minutes and lost more than $460 million
  ([S33](../research/sources.md)). Any real system needs kill switches and limits
  before it needs another microsecond.

## Honest limits

This is a toy model, not a trading system, and the numbers should be read that way.

- **The profit levels are made up.** They come from my choice of parameters (one
  jump a second, 100 shares a trade, a 1 ms rival). Real prizes are much smaller
  and real races much tighter: the FCA study puts a typical race at about £2
  ([S2](../research/sources.md)). The shapes of the curves and the reasoning carry
  over; the dollar amounts do not.
- **The market is simplified.** One share, one rival, losers pay nothing, we can
  always unload at the fair price, and the slow venue's delay is random but well
  behaved. Real markets have queues, partial fills, many rivals, and losing races
  can cost money.
- **The AWS figures are estimates.** Prices come from price-tracking sites and need
  re-checking in the AWS console. The latency figures are vendor and customer
  claims, not guarantees, and two of them were halved from round-trip numbers. See
  the notes in [research/aws_setups.csv](../research/aws_setups.csv).
- **The benchmark ran on one cloud machine** (shared, 4 vCPUs). Absolute times will
  differ on other hardware; the ratios are the point.
- **Nothing here trades.** It is a simulation with generated data only.
