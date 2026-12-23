"""What if we had started at the beginning of a given year? Uses only what was known each day."""
import pandas as pd

from .adaylar import calm
from .config import MARKETS, Rules
from .engine import choose, rebalance_dates, scores
from .sanal import held, replay


def decisions(d, market, method, year, last=None, banned=lambda day: set()):
    """First choice on the last trading day before `year`, then the usual renewals in that year."""
    rules, m, index = Rules(), MARKETS[market], d.price.index
    before = index[index < f"{year}-01-01"][-1]
    end = pd.Timestamp(last or f"{year}-12-31")
    days = [before] + [x for x in rebalance_dates(index, rules.rebalance_months) if before < x < end]
    out = []
    for day in days:
        ban = banned(day)
        if method == "sakin":
            goal = [t for t in calm(d, day, rules, m, 20 + len(ban)) if t not in ban][:20]
        else:
            ranked = scores(d, day, rules, m)
            goal = choose(ranked[~ranked.index.isin(ban)], set(held(out)), rules)
        out.append(dict(tarih=f"{day:%Y-%m-%d}", tur="yenile", hedef=goal))
    return out


def value(d, market, method, plan, year):
    names = sorted({t for x in plan for t in x.get("hedef", [])})
    first = plan[0]["tarih"]
    nav, _ = replay(plan, d.price.loc[first:f"{year}-12-31", names], market, equal=method == "sakin")
    return nav
