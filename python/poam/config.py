"""Every constant of the toy market, in one place (SPEC.md section 2).

Each value is a choice for a toy market, not an estimate of a real one.
"""

from pathlib import Path

SEED = 20261129
TRADING_DAY_S = 23_400  # 6.5 hours
TRADING_DAYS_PER_YEAR = 252

S0_CENTS = 10_000  # $100.00
SIGMA_ANNUAL = 0.20  # the small wiggles
JUMPS_PER_S = 1.0
JUMP_SIGMA = 0.00015  # about 1.5 cents at $100

HALF_SPREAD_CENTS = 1
SHARES = 100
FEE_CENTS = 30  # 0.3 cents a share

STALE_MEAN_NS = 2_000_000  # slow venue catches up after 2 ms on average
RIVAL_MEDIAN_NS = 1_000_000  # rival is usually about 1 ms
RIVAL_SPREAD = 0.5  # lognormal sigma of the rival's delay

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
RESULTS_DIR = ROOT / "results"
OPPS_STEM = DATA_DIR / "opportunities"
AWS_CSV = ROOT / "research" / "aws_setups.csv"
RUST_BIN = ROOT / "rust" / "target" / "release" / "poam-race"
