# 1. What latency is worth

**Short version:** the best public evidence says speed races in stock markets are
worth billions of dollars a year in total, but each individual race is worth a
couple of pounds and is decided by a few millionths of a second. Being faster does
not make the prize bigger. It only changes who collects it.

All figures below are estimates from the cited source, for the market and years
that source studied. Source IDs such as [S1] point to [sources.md](../sources.md).

## 1.1 The best direct measurement: the London Stock Exchange study

Most studies have to guess at speed races, because public market data only shows
the orders that succeeded. Aquilina, Budish and O'Neill got something better: the
London Stock Exchange's full message log, including the orders that arrived too
late and failed. That lets them see the losers of each race, not only the winner. [S1][S2]

| What they measured | Estimate | Source |
|---|---|---|
| Data | All messages for FTSE 350 stocks, nine weeks in autumn 2015, timestamps accurate to the microsecond | [S2] |
| How often races happen | About 537 a day per FTSE 100 stock, roughly one a minute | [S2] |
| Margin of victory | The winner typically beats the first loser by 5 to 10 microseconds | [S2] |
| Share of trading that happens in races | About 20% (the FCA summary says 22%) | [S1][S2] |
| Prize per race | A bit more than half a tick, about £2 | [S2] |
| "Latency arbitrage tax" (race profits divided by all trading volume) | 0.42 basis points (the NBER abstract rounds this to "roughly 0.5") | [S1][S2][S3] |
| Effect on trading costs | Removing these races would cut the cost of liquidity by about 17% | [S1] |
| Total at stake, UK shares | About £60 million a year | [S2] |
| Total at stake, world equity markets | About $5 billion a year (extrapolated from the UK result) | [S1][S2] |
| Who wins | The top 6 firms account for more than 80% of race wins and losses | [S1] |

**How to read this.** A basis point is one hundredth of one percent, so 0.42 basis
points means about 42 cents on every $10,000 traded. That sounds like nothing. But
it is charged on a very large amount of trading, which is how small change becomes
$5 billion.

**Limits.** The data is from one exchange in 2015. The global figure is an
extrapolation by the authors, not a measurement. The two summaries of the paper
quote slightly different rounded figures (20% vs 22%, 0.42 vs "roughly 0.5" basis
points), and both are shown above.

## 1.2 Speed does not grow the prize: the Chicago and New York study

Budish, Cramton and Shim studied two instruments that track the same thing, the
S&P 500 index: a futures contract traded in Chicago (ES) and a fund traded in New
York (SPY). When one moves and the other has not caught up yet, there is a brief
arbitrage opportunity. This is the same mechanism this repo simulates. [S4]

| What they measured | Estimate | Source |
|---|---|---|
| Value of this one arbitrage | On the order of $75 million a year | [S4] |
| How often it appears | About 900 to 1,000 times a day (the paper's introduction says "about a thousand"; its later table averages nearer 900) | [S4] |
| How long an opportunity lasted | Median of 97 ms in 2005, falling to 7 ms in 2011 | [S4][S5] |
| Profit per opportunity over the same years | Roughly constant, a median of about 0.08 index points per unit traded | [S4] |
| How closely the two prices move together over a full day | Nearly perfectly | [S4] |
| How closely they move together over 10 ms, and over 1 ms (2011) | Correlation of 0.0923 at 10 ms and 0.0073 at 1 ms, close to zero | [S4] |

The finding that matters most for this project, in the authors' words as quoted by
the Richmond Fed: "The arms race does not actually affect the size of the arbitrage
prize; rather, it just continually raises the bar for how fast one has to be to
capture a piece of the prize." [S5]

**Limits.** These figures come from the 2013 working-paper version, which was read
directly. The paper was later published in the Quarterly Journal of Economics
(2015) and some numbers may differ slightly in the final version. It covers one
pair of instruments, so $75 million is a floor for one trade, not a market total.

## 1.3 What firms actually paid for speed

The clearest sign of what latency is worth is what firms were willing to spend on it.

| Item | Estimate | Source |
|---|---|---|
| Spread Networks fibre cable, Chicago to New York, 2010 | Construction reported at about $300 million, for an 825-mile route | [S4][S6] |
| What that bought | Round trip cut from 16 ms to 13 ms | [S4][S5][S6] |
| Rent for access to the cable | Reported as up to $300,000 a month per firm | [S5] |
| Microwave networks that replaced it | Round trip cut to 10 ms, then 9 ms, then 8.5 ms | [S4] |
| Number of microwave networks licensed on the route | At least 15 by 2012 | [S7] |
| Cost of a microwave network | Estimated average capital cost of $8 million per link | [S7] |
| Total industry spend on this one route | Estimated to exceed $500 million including five years of running costs | [S7] |
| Transatlantic cable (Hibernia Express, now EXA Express), 2015 | 4,600 km, reported latency of 58.95 ms between New Jersey and London | [S8] |

**Derived, for scale.** Dividing the reported costs by the time saved gives a rough
price per millisecond on the Chicago to New York route:

- Fibre: about $300 million for 3 ms of round trip (16 ms to 13 ms), so about
  **$100 million per millisecond**. [S4]
- Microwave: about $8 million per network [S7] for a further 4.5 ms of round trip
  (13 ms to 8.5 ms) [S4], so about **$2 million per millisecond**.

These are crude. They combine a cost from one paper with timings from another and
ignore running costs. The point they make is solid though: the second technology
was roughly fifty times cheaper per millisecond and also faster. The biggest gain
came from a different idea (send the signal through air), not from spending more
on the same idea.

**Gap.** A build cost for the transatlantic cable is often quoted as $300 million.
That figure could not be confirmed in a source read for this study, so it is not
used here.

## 1.4 Evidence that speed differences change outcomes

- **Rain as a natural experiment.** Microwave links degrade in heavy rain or snow,
  which temporarily takes away the fastest traders' edge. Shkilko and Sokolov find
  that during these disruptions adverse selection and trading costs fall
  (Journal of Finance, 2020). An earlier presentation of the same work reported
  price impact down about 7%, effective spreads down about 7% and trade count down
  17.8% during heavy precipitation. Those percentages are from 2017 slides and may
  differ in the published paper. [S9][S10]
- **Rank matters, not absolute speed.** Baron, Brogaard, Hagströmer and Kirilenko
  find that "differences in relative latency account for large differences in HFT
  firms' trading performance", and that firms which improve their latency rank
  through co-location upgrades then perform better (Journal of Financial and
  Quantitative Analysis, 2019). [S11]
- **Slow public data.** Tivnan and co-authors compared the public consolidated
  feed with the exchanges' faster direct feeds for the 30 Dow stocks in 2016. The
  two disagreed on price more than 120 million times, and the authors put the
  "realized opportunity cost" at over $160 million for those 30 stocks in that
  year. [S12]

## 1.5 What this means for the simulation

| Real-world finding | What the simulation should be able to show |
|---|---|
| Races are won by 5 to 10 microseconds | Profit should depend on our latency *relative to the competitor's*, not on our latency alone |
| The prize per race is constant while the time window shrinks | Lower latency should raise the win rate, not the profit per win |
| A few firms win most races | Profit as a function of latency should look like a cliff near the competitor's speed, not a gentle slope |
| Past a certain delay, more delay costs nothing extra | The profit curve should flatten once we are reliably slower than the rival |

If the simulated profit curve has this shape, it matches the published evidence.
If it does not, that is worth explaining in the write-up.
