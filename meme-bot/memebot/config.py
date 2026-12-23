"""All tunable settings. Override any of them in a JSON file (--config)."""
import json
from dataclasses import dataclass, fields


@dataclass
class Config:
    # Account
    start_usd: float = 30.0
    position_pct: float = 95.0        # share of cash put into each trade
    max_drawdown_pct: float = 50.0    # stop trading when equity falls this far from its peak

    # Exits (all measured on net sale proceeds versus total cost)
    stop_loss_pct: float = 14.0
    trail_start_pct: float = 20.0     # trailing stop arms at this profit
    trail_gap_pct: float = 10.0       # and sells after this fall from the peak value
    max_hold_min: float = 45.0
    dead_route_min: float = 10.0      # no sell route for this long = total loss
    cooldown_min: float = 60.0        # do not re-enter a coin sooner than this

    # Market safety filters
    min_liquidity_usd: float = 50_000
    min_volume_h24_usd: float = 100_000
    min_age_min: float = 60
    min_fdv_usd: float = 200_000
    max_fdv_usd: float = 100_000_000
    min_liq_to_fdv_pct: float = 3.0
    min_sells_h1: int = 20            # nobody selling is a honeypot sign

    # Contract safety filters (RugCheck)
    max_rugcheck_score: float = 40    # normalised 0-100, higher is riskier
    min_lp_locked_pct: float = 80.0
    max_top10_pct: float = 30.0
    min_holders: int = 500

    # Execution safety filter: buy then immediately sell, from live quotes
    max_round_trip_loss_pct: float = 3.0

    # Entry signal
    min_change_m5_pct: float = 2.0
    max_change_m5_pct: float = 20.0
    min_change_h1_pct: float = 5.0
    max_change_h1_pct: float = 100.0
    min_buys_m5: int = 20
    min_buy_sell_ratio: float = 1.3
    min_volume_accel: float = 1.2     # 5m volume versus the hourly average pace

    # Simulated costs added on top of the quote
    network_fee_usd: float = 0.05     # per transaction
    extra_slippage_pct: float = 0.5   # price moving between quote and fill

    # Timing
    scan_every_s: float = 30
    monitor_every_s: float = 5
    discover_every_s: float = 180
    discover_pages: int = 5
    universe_ttl_min: float = 180
    safety_cache_min: float = 15

    @classmethod
    def load(cls, path=None):
        if not path:
            return cls()
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
        unknown = set(raw) - {f.name for f in fields(cls)}
        if unknown:
            raise ValueError(f"Bilinmeyen ayar: {', '.join(sorted(unknown))}")
        cfg = cls(**raw)
        cfg.validate()
        return cfg

    def validate(self):
        for f in fields(self):
            v = getattr(self, f.name)
            if isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0:
                raise ValueError(f"{f.name}: negatif olmayan bir sayi olmali")
        if not 0 < self.position_pct <= 100:
            raise ValueError("position_pct 0 ile 100 arasinda olmali")
        if not 0 < self.stop_loss_pct < 100:
            raise ValueError("stop_loss_pct 0 ile 100 arasinda olmali")
        if self.start_usd <= 0:
            raise ValueError("start_usd sifirdan buyuk olmali")
