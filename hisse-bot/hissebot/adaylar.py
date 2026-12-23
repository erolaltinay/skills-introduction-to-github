"""Candidate strategies. Rules and pass criteria are fixed in STRATEJILER.md."""

import numpy as np
import pandas as pd

from .config import HOLDOUT, MARKETS, START
from .engine import eligible, latest_reports, rebalance_dates, sector_rank
from .http import fetch
from .us import parse_prices

OUNCE = 31.1034768                 # grams
FUNDS = {"SPY": "SPY", "VEU": "VEU", "AGG": "AGG", "BIL": "BIL", "GLD": "GLD", "ALTIN_ONS": "GC=F"}
MONTHLY, QUARTERLY = tuple(range(1, 13)), (2, 5, 8, 11)


def fund_prices(folder):
    """Dividend-adjusted closes of the funds, from 2007 when the youngest of them starts."""
    out = {}
    for name, symbol in FUNDS.items():
        url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol.replace('=', '%3D')}"
               "?period1=1167609600&period2=4102444800&interval=1d&events=div%2Csplit")
        out[name] = parse_prices(fetch(url, folder, max_age_days=0.5))[0].adj
    return pd.DataFrame(out).sort_index()


def simulate(price, targets, capital, fee, cost_pct):
    """Hold target weights. `targets` maps a decision day to {asset: weight}; the trade happens at
    the next day's close and pays `fee` per order plus `cost_pct` percent of the traded value."""
    filled = price.ffill()
    units, cash, todo, nav, trades, costs = {}, capital, None, {}, 0, 0.0
    for day in filled.index[filled.index >= min(targets)]:
        px = filled.loc[day]
        if todo is not None:
            total = cash + sum(u * px[a] for a, u in units.items())
            orders = {a: todo.get(a, 0) * total - units.get(a, 0) * px[a] for a in {*todo, *units}}
            orders = {a: v for a, v in orders.items() if abs(v) > 1e-6 * total}
            bill = sum(fee + abs(v) * cost_pct / 100 for v in orders.values())
            # Costs are paid from the whole portfolio, so every position shrinks a little.
            units = {a: w * (total - bill) / px[a] for a, w in todo.items() if w > 0}
            cash = (total - bill) * (1 - sum(todo.values()))
            trades, costs, todo = trades + len(orders), costs + bill, None
        nav[day] = cash + sum(u * px[a] for a, u in units.items())
        todo = targets.get(day, todo)
    return dict(nav=pd.Series(nav), trades=trades, costs=costs)


def trend(price, days, risky, safe):
    """Faber: hold the index while it is above the average of its last 10 month-ends."""
    ends = price.ffill().loc[rebalance_dates(price.index, MONTHLY), risky]
    above = ends > ends.rolling(10).mean()
    return {d: {risky if above[d] else safe: 1.0} for d in days}


def yearly_return(price, day):
    past = price.ffill().loc[:day]
    return past.iloc[-1] / past.loc[:day - pd.DateOffset(months=12)].iloc[-1] - 1


def momentum_us(price, days):
    """Antonacci's global equities momentum."""
    out = {}
    for d in days:
        r = yearly_return(price, d)
        best = "SPY" if r.SPY >= r.VEU else "VEU"
        out[d] = {best if r.SPY > r.BIL else "AGG": 1.0}
    return out


def momentum_tr(price, days):
    return {d: {yearly_return(price, d)[["XU100", "ALTIN", "DOLAR"]].idxmax(): 1.0} for d in days}


def half(days, a, b):
    return {d: {a: 0.5, b: 0.5} for n, d in enumerate(days) if n == 0 or d.month == 12}


def not_expensive(d, day, names, rules, drop):
    """Shares outside the most expensive `drop` part of their sector by price to book value.

    Unknown, negative or clearly wrong book values do not pass.
    """
    rep = latest_reports(d, day, names, rules)
    ratio = rep.equity / d.mcap.loc[day, rep.index]
    ratio = ratio[(ratio > 0) & (ratio <= rules.max_book_to_market)]
    sectors = pd.Series({n: d.sector.get(n) or "?" for n in ratio.index}, dtype=object)
    rank = sector_rank(ratio.astype(float), sectors, rules.min_sector_size)
    return set(rank.index[rank > drop])


