import numpy as np
import pandas as pd
import pytest

from hissebot.config import Market, Rules
from hissebot.engine import (Data, backtest, choose, eligible, equal_weight, latest_reports,
                             rebalance_dates, scores, stats)

FREE = Market("t", "X", 10_000, 0, 0, None)
RULES = Rules(holdings=4, keep_rank=8, max_per_sector=2)


def market(n=20, days=900, seed=0, drift=0.0003):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2015-01-01", periods=days)
    names = [f"S{i:02}" for i in range(n)]
    price = pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(drift, .01, (days, n)), 0)), idx, names)
    rows = [dict(ticker=t, available=e + pd.Timedelta(days=60), period_end=e,
                 net_income=rng.normal(5, 2), gross_profit=20.0, cfo=6.0, equity=50.0, assets=100.0)
            for t in names for e in pd.date_range("2014-12-31", idx[-1], freq="QE")]
    return Data(price, price * 10, price * 1000, pd.DataFrame(rows),
                {t: "ABCDE"[i % 5] for i, t in enumerate(names)}, price.mean(axis=1))


def test_future_data_never_changes_a_past_decision():
    d = market()
    day = d.price.index[500]
    before = scores(d, day, RULES, FREE)
    d.price.loc[d.price.index > day] *= 50
    d.mcap.loc[d.mcap.index > day] *= 50
    d.turnover.loc[d.turnover.index > day] *= 50
    d.reports.loc[d.reports.available > day, "net_income"] = 1e9
    pd.testing.assert_frame_equal(before, scores(d, day, RULES, FREE))


def test_report_is_invisible_until_published():
    d = market()
    end = pd.Timestamp("2016-03-31")
    names = list(d.price.columns)
    assert (latest_reports(d, end + pd.Timedelta(days=59), names, RULES).period_end < end).all()
    assert (latest_reports(d, end + pd.Timedelta(days=60), names, RULES).period_end == end).all()


def test_trades_happen_the_day_after_the_decision():
    d = market()
    first = min(backtest(d, RULES, FREE, "2016-06-01")["picks"])
    after = d.price.index[d.price.index.get_loc(first) + 1]
    d.price.loc[after:] *= 2       # a jump right after the decision must not be earned
    nav = backtest(d, RULES, FREE, "2016-06-01")["nav"]
    assert nav[first] == nav[after] == pytest.approx(FREE.capital)


def test_costs_are_charged():
    d = market()
    paid = Market("t", "X", 10_000, 1.5, 0.1, None)
    free, cost = (backtest(d, RULES, m, "2016-06-01") for m in (FREE, paid))
    assert cost["nav"].iloc[-1] < free["nav"].iloc[-1]
    assert free["costs"] == pytest.approx(0) and cost["costs"] > 1.5 * cost["trades"]


def test_equal_prices_give_no_return():
    d = market()
    d.price[:] = 100.0
    assert backtest(d, RULES, FREE, "2016-06-01")["nav"].iloc[-1] == pytest.approx(10_000)


def test_choose_respects_sector_limit_and_keeps_holdings():
    ranked = pd.DataFrame({"sector": list("AAABBBCC")}, index=list("abcdefgh"))
    assert choose(ranked, set(), RULES) == ["a", "b", "d", "e"]
    assert set(choose(ranked, {"h"}, RULES)) == {"h", "a", "b", "d"}


def test_delisted_share_is_sold_at_last_price():
    d = market()
    r = backtest(d, RULES, FREE, "2016-06-01")
    first = min(r["picks"])
    gone = r["picks"][first][0]
    cut = d.price.index[d.price.index.get_loc(first) + 5]
    d.price.loc[d.price.index > cut, gone] = np.nan
    r = backtest(d, RULES, FREE, "2016-06-01")
    assert r["nav"].notna().all() and gone not in r["picks"][sorted(r["picks"])[1]]


def test_universe_uses_membership_and_turnover():
    d = market()
    day = d.price.index[500]
    d.member = pd.DataFrame(True, d.price.index, d.price.columns)
    d.member.loc[:day, "S00"] = False
    assert "S00" not in eligible(d, day, RULES, FREE)
    d.turnover["S05"] *= 100
    top = Market("t", "X", 1, 0, 0, 3)
    assert "S05" in eligible(d, day, RULES, top) and len(eligible(d, day, RULES, top)) == 3


def test_unfinished_month_is_not_a_rebalance():
    idx = pd.bdate_range("2020-01-01", "2020-05-15")
    assert rebalance_dates(idx, (2, 5)) == [pd.Timestamp("2020-02-28")]


def test_no_skill_on_random_prices():
    """On pure noise the strategy must not look clever: a leak would show up here."""
    gaps = []
    for seed in range(12):
        d = market(n=30, days=1500, seed=seed)
        r = backtest(d, RULES, FREE, "2016-06-01")
        gaps.append(stats(r["nav"])["yillik"]
                    - stats(equal_weight(d, RULES, FREE, r["picks"]))["yillik"])
    assert abs(np.mean(gaps)) < 3 * np.std(gaps) / np.sqrt(len(gaps)) + 0.5


def test_impossible_valuation_is_treated_as_bad_data():
    d = market()
    day = d.price.index[500]
    assert "S03" in scores(d, day, RULES, FREE).index
    d.mcap["S03"] /= 1000
    assert "S03" not in scores(d, day, RULES, FREE).index
