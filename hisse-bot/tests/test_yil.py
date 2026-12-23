import pandas as pd

from hissebot import yil


def test_starts_on_last_day_before_the_year_and_stays_inside_it(monkeypatch):
    days = pd.bdate_range("2025-01-01", "2027-03-31")
    price = pd.DataFrame({"A": 10.0, "B": 20.0}, days)
    data = type("D", (), dict(price=price))
    asked = []
    monkeypatch.setattr(yil, "calm", lambda d, day, r, m, n: asked.append(day) or ["A", "B"])
    plan = yil.decisions(data, "bist", "sakin", 2026)
    assert plan[0]["tarih"] == "2025-12-31"
    assert len(plan) == 5 and all(x["tarih"].startswith("2026") for x in plan[1:])
    assert [f"{x:%Y-%m-%d}" for x in asked] == [x["tarih"] for x in plan]
    banned = yil.decisions(data, "bist", "sakin", 2026, banned=lambda day: {"A"})
    assert all(x["hedef"] == ["B"] for x in banned)
    nav = yil.value(data, "bist", "sakin", plan, 2026)
    assert nav.index[0] == pd.Timestamp("2025-12-31") and nav.index[-1] <= pd.Timestamp("2026-12-31")
