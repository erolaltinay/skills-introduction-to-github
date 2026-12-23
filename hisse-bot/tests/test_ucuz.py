import pandas as pd
import pytest

from hissebot import ucuz

DAYS = pd.bdate_range("2026-01-05", periods=8)


def run(price, **k):
    k = dict(target=0.1, fee=0, cost_pct=0, capital=300) | k
    return ucuz.rotate(price, lambda day: list(price.columns), DAYS[0], **k)


def test_sells_at_target_on_the_next_close_and_moves_on():
    flat = [10.0] * 8
    price = pd.DataFrame({"A": [10, 10, 12, 13, 1, 1, 1, 1.0], "B": flat, "C": flat, "D": [5, 5, 5, 5, 10, 10, 10, 10.0]}, DAYS)
    nav, log = run(price)
    first = log.iloc[0]
    assert (first.hisse, first.alis, first.satis) == ("A", DAYS[1], DAYS[3]) and first.getiri == pytest.approx(0.3)
    assert nav.iloc[1] == 300 and nav.iloc[3] == pytest.approx(330)
    assert nav.iloc[4] == pytest.approx(200 + 260)          # the money moved into D at 5


def test_loser_is_kept_without_a_time_limit_and_sold_with_one():
    price = pd.DataFrame({t: [10, 10, 9, 8, 7, 6, 5, 4.0] for t in "ABCDEFG"}, DAYS)
    nav, log = run(price)
    assert log.acik.all() and len(log) == 3 and nav.iloc[-1] == pytest.approx(120)
    assert not run(price, limit=2)[1].acik.all()


def test_costs_are_paid_on_both_sides():
    price = pd.DataFrame({t: [10, 10, 12, 12, 12, 12, 12, 12.0] for t in "ABCDEF"}, DAYS)
    nav, _ = run(price, fee=1, cost_pct=1)
    assert nav.iloc[1] == pytest.approx(3 * 99 / 1.01)
