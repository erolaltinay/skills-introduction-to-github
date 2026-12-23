import numpy as np
import pandas as pd
import pytest

from hissebot import adaylar as a
from hissebot.config import Rules

DAYS = pd.bdate_range("2019-01-01", "2021-12-31")


def test_simulate_trades_next_day_and_charges_costs():
    p = pd.DataFrame({"A": [10, 20, 20, 40.0], "B": [1.0] * 4}, DAYS[:4])
    r = a.simulate(p, {DAYS[0]: {"A": 1.0}, DAYS[2]: {"B": 1.0}}, 1000, 0, 0)
    assert r["nav"].tolist() == [1000, 1000, 1000, 2000] and r["trades"] == 3
    r = a.simulate(p, {DAYS[0]: {"A": 0.5, "B": 0.5}}, 1000, 2, 1)
    assert r["costs"] == pytest.approx(14) and r["nav"].iloc[1] == pytest.approx(986)
    assert r["nav"].iloc[3] == pytest.approx(493 * 2 + 493)


def test_trend_leaves_a_falling_index_and_never_sees_the_future():
    up = np.linspace(100, 200, 500)
    p = pd.DataFrame({"I": np.r_[up, np.linspace(200, 80, len(DAYS) - 500)], "S": 1.0}, DAYS)
    ends = a.rebalance_dates(DAYS, a.MONTHLY)[12:]
    t = a.trend(p, ends, "I", "S")
    assert t[ends[0]] == {"I": 1.0} and t[ends[-1]] == {"S": 1.0}
    later = p.copy()
    later.loc[later.index > ends[5], "I"] = 1e6
    assert {d: a.trend(later, ends, "I", "S")[d] for d in ends[:6]} == {d: t[d] for d in ends[:6]}


def test_momentum_picks_strongest_or_safety():
    n = np.arange(len(DAYS))
    p = pd.DataFrame(dict(SPY=1.001 ** n, VEU=1.002 ** n, BIL=1.0001 ** n, AGG=1.0), DAYS)
    d = DAYS[-1]
    assert a.momentum_us(p, [d]) == {d: {"VEU": 1.0}}
    p["SPY"] = 0.999 ** n
    assert a.momentum_us(p, [d]) == {d: {"AGG": 1.0}}
    q = pd.DataFrame(dict(XU100=1.001 ** n, ALTIN=1.003 ** n, DOLAR=1.002 ** n), DAYS)
    assert a.momentum_tr(q, [d]) == {d: {"ALTIN": 1.0}}


def test_judge_needs_both_periods_and_a_smaller_fall():
    def r(x, y, fall):
        return dict(once=dict(oran=x), sonra=dict(oran=y), tumu=dict(dusus=fall))
    got = a.judge(dict(endeks=r(.5, .5, -30), good=r(.6, .7, -20), best=r(.8, .7, -20),
                       lucky=r(.9, .4, -20), risky=r(.9, .9, -40)))
    assert got == ["best", "good"]


def test_expensive_unknown_and_negative_book_values_do_not_pass():
    day = pd.Timestamp("2026-01-30")
    names = list("ABCDEFGH")
    equity = [10, 20, 30, 40, 50, 60, -5, 900]       # G negative, H absurd
    rep = pd.DataFrame(dict(ticker=names, available=day, period_end=pd.Timestamp("2025-12-31"), equity=equity))
    d = type("D", (), dict(reports=rep, mcap=pd.DataFrame(100.0, [day], names + ["I"]), sector={}))
    got = a.not_expensive(d, day, names + ["I"], Rules(), 1 / 3)
    assert got == set("CDEF")
