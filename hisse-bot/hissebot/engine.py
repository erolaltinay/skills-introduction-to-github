"""Scoring, portfolio construction and backtest. No network access here."""
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

FLOW = ["net_income", "gross_profit", "cfo"]
STOCK = ["equity", "assets"]


@dataclass
class Data:
    """Everything known about one market. All frames share the same daily index."""
    price: pd.DataFrame            # adjusted for splits and dividends
    mcap: pd.DataFrame             # market value on that day
    turnover: pd.DataFrame         # traded value on that day
    reports: pd.DataFrame          # ticker, available, period_end, FLOW + STOCK columns
    sector: dict
    benchmark: pd.Series
    member: pd.DataFrame | None = None   # True where the share was in the index that day
    notes: list = field(default_factory=list)
    usdtry: pd.Series | None = None
    ids: dict = field(default_factory=dict)      # ticker -> company number at the regulator


def eligible(d, date, rules, market):
    """Tickers that could really have been chosen on `date`."""
    past = d.price.loc[:date]
    if len(past) < rules.min_history_days:
        return []
    window = past.iloc[-rules.min_history_days:]
    ok = window.iloc[-1].notna() & window.iloc[0].notna() & (d.mcap.loc[date] > 0)
    if d.member is not None:
        ok &= d.member.loc[date].reindex(ok.index, fill_value=False)
    names = ok.index[ok]
    if market.top_by_turnover:
        traded = d.turnover.loc[:date, names].iloc[-126:].fillna(0).median()
        names = traded[traded > 0].nlargest(market.top_by_turnover).index
    return list(names)


def latest_reports(d, date, names, rules):
    r = d.reports
    r = r[(r.available <= date) & r.ticker.isin(names)
          & (r.period_end >= date - pd.Timedelta(days=rules.max_report_age_days))]
    return r.sort_values(["period_end", "available"]).groupby("ticker").last()


def sector_rank(values, sectors, min_size):
    """Percentile (0-1) inside the sector, or in the whole market for tiny sectors."""
    overall = values.rank(pct=True)
    within = values.groupby(sectors).rank(pct=True)
    size = values.groupby(sectors).transform("count")
    return within.where(size >= min_size, overall)


def scores(d, date, rules, market):
    """Quality, value and momentum, equally weighted. Best first."""
    names = eligible(d, date, rules, market)
    if not names:
        return pd.DataFrame()
    rep = latest_reports(d, date, names, rules)
    names = [n for n in names if n in rep.index and not
             rep.equity[n] > rules.max_book_to_market * d.mcap.at[date, n]]
    if not names:
        return pd.DataFrame()
    rep = rep.loc[names]
    sectors = pd.Series({n: d.sector.get(n) or "?" for n in names}, dtype=object)
    cap = d.mcap.loc[date, names]
    equity = rep.equity.where(rep.equity > 0)
    assets = rep.assets.where(rep.assets > 0)

    def rank(v):
        return sector_rank(v.astype(float), sectors, rules.min_sector_size)

    quality = pd.concat([rank(rep.net_income / equity), rank(rep.gross_profit / assets),
                         rank(rep.cfo / assets)], axis=1).mean(axis=1)
    value = pd.concat([rank(rep.net_income / cap), rank(equity / cap)], axis=1).mean(axis=1)
    past = d.price.loc[:date, names]
    momentum = (past.iloc[-22] / past.iloc[-253] - 1).rank(pct=True)
    out = pd.DataFrame(dict(sector=sectors, quality=quality, value=value, momentum=momentum))
    out["score"] = out[["quality", "value", "momentum"]].mean(axis=1, skipna=False)
    return out.dropna(subset="score").sort_values("score", ascending=False, kind="stable")


def choose(ranked, held, rules):
    """New target list. Held shares get priority while they stay above keep_rank."""
    order = list(ranked.index)
    keep = [t for t in order[:rules.keep_rank] if t in held]
    picked, per_sector = [], {}
    for t in keep + [t for t in order if t not in keep]:
        s = ranked.sector[t]
        if len(picked) < rules.holdings and per_sector.get(s, 0) < rules.max_per_sector:
            picked.append(t)
            per_sector[s] = per_sector.get(s, 0) + 1
    return picked


def rebalance_dates(index, months):
    ends = pd.Series(index, index=index).groupby([index.year, index.month]).last()
    # The last group may be an unfinished month: only use it once a later month exists.
    return [t for t in ends.iloc[:-1] if t.month in months]


def backtest(d, rules, market, start, months=None):
    """Decide at one day's close, trade at the next day's close."""
    index = d.price.index
    decide = {t for t in rebalance_dates(index, months or rules.rebalance_months)
              if t >= pd.Timestamp(start)}
    filled = d.price.ffill()
    last_seen = pd.DataFrame(
        np.where(d.price.notna(), np.arange(len(index))[:, None], -1),
        index=index, columns=d.price.columns).cummax()
    cash, units, target = market.capital, {}, None
    nav, trades, costs, picks = {}, 0, 0.0, {}

    def sell(t, px):
        nonlocal cash, trades, costs
        gross = units.pop(t) * px[t]
        cost = min(gross, market.fee_per_trade + gross * market.cost_pct / 100)
        cash += gross - cost
        costs += cost
        trades += 1

    for i, day in enumerate(index):
        if day < pd.Timestamp(start):
            continue
        px = filled.loc[day]
        for t in [t for t in units if i - last_seen.at[day, t] > rules.stale_price_days]:
            sell(t, px)
        if target is not None:
            for t in [t for t in units if t not in target]:
                sell(t, px)
            buys = [t for t in target if t not in units]
            for n, t in enumerate(buys):
                spend = cash / (len(buys) - n)
                net = (spend - market.fee_per_trade) / (1 + market.cost_pct / 100)
                if net > 0:
                    units[t] = net / px[t]
                    cash -= spend
                    costs += spend - net
                    trades += 1
            target = None
        nav[day] = cash + sum(u * px[t] for t, u in units.items())
        if day in decide:
            ranked = scores(d, day, rules, market)
            if len(ranked) >= rules.holdings:
                target = choose(ranked, units, rules)
                picks[day] = target
    nav = pd.Series(nav)
    if picks:                      # measure from the first real decision
        nav = nav.loc[min(picks):]
    return dict(nav=nav, trades=trades, costs=costs, picks=picks)


def equal_weight(d, rules, market, picks):
    """Every eligible share, equally weighted, no costs: what simple luck of the list earned."""
    days = sorted(picks)
    daily = d.price.ffill().pct_change(fill_method=None)
    parts = []
    for a, b in zip(days, days[1:] + [d.price.index[-1]]):
        names = eligible(d, a, rules, market)
        growth = (1 + daily.loc[a:b, names].iloc[1:].fillna(0)).cumprod().mean(axis=1)
        if len(growth):
            parts.append(growth / growth.shift(fill_value=1.0) - 1)
    r = pd.concat(parts)
    return pd.concat([pd.Series([1.0], index=[days[0]]), (1 + r).cumprod()])


def stats(nav):
    nav = nav.dropna()
    years = (nav.index[-1] - nav.index[0]).days / 365.25
    r = nav.pct_change().dropna()
    return dict(
        yillik=((nav.iloc[-1] / nav.iloc[0]) ** (1 / years) - 1) * 100,
        oynaklik=r.std() * np.sqrt(252) * 100,
        en_buyuk_dusus=(nav / nav.cummax() - 1).min() * 100,
    )
