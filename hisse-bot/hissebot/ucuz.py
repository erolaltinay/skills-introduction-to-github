"""Three cheapest shares; each is sold at a profit target and replaced by the next cheapest."""
import numpy as np
import pandas as pd

from .engine import eligible, latest_reports

SLOTS, REST_DAYS, STALE_DAYS = 3, 21, 10


def cheapest(d, day, rules, market):
    """Profitable shares, cheapest first by price/earnings and price/book together."""
    names = eligible(d, day, rules, market)
    rep = latest_reports(d, day, names, rules)
    cap = d.mcap.loc[day, rep.index]
    earn, book = rep.net_income / cap, rep.equity / cap
    ok = (earn > 0) & (book > 0) & (book <= rules.max_book_to_market)
    rank = (earn[ok].rank(pct=True) + book[ok].rank(pct=True)) / 2
    return list(rank.sort_values(ascending=False, kind="stable").index)


def rotate(price, pick, start, target, fee, cost_pct, capital, limit=None, count=SLOTS):
    """Each slot keeps its own money. Decide at a close, trade at the next close.

    `pick(day)` lists candidates, best first. A share is sold when its gain reaches `target`,
    after `limit` trading days, or at its last price once it stops trading.
    Returns the daily value and the closed and open positions.
    """
    filled, seen = price.ffill(), price.notna()
    index = price.index
    last = pd.DataFrame(np.where(seen, np.arange(len(index))[:, None], -1), index, price.columns).cummax()
    px_all, last_all = filled.to_numpy(), last.to_numpy()
    col = {t: i for i, t in enumerate(price.columns)}
    slots = [dict(cash=capital / count, t=None) for _ in range(count)]
    resting, nav, log = {}, {}, []
    for i in range(index.searchsorted(pd.Timestamp(start)), len(index)):
        px = px_all[i]
        for s in slots:                                        # orders given at the previous close
            if s.get("sell"):
                p = px[col[s["t"]]]
                gross = s["units"] * p
                s["cash"] += max(0.0, gross - fee - gross * cost_pct / 100)
                log.append(dict(hisse=s["t"], alis=index[s["i"]], satis=index[i], gun=i - s["i"],
                                getiri=p / s["px"] - 1, acik=False))
                resting[s["t"]] = i
                s.update(t=None, sell=False)
            if s.get("buy"):
                p = px[col[s["buy"]]]
                s.update(t=s["buy"], units=(s["cash"] - fee) / (1 + cost_pct / 100) / p, px=p, i=i, cash=0.0)
            s["buy"] = None
        nav[index[i]] = sum(s["cash"] + (s["units"] * px[col[s["t"]]] if s["t"] else 0) for s in slots)
        for s in slots:
            if s["t"]:
                c = col[s["t"]]
                s["sell"] = bool(px[c] / s["px"] - 1 >= target or (limit and i - s["i"] >= limit)
                                 or i - last_all[i, c] > STALE_DAYS)
        need = [s for s in slots if not s["t"] or s["sell"]]
        if need:
            held = {s["t"] for s in slots if s["t"]}
            free = (t for t in pick(index[i]) if t not in held and i - resting.get(t, -10**6) > REST_DAYS)
            for s in need:
                s["buy"] = next(free, None)
    for s in slots:
        if s["t"]:
            p = px_all[-1][col[s["t"]]]
            log.append(dict(hisse=s["t"], alis=index[s["i"]], satis=None, gun=len(index) - 1 - s["i"],
                            getiri=p / s["px"] - 1, acik=True))
    return pd.Series(nav), pd.DataFrame(log)
