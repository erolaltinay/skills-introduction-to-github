import json

import pandas as pd
import pytest

from hissebot import bist
from hissebot.bist import parse_prices, parse_reports, published
from hissebot.http import Missing


def test_prices_are_sorted_and_zero_is_missing():
    row = dict(PD=5, HGDG_HACIM=9, END_DEGER=1, DD_DEGER=2)
    p = parse_prices(json.dumps(dict(value=[
        dict(row, HGDG_TARIH="05-01-2010", HGDG_KAPANIS=0),
        dict(row, HGDG_TARIH="04-02-2009", HGDG_KAPANIS=3)])))
    assert p.index[0] == pd.Timestamp("2009-02-04") and p.price.isna().tolist() == [False, True]
    assert parse_prices('{"value": []}').empty


def test_reports_pick_right_year_and_skip_empty_years():
    items = {"3Z": (8, 7), "2O": (50, 40), "1BL": (100, None), "3D": (30, 20), "4C": (None, 5)}
    r = parse_reports("X", "XI_29", [2023, 2022], json.dumps(dict(
        value=[dict(itemCode=k, value1=a, value2=b) for k, (a, b) in items.items()])))
    assert len(r) == 1 and r[0]["net_income"] == 8 and r[0]["cfo"] is None
    assert r[0]["available"] == published(2023) > pd.Timestamp("2024-05-20")


def test_bad_replies_are_retried_but_reported_errors_are_final(monkeypatch):
    replies = [b"<html>busy</html>", b'{"ok":true,"value":[]}']
    monkeypatch.setattr(bist.time, "sleep", lambda s: None)
    monkeypatch.setattr(bist, "fetch", lambda *a, **k: replies.pop(0))
    assert bist.fetch_data("u", "") == b'{"ok":true,"value":[]}'
    replies[:] = [b'{"ok":false}'] * 2
    with pytest.raises(Missing):
        bist.fetch_data("u", "")


def test_long_history_is_fetched_in_pieces_when_whole_fails(monkeypatch, tmp_path):
    row = dict(PD=5, HGDG_HACIM=9, END_DEGER=1, DD_DEGER=2, HGDG_KAPANIS=3)

    def reply(url, folder, tries):
        if "startdate=01-01-2010&enddate=23-12-2026" in url:
            raise bist.Unreliable(url)
        year = url.split("startdate=01-01-")[1][:4]
        return json.dumps(dict(value=[dict(row, HGDG_TARIH=f"05-01-{year}")]))

    monkeypatch.setattr(bist, "fetch_data", reply)
    p = bist.prices("X", str(tmp_path), pd.Timestamp("2026-12-23"))
    assert p.index.year.tolist() == [2010, 2013, 2016, 2019, 2022, 2025]


def test_one_failure_is_reported_many_stop_the_run():
    def job(t):
        if t in bad:
            raise bist.Unreliable(t)
        return t

    names, bad = list(range(100)), {5}
    out, failed = bist.gather(job, names, "x", print)
    assert failed == [5] and len(out) == 99
    bad = {1, 2, 3}
    with pytest.raises(RuntimeError):
        bist.gather(job, names, "x", lambda m: None)


def test_clean_removes_impossible_jumps_and_one_day_value_errors():
    days = pd.bdate_range("2020-01-01", periods=8)
    price = pd.DataFrame({"A": [1, 1.1, 1.2, 2.4, 2.4, 2.64, 2.64, 2.64], "B": [5.0] * 8}, days)
    mcap = pd.DataFrame({"A": price.A * 10, "B": [50, 50, 50, 50, 500, 50, 50, 50]}, days)
    p, m, n = bist.clean(price, mcap)
    r = p.A.pct_change()
    assert n == 1 and abs(r.iloc[3]) < 1e-9 and r.iloc[1] == pytest.approx(0.1)
    assert p.A.iloc[-1] == 2.64 and m.B.tolist() == [50] * 8
    assert m.A.tolist() == pytest.approx(mcap.A.tolist())
