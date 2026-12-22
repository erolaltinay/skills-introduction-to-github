"""Pure decision rules: which coins are safe, which are worth buying, when to sell.

Safety rules fail closed: missing data is a reason to reject.
"""


def market_risk(c, cfg, now):
    """First market reason to reject the coin, or None."""
    if c.price <= 0:
        return "fiyat yok"
    if c.liquidity < cfg.min_liquidity_usd:
        return "dusuk likidite"
    if c.volume_h24 < cfg.min_volume_h24_usd:
        return "dusuk hacim"
    if not c.created_at or now - c.created_at < cfg.min_age_min * 60:
        return "cok yeni"
    if not cfg.min_fdv_usd <= c.fdv <= cfg.max_fdv_usd:
        return "piyasa degeri aralik disi"
    if c.liquidity / c.fdv * 100 < cfg.min_liq_to_fdv_pct:
        return "likidite degerine gore zayif"
    if c.sells_h1 < cfg.min_sells_h1:
        return "satis yok (honeypot suphesi)"
    return None


def contract_risk(report, pair, cfg):
    """First contract reason to reject the coin, or None. `report` is RugCheck's."""
    if not isinstance(report, dict):
        return "guvenlik raporu yok"
    if report.get("rugged"):
        return "rug olarak isaretli"
    token = report.get("token")
    if not isinstance(token, dict):
        return "guvenlik raporu eksik"
    if token.get("mintAuthority") or report.get("mintAuthority"):
        return "yeni coin basilabilir"
    if token.get("freezeAuthority") or report.get("freezeAuthority"):
        return "cuzdan dondurulabilir"
    if (report.get("transferFee") or {}).get("pct"):
        return "transfer vergisi var"
    if any(r.get("level") == "danger" for r in report.get("risks") or []):
        return "RugCheck: tehlikeli"
    score = report.get("score_normalised")
    if score is None or score > cfg.max_rugcheck_score:
        return "RugCheck puani kotu"
    if (report.get("totalHolders") or 0) < cfg.min_holders:
        return "az sahip"

    holders = report.get("topHolders")
    if not holders:
        return "sahip dagilimi bilinmiyor"
    known = report.get("knownAccounts") or {}

    def is_pool(h):
        return any((known.get(h.get(k)) or {}).get("type") in ("AMM", "LOCKER")
                   for k in ("address", "owner"))

    people = sorted((h.get("pct") or 0 for h in holders if not is_pool(h)), reverse=True)
    if sum(people[:10]) > cfg.max_top10_pct:
        return "ilk 10 cuzdan cok buyuk"

    market = next((m for m in report.get("markets") or [] if m.get("pubkey") == pair), None)
    locked = ((market or {}).get("lp") or {}).get("lpLockedPct")
    if locked is None or locked < cfg.min_lp_locked_pct:
        return "likidite kilitli degil"
    return None


def entry_score(c, cfg):
    """Momentum score, or None when there is no buy signal."""
    ratio = c.buys_m5 / max(c.sells_m5, 1)
    accel = c.volume_m5 * 12 / c.volume_h1 if c.volume_h1 else 0
    if not (cfg.min_change_m5_pct <= c.change_m5 <= cfg.max_change_m5_pct
            and cfg.min_change_h1_pct <= c.change_h1 <= cfg.max_change_h1_pct
            and c.buys_m5 >= cfg.min_buys_m5
            and ratio >= cfg.min_buy_sell_ratio
            and accel >= cfg.min_volume_accel):
        return None
    return min(ratio, 5) * min(accel, 5)


def exit_reason(cost, value, peak, held_min, cfg):
    if value <= cost * (1 - cfg.stop_loss_pct / 100):
        return "zarar-kes"
    if (peak >= cost * (1 + cfg.trail_start_pct / 100)
            and value <= peak * (1 - cfg.trail_gap_pct / 100)):
        return "kar-al (takip)"
    if held_min >= cfg.max_hold_min:
        return "sure doldu"
    return None
