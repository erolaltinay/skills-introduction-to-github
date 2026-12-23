import json

import pandas as pd
import pytest

from hissebot.us import membership, reports, share_count


def fact(val, end, filed, start=None, form="10-Q"):
    return dict(val=val, end=end, filed=filed, form=form, **(dict(start=start) if start else {}))


def payload(**tags):
    return json.dumps(dict(facts={"us-gaap": {
        k: dict(units={"shares" if "Shares" in k else "USD": v}) for k, v in tags.items()}}))


BASE = dict(
    Assets=[fact(100, "2020-12-31", "2021-02-10", form="10-K"), fact(110, "2021-06-30", "2021-08-01")],
    NetIncomeLoss=[
        fact(40, "2020-12-31", "2021-02-10", "2020-01-01", "10-K"),
        fact(15, "2020-06-30", "2020-08-01", "2020-01-01"),
        fact(25, "2021-06-30", "2021-08-01", "2021-01-01"),
        fact(12, "2021-06-30", "2021-08-01", "2021-04-01")],
    WeightedAverageNumberOfDilutedSharesOutstanding=[
        fact(10, "2020-12-31", "2021-02-10", "2020-01-01", "10-K"),
        fact(11, "2021-06-30", "2021-08-01", "2021-04-01")])


def test_ttm_is_year_plus_ytd_minus_last_ytd():
    r = reports("T", payload(**BASE)).set_index("period_end")
    assert r.net_income["2020-12-31"] == 40
    assert r.net_income["2021-06-30"] == 40 + 25 - 15
    assert r.available["2021-06-30"] == pd.Timestamp("2021-08-02")


def test_later_restatement_does_not_leak_back():
    tags = dict(BASE, NetIncomeLoss=BASE["NetIncomeLoss"]
                + [fact(1, "2020-12-31", "2022-02-10", "2020-01-01", "10-K")])
    assert reports("T", payload(**tags)).iloc[0].net_income == 40


def test_splits_apply_only_to_counts_filed_before_them():
    r = reports("T", payload(**BASE))
    idx = pd.to_datetime(["2021-03-01", "2021-09-01"])
    s = share_count(r, pd.Series({pd.Timestamp("2021-05-01"): 4.0}), idx)
    assert list(s) == [40, 11]


def test_membership_is_rebuilt_backwards():
    html = b"""<table><tr><th>Symbol</th><th>CIK</th></tr><tr><td>AAA</td><td>1</td></tr>
    <tr><td>B.B</td><td>2</td></tr></table>
    <table><tr><th>Effective Date</th><th colspan=2>Added</th><th colspan=2>Removed</th><th>Reason</th></tr>
    <tr><th>Effective Date</th><th>Ticker</th><th>Security</th><th>Ticker</th><th>Security</th><th>Reason</th></tr>
    <tr><td>June 10, 2020</td><td>B.B</td><td>b</td><td>OLD</td><td>o</td><td>x</td></tr></table>"""
    idx = pd.to_datetime(["2020-06-09", "2020-06-10", "2020-07-01"])
    m, _ = membership(html, idx)
    assert list(m["OLD"]) == [True, False, False]
    assert list(m["B-B"]) == [False, True, True]
    assert m["AAA"].all()
