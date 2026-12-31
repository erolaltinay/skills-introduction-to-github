import json

import pytest

from farkbot import borsalar, gecmis
from farkbot.bot import Bot, fill, outcome, report, rows

CFG = {"borsalar": {"a": {"ucret_yuzde": 0.1}, "b": {"ucret_yuzde": 0.1}}, "guvenlik_payi_yuzde": 0.05,
       "baslangic_bakiye_usdt": 1000, "islem_tutari_usdt": 100, "gecikme_saniye": 1,
       "tarama_araligi_saniye": 2}


def book(bid, ask, size=10):
    return {"bids": [(bid, size)], "asks": [(ask, size)]}


class Clock:
    now = 1_800_000_000.0

    def __call__(self):
        return self.now

    def sleep(self, s):
        self.now += s


class Fake:
    def __init__(self, *books):
        self.list = list(books)

    def books(self):
        return self.list.pop(0) if len(self.list) > 1 else self.list[0]


def bot(tmp_path, *books, **cfg):
    c = Clock()
    return Bot({**CFG, **cfg}, Fake(*books), str(tmp_path), c, c.sleep, lambda t: None), c


FLAT = {"a": book(999, 1000), "b": book(999, 1000)}
GAP = {"a": book(999, 1000), "b": book(1010, 1011)}


def test_fill_walks_the_book():
    assert fill([(100, 1), (110, 1)], 2) == pytest.approx(105)
    assert fill([(100, 1)], 2) is None


def test_outcome_subtracts_both_fees():
    r = outcome(book(99, 100), book(102, 103), 1, 0.01, 0.01)
    assert r["kar"] == pytest.approx(2 - 1 - 1.02)


def test_gap_smaller_than_fees_is_not_a_chance(tmp_path):
    b, _ = bot(tmp_path, {"a": book(999, 1000), "b": book(1001.5, 1002)})
    b.run(0.2)
    assert rows(tmp_path, "firsatlar.csv") == [] and b.state["kar"] == 0


def test_gap_is_traded_once_and_money_adds_up(tmp_path):
    b, _ = bot(tmp_path, GAP)
    b.run(0.5)
    t = rows(tmp_path, "islemler.csv")
    assert len(rows(tmp_path, "firsatlar.csv")) == len(t) == 1
    assert b.state["kar"] == pytest.approx(0.1 * 10 - 0.1 - 0.101)
    assert sum(b.state["usdt"].values()) == pytest.approx(500 + b.state["kar"])
    assert sum(b.state["btc"].values()) == pytest.approx(250 / 1000 + 250 / 1011)


def test_trade_uses_the_price_after_the_delay(tmp_path):
    b, _ = bot(tmp_path, GAP, FLAT)
    b.run(0.2)
    assert float(rows(tmp_path, "islemler.csv")[0]["kar"]) < 0 and b.state["kar"] < 0


def test_accounts_never_go_negative(tmp_path):
    b, _ = bot(tmp_path, *[GAP, GAP, FLAT] * 20)
    b.run(3)
    assert min([*b.state["usdt"].values(), *b.state["btc"].values()]) >= 0
    assert any(t["sonuc"].startswith("bakiye") for t in rows(tmp_path, "islemler.csv"))


def test_resume_keeps_the_balance_and_report_reads(tmp_path):
    b, _ = bot(tmp_path, GAP)
    b.run(0.2)
    again, _ = bot(tmp_path, FLAT)
    assert again.state["kar"] == b.state["kar"] != 0
    assert "Fırsat: 1, yapılan sahte işlem: 1" in report(CFG, str(tmp_path))


def test_parse_each_exchange():
    side = {"bids": [["9", "1"], ["10", "1", 5]], "asks": [["12", "1"], ["11", "2"]]}
    want = {"bids": [(10, 1), (9, 1)], "asks": [(11, 2), (12, 1)]}
    for name, d in (("binance", side), ("coinbase", side), ("btcturk", {"data": side}),
                    ("kraken", {"error": [], "result": {"XBTUSDT": side}})):
        assert borsalar.parse(name, json.dumps(d)) == want
    with pytest.raises(ValueError):
        borsalar.parse("binance", json.dumps({"bids": [["12", "1"]], "asks": [["11", "1"]]}))


def test_market_drops_refused_busy_broken_and_stuck_exchanges():
    c, calls = Clock(), []

    def fetch(name):
        calls.append(name)
        if name == "refused":
            raise borsalar.Refused(451)
        if name == "busy":
            raise borsalar.Busy(429)
        if name == "broken":
            raise OSError
        return book(1, 2) if name == "stuck" else book(1, 2 + c.now)

    m = borsalar.Market(["refused", "busy", "broken", "stuck", "live"], fetch, c, lambda t: None)
    assert set(m.books()) == {"stuck", "live"}
    c.now += 5
    m.books()
    assert calls.count("refused") == calls.count("busy") == 1 and calls.count("broken") == 2
    c.now += 60
    assert set(m.books()) == {"live"}


def test_history_trades_only_gaps_above_fees_in_either_direction():
    prices = {0: (100, 100.1), 1: (100, 102), 2: (102, 100)}
    r = gecmis.replay(prices, 0.001, 0.002, 0.0005, 100)
    assert r["firsat"] == 2 and r["saat"] == 3 and r["en_buyuk"] == pytest.approx(0.02)
    assert r["kar"] == pytest.approx((2 - 0.1 - 0.204) + (2 - 0.2 - 0.102))


def test_history_skips_empty_and_unfinished_hours(monkeypatch):
    k = [[0, 0, 0, 0, "10", 0, 0, 3], [3600, 0, 0, 0, "10", 0, 0, 0], [7200, 0, 0, 0, "11", 0, 0, 1],
         [10800, 0, 0, 0, "12", 0, 0, 1]]
    monkeypatch.setattr(gecmis, "get", lambda url: {"error": [], "result": {"XBTUSDT": k}}
                        if "kraken" in url else [[t, 0, 0, 0, 9, 1] for t in (0, 3600, 7200, 10800)])
    monkeypatch.setattr(gecmis.time, "sleep", lambda s: None)
    assert gecmis.closes(now=10900) == {0: (9, 10), 7200: (9, 11)}
