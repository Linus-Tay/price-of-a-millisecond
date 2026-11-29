# 2. The scale of a millisecond, and the limit physics sets

**Short version:** nothing travels faster than light, and light in a glass fibre
travels at only about two thirds of that. Once you know the distance between two
markets, you know the smallest possible delay between them. The fastest real
networks are already within about 1% of that limit, which is why the remaining
competition is over microseconds inside the data centre.

## 2.1 Three units, three different worlds

| Unit | Size | How far light travels in a vacuum | How far a signal travels in optical fibre | What happens on this timescale |
|---|---|---|---|---|
| Millisecond (ms) | 1/1,000 of a second | about 300 km | about 204 km | A signal crossing between cities. A blink of an eye is a few hundred of these. |
| Microsecond (µs) | 1/1,000,000 of a second | about 300 m | about 204 m | A signal crossing a data centre campus. The margin that decides a real trading race. |
| Nanosecond (ns) | 1/1,000,000,000 of a second | about 30 cm | about 20 cm | A signal crossing a server. A handful of CPU instructions. |

**Derived.** These distances come from the speed of light, c = 299,792,458 metres
per second (an exact, defined constant), and from the group index of standard
telecom fibre, 1.4679 at the usual 1550 nm wavelength (Corning SMF-28e+
specification sheet [S13]). Speed in fibre = c / 1.4679, which is about 204,232 km
per second, or 68% of c.

A useful picture: one nanosecond is about the length of a ruler. A metre of extra
cable inside a data centre costs about 5 nanoseconds (derived: 1 m / 0.204 m per ns).

## 2.2 Why radio beats fibre

Light slows down in glass. Radio waves in air travel at almost the full speed of
light, because the refractive index of air is about 1.0003 compared with about 1.5
for glass. [S14] Fibre also has to follow roads, railways and rights of way, while
a chain of microwave towers can follow something close to a straight line.

So over long distances a microwave or millimetre-wave link is faster than fibre.
The price is capacity and reliability: radio carries far less data, and it fades
in heavy rain. One operator said its network "was down 1 per cent of the time
during trading hours" over two winter months in 2012 to 2013, while the fibre
competitor advertised 99.999% availability. [S14] Firms use radio for the few
bytes that matter most and keep fibre as the fallback.

## 2.3 Worked example: Chicago to New Jersey

US futures trade at CME's data centre in Aurora, Illinois. US shares trade in
three data centres in New Jersey (Carteret, Secaucus and Mahwah). The straight-line
distance from Aurora to Carteret is 1,179 km. [S7]

| Path, one way | Time | How we know |
|---|---|---|
| Light in a vacuum, straight line (the hard limit) | 3.93 ms | Stated in [S7]; also derived: 1,179 km / c |
| Best microwave network, May 2016 | 3.982 ms | Operator's published figure, measured rack to rack [S15] |
| Same network, July 2015 | 4.012 ms | [S16] |
| Fibre, if it could run in a perfectly straight line | 5.77 ms | Derived: 1,179 km x 1.4679 / c |
| Spread Networks fibre, 2010 (825-mile route) | about 6.5 ms | Half of the 13 ms round trip [S4]; [S7] gives 6.65 ms |
| Ordinary fibre routes before 2010 | about 8 ms | Half of the 16 ms round trip [S4]; [S7] gives 7.25 to 7.95 ms |

**What the table shows**

- In about six years the delay fell from about 8 ms to under 4 ms.
- By 2016 the best network was **about 49 microseconds, or 1.3%, above the speed
  of light in a vacuum** (derived: 3.982 ms minus 3.933 ms). There is almost
  nothing left to buy on this route.
- Improving from 4.012 ms to 3.982 ms, a gain of 30 microseconds on a 4 ms
  journey, was worth a press release. [S15][S16] That tells you how small the
  differences are that firms still pay for.
- Even a perfect straight fibre (5.77 ms) loses to microwave (3.98 ms). No amount
  of money spent on fibre can close that gap, because the limit is the glass.

The same operator quoted 370 microseconds round trip for the short hop between
Aurora and downtown Chicago in 2013. [S17] (That figure is from a summary of the
press release, not the full text.)

## 2.4 Other distances worth knowing

| Route | Distance or delay | Source |
|---|---|---|
| New York to London, fastest fibre cable (EXA Express, 2015) | 4,600 km of cable; 58.95 ms reported latency | [S8] |
| Same cable, physical lower bound | About 45 ms round trip (derived: 2 x 4,600 km x 1.4679 / c) | derived |
| Between AWS Availability Zones in one Region | "Many kilometres" apart, all within 100 km (60 miles) | [S18] |
| Lower bound for 100 km of fibre | About 0.49 ms one way, 0.98 ms round trip (derived) | derived |
| IEX exchange's deliberate delay ("speed bump") | 350 microseconds each way, applied to every order | [S19] |

The IEX row is a useful reminder that latency can be designed in on purpose. IEX
adds 350 microseconds to every message so that it can update its own prices before
a fast trader can pick off a stale one. That is a market-design answer to exactly
the race this project simulates.

## 2.5 How this maps to the project

**Network latency** (distance, set by physics and placement) and **decision
latency** (how long our code takes, set by engineering) are different things.
Over long distances physics dominates: a rewrite from Python to Rust that saves
20 microseconds is invisible next to a 4 ms link. Inside one data centre the
opposite is true, and the code path is what is left to compete on. That is a
concrete way to explain where language choice matters and where it does not.
