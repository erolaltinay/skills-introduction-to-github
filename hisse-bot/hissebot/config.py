"""Rules and costs. Fixed before any result was seen; do not tune them on the backtest."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Rules:
    holdings: int = 12
    keep_rank: int = 24            # a held share is sold only when it falls below this rank
    max_per_sector: int = 3
    rebalance_months: tuple = (2, 5, 8, 11)   # month ends, after most reports are out
    min_history_days: int = 260
    min_sector_size: int = 5       # smaller sectors are ranked against the whole market
    max_report_age_days: int = 550
    max_book_to_market: float = 4.0   # above this the share count is almost surely wrong
    stale_price_days: int = 10     # no price for this long = delisted, sold at last price


@dataclass(frozen=True)
class Market:
    name: str
    currency: str
    capital: float
    fee_per_trade: float           # fixed, in market currency
    cost_pct: float                # spread and slippage, percent of each trade
    top_by_turnover: int | None    # universe = most traded N shares at that date


MARKETS = {
    # Midas lists 1.5 USD per US order and no commission on Borsa Istanbul.
    "us": Market("ABD", "USD", 10_000, 1.5, 0.05, None),
    "bist": Market("Borsa Istanbul", "TRY", 400_000, 0.0, 0.25, 100),
}
START = "2012-01-01"
HOLDOUT = "2021-01-01"             # reported separately from the earlier years
