import json

import pandas as pd

from hissebot.us import membership, parse_prices, reports, share_count, snapshot


def fact(val, end, filed, start=None, form="10-Q"):
    return dict(val=val, end=end, filed=filed, form=form, **(dict(start=start) if start else {}))


UNIT = {"WeightedAverageNumberOfDilutedSharesOutstanding": "shares",
        "EarningsPerShareDiluted": "USD/shares"}


def payload(**tags):
    return json.dumps(dict(facts={"us-gaap": {
        k: dict(units={UNIT.get(k, "USD"): v}) for k, v in tags.items()}}))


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


def test_membership_follows_snapshots_and_renames():
    idx = pd.to_datetime(["2020-01-01", "2020-06-01", "2020-07-01"])
    m, cik, sector, unknown = membership({
        idx[0]: {"FB": (1, "Tech"), "OLD": (2, "Energy"), "XX": (None, "Energy")},
        idx[1]: {"META": (1, "Comm"), "NEW": (3, "Energy")}}, idx)
    assert list(m["META"]) == [True, True, True] and "FB" not in m
    assert list(m["OLD"]) == [True, False, False] and list(m["NEW"]) == [False, True, True]
    assert cik["META"] == [1] and unknown == {"XX"}


def test_snapshot_reads_cik_from_column_or_link():
    row = '<tr><td>T{0}.B</td><td>Energy</td><td><a href="http://sec.gov/x?action=y&amp;CIK=000{0}">reports</a></td></tr>'
    html = ("<table><tr><th>Ticker symbol</th><th>GICS Sector</th><th>SEC filings</th></tr>"
            + "".join(row.format(1000 + i) for i in range(500)) + "</table>").encode()
    s = snapshot(html)
    assert len(s) == 500 and s["T1000-B"] == (1000, "Energy")
    assert snapshot(b"<table><tr><th>Symbol</th></tr><tr><td>A</td></tr></table>") is None


def test_share_that_never_split():
    body = json.dumps(dict(chart=dict(result=[dict(
        timestamp=[1609770600], meta=dict(exchangeTimezoneName="America/New_York"),
        indicators=dict(quote=[dict(close=[5], volume=[7])], adjclose=[dict(adjclose=[4])]))])))
    px, splits = parse_prices(body)
    assert px.index[0] == pd.Timestamp("2021-01-04") and px.adj.iloc[0] == 4
    s = share_count(reports("T", payload(**BASE)), splits, pd.to_datetime(["2021-03-01"]))
    assert list(s) == [10]


def test_share_counts_in_thousands_are_corrected():
    tags = dict(BASE, NetIncomeLoss=[dict(f, val=f["val"] * 1e6) for f in BASE["NetIncomeLoss"]])
    y, q = BASE["WeightedAverageNumberOfDilutedSharesOutstanding"]
    tags["WeightedAverageNumberOfDilutedSharesOutstanding"] = [dict(y, val=10e6), dict(q, val=11e3)]
    tags["EarningsPerShareDiluted"] = [dict(y, val=4.0), dict(q, val=1.09)]
    assert list(reports("T", payload(**tags)).shares) == [10e6, 11e6]
    del tags["EarningsPerShareDiluted"][1]      # no EPS that quarter: use the nearest one
    assert list(reports("T", payload(**tags)).shares) == [10e6, 11e6]
    tags["EarningsPerShareDiluted"].append(dict(q, val=0))
    assert list(reports("T", payload(**tags)).shares) == [10e6, 11e6]


def test_share_count_is_unknown_once_the_last_filed_count_is_old():
    T = pd.Timestamp
    rep = pd.DataFrame(dict(available=[T("2021-07-30"), T("2022-07-30"), T("2022-10-28"), T("2023-02-01")],
                            shares=[5.0, 5.0, 5.0, 50.0],
                            shares_filed=[T("2021-07-29"), T("2021-07-29"), T("2021-07-29"), T("2023-01-31")]))
    days = pd.DatetimeIndex(["2021-08-02", "2022-08-01", "2022-11-01", "2023-02-02"])
    got = share_count(rep, pd.Series(dtype=float, index=pd.DatetimeIndex([])), days)
    assert got.iloc[[0, 1, 3]].tolist() == [5, 5, 50] and pd.isna(got.iloc[2])


def test_empty_newest_day_takes_the_price_from_the_header():
    def reply(when):
        days = [int(pd.Timestamp(f"2026-12-{d} 06:30").timestamp()) for d in (22, 23)]
        values = dict(close=[26.1, None], volume=[5, None])
        return json.dumps(dict(chart=dict(result=[dict(
            timestamp=days, indicators=dict(quote=[values], adjclose=[dict(adjclose=[26.1, None])]),
            meta=dict(exchangeTimezoneName="Europe/Istanbul", regularMarketPrice=26.14,
                      regularMarketTime=int(pd.Timestamp(when).timestamp())))])))
    p = parse_prices(reply("2026-12-23 15:09:57"))[0]
    assert p.close.tolist() == [26.1, 26.14] == p.adj.tolist()
    assert parse_prices(reply("2026-12-22 15:09:57"))[0].close.tolist()[0] == 26.1     # never overwritten
    both = json.loads(reply("2026-12-22 15:09:57"))
    both["chart"]["result"][0]["indicators"]["quote"][0]["close"][0] = None
    p = parse_prices(json.dumps(both))[0]                 # next day's empty row is already there
    assert p.close.iloc[0] == 26.14 and pd.isna(p.close.iloc[1])