def calm(d, day, rules, market, count=20, drop=0):
    """Calmest half by 3-year volatility, then the strongest 12-1 month returns.

    With `drop`, that most expensive part of each sector is left out before the last step.
    """
    past = d.price.loc[:day, eligible(d, day, rules, market)]
    vol = past.iloc[-756:].pct_change(fill_method=None).std()
    quiet = vol.nsmallest(len(vol) // 2).index
    if drop:
        cheap = not_expensive(d, day, list(past.columns), rules, drop)
        quiet = [t for t in quiet if t in cheap]
    strength = (past[quiet].iloc[-22] / past[quiet].iloc[-253] - 1).dropna()
    return list(strength.nlargest(count).index)


def frame(name, d, funds):
    """Prices the index strategies need, in the market's own currency and calendar."""
    funds = funds.reindex(funds.index.union(d.price.index)).ffill()
    if name == "us":
        return funds.loc[funds.index >= funds.dropna().index[0]].drop(columns="ALTIN_ONS")
    fx, f = d.usdtry, funds.reindex(d.price.index)
    return pd.DataFrame(dict(XU100=d.benchmark, ALTIN=f.ALTIN_ONS * fx / OUNCE, DOLAR=f.BIL * fx))


def candidates(name, d, funds, rules, start=START):
    """Target weights of every candidate for one market, and the prices to value them with."""
    m, f = MARKETS[name], frame(name, d, funds)
    days = [x for x in rebalance_dates(f.index, MONTHLY) if x >= pd.Timestamp(start)]
    risky, safe, gold = ("SPY", "BIL", "GLD") if name == "us" else ("XU100", "DOLAR", "ALTIN")
    out = {"trend": (f, trend(f, days, risky, safe)),
           "momentum": (f, (momentum_us if name == "us" else momentum_tr)(f, days)),
           "yari": (f, half(days, risky, gold))}
    quarter = [x for x in rebalance_dates(d.price.index, QUARTERLY) if x >= pd.Timestamp(start)]
    picks = {x: calm(d, x, rules, m) for x in quarter}
    out["sakin"] = d.price, {x: {t: 1 / len(p) for t in p} for x, p in picks.items() if p}
    return out, f[risky]


def measure(nav, bills):
    """Yearly return, volatility, return above bills per unit of risk, worst fall."""
    nav = nav.dropna()
    r = nav.pct_change().iloc[1:]
    extra = r - bills.reindex(nav.index).ffill().pct_change().iloc[1:]
    years = (nav.index[-1] - nav.index[0]).days / 365.25
    return dict(yillik=((nav.iloc[-1] / nav.iloc[0]) ** (1 / years) - 1) * 100,
                oynaklik=r.std() * np.sqrt(252) * 100,
                oran=extra.mean() / extra.std() * np.sqrt(252),
                dusus=(nav / nav.cummax() - 1).min() * 100)


def judge(results):
    """Apply the pass criteria. `results[name][period]` holds `measure` output."""
    base = results["endeks"]
    margin = {}
    for k, r in results.items():
        edge = min(r[p]["oran"] - base[p]["oran"] for p in ("once", "sonra"))
        if k != "endeks" and edge > 0 and r["tumu"]["dusus"] > base["tumu"]["dusus"]:
            margin[k] = edge
    return sorted(margin, key=margin.get, reverse=True)


def run(name, d, rules, folder):
    m, funds = MARKETS[name], fund_prices(folder)
    plans, index = candidates(name, d, funds, rules)
    first = max(min(t) for _, t in plans.values())
    navs, info = {}, {}
    for k, (price, targets) in plans.items():
        r = simulate(price, {x: w for x, w in targets.items() if x >= first}, m.capital,
                     m.fee_per_trade, m.cost_pct)
        navs[k], info[k] = r["nav"], r
    navs["endeks"] = index.loc[first:navs["trend"].index[-1]]
    bills = funds.BIL.reindex(funds.index.union(d.price.index)).ffill()
    cut = pd.Timestamp(HOLDOUT)
    periods = dict(once=(first, cut - pd.Timedelta(days=1)), sonra=(cut, None), tumu=(first, None))
    results = {}
    for k, nav in navs.items():
        usd = nav / d.usdtry.reindex(nav.index).ffill() if d.usdtry is not None else nav
        results[k] = {p: measure(usd.loc[a:b], bills) for p, (a, b) in periods.items()}
    print(f"\n=== {m.name}: YENI ADAYLAR, {first:%Y-%m-%d} sonrasi, masraf dusulmus, dolar bazinda ===")
    rows = [[p, k, *(round(results[k][p][c], 2 if c == "oran" else 1)
                     for c in ("yillik", "oynaklik", "oran", "dusus"))]
            for p in periods for k in navs]
    print(pd.DataFrame(rows, columns=["donem", "aday", "yillik %", "oynaklik %", "risk orani",
                                      "en buyuk dusus %"]).to_string(index=False))
    for k, nav in navs.items():
        extra = f", {info[k]['trades']} islem, masraf {info[k]['costs']:,.0f}" if k in info else ""
        print(f"  {k}: {m.capital:,.0f} -> {m.capital * nav.iloc[-1] / nav.iloc[0]:,.0f} {m.currency}{extra}")
    print("Olcutu gecenler (en iyi once):", ", ".join(judge(results)) or "yok")
    return navs, results
