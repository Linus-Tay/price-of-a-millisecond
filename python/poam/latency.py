"""Latency injector (SPEC.md section 11)."""

from __future__ import annotations

MASK64 = (1 << 64) - 1


class SplitMix64:
    """SplitMix64, specified bit for bit so every language draws the same numbers."""

    def __init__(self, seed: int) -> None:
        self.state = seed & MASK64

    def next(self) -> int:
        self.state = (self.state + 0x9E3779B97F4A7C15) & MASK64
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK64
        return z ^ (z >> 31)


class LatencyInjector:
    """Adds simulated one-way network latency to each accepted order."""

    def __init__(self, base_ns: int, jitter_ns: int = 0, seed: int = 42) -> None:
        if base_ns < 0 or jitter_ns < 0:
            raise ValueError("latency must be non-negative")
        self.base_ns = base_ns
        self.jitter_ns = jitter_ns
        self.rng = SplitMix64(seed)

    def delay(self) -> int:
        if self.jitter_ns == 0:
            return self.base_ns
        return self.base_ns + self.rng.next() % (self.jitter_ns + 1)
