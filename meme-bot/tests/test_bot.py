import json

import pytest

from memebot import rules
from memebot.config import Config
from memebot.engine import Bot, report
from memebot.sources import USDC, ApiError, Coin, Market, NotFound, parse_pair

NOW = 1_800_000_000


def coin(**kw):
    base = dict(address="A", symbol="AAA", pair="P", price=1.0, liquidity=100_000, fdv=1_000_000,
                volume_m5=20_000, volume_h1=100_000, volume_h24=900_000, change_m5=5,
                change_h1=20, buys_m5=60, sells_m5=20, sells_h1=200, created_at=NOW - 86400)
    return Coin(**{**base, **kw})


def good_report(**kw):
    base = dict(rugged=False, token=dict(mintAuthority=None, freezeAuthority=None), risks=[],
                score_normalised=5, totalHolders=3000,
                topHolders=[dict(address="V", owner="AMM1", pct=40), dict(address="h", owner="o", pct=3)],
                knownAccounts={"AMM1": {"type": "AMM"}},
                markets=[dict(pubkey="P", lp=dict(lpLockedPct=100))])
    return {**base, **kw}


class FakeMarket:
    """1 raw token unit costs price/1e6 USD; prices follow a scripted path."""

    def __init__(self, coins, prices=(1.0,), reports=None, fee=0.003):
        self._coins = {c.address: c for c in coins}
        self.prices, self.reports, self.fee = list(prices), reports or {}, fee
        self.quotes = 0

    def discover(self, pages):
        return set(self._coins), []

    def coins(self, addresses):
        return {a: self._coins[a] for a in addresses}, []

    def safety_report(self, address):
        r = self.reports.get(address, good_report())
        if isinstance(r, Exception):
            raise r
        return r

    def quote(self, src, dst, raw):
        self.quotes += 1
        if src == USDC:
            return int(raw / self.prices[0] * (1 - self.fee))
        p = self.prices.pop(0) if len(self.prices) > 1 else self.prices[0]
        if isinstance(p, Exception):
            raise p
        return int(raw * p * (1 - self.fee))


def make(tmp_path, market, **cfg):
    t = [NOW]
    bot = Bot(Config(**cfg), market, str(tmp_path), clock=lambda: t[0],
              sleep=lambda s: t.__setitem__(0, t[0] + s), log=lambda x: None)
    return bot, t


@pytest.mark.parametrize("change", [
    dict(price=0), dict(liquidity=100), dict(volume_h24=5), dict(created_at=NOW - 60),
    dict(created_at=0), dict(fdv=0), dict(fdv=9e9), dict(fdv=90e6), dict(sells_h1=0)])
def test_market_risk_rejects(change):
    assert rules.market_risk(coin(), Config(), NOW) is None
    assert rules.market_risk(coin(**change), Config(), NOW)


@pytest.mark.parametrize("change", [
    dict(rugged=True), dict(token=None), dict(token=dict(mintAuthority="x")),
    dict(token=dict(freezeAuthority="x")), dict(transferFee=dict(pct=5)),
    dict(risks=[dict(level="danger")]), dict(score_normalised=90), dict(score_normalised=None),
    dict(totalHolders=None), dict(topHolders=[]), dict(knownAccounts={}), dict(markets=[]),
    dict(markets=[dict(pubkey="P", lp=dict(lpLockedPct=10))])])
def test_contract_risk_rejects(change):
    assert rules.contract_risk(good_report(), "P", Config()) is None
    assert rules.contract_risk(good_report(**change), "P", Config())


def test_empty_report_is_rejected():
    assert rules.contract_risk({}, "P", Config())
    assert rules.contract_risk(None, "P", Config())


def test_exit_rules():
    c = Config()
    assert rules.exit_reason(100, 86, 100, 1, c) == "zarar-kes"
    assert rules.exit_reason(100, 86.1, 100, 1, c) is None
    assert rules.exit_reason(100, 117, 130, 1, c) == "kar-al (takip)"
    assert rules.exit_reason(100, 105, 119, 1, c) is None
    assert rules.exit_reason(100, 101, 101, 45, c) == "sure doldu"


def test_no_trade_when_safety_unknown(tmp_path):
    bot, _ = make(tmp_path, FakeMarket([coin()], reports={"A": ApiError("down")}))
    assert bot.scan() == []
    assert bot.s.verdicts["A"]


def test_stop_loss_gap_records_real_price_not_14(tmp_path):
    # Price falls straight from 1.00 to 0.50: the loss must be about 50%, not 14%.
    bot, _ = make(tmp_path, FakeMarket([coin()], prices=[1, 1, 0.5]))
    assert bot.try_buy(bot.scan()[0])
    bot.watch()
    bot.watch()
    t = bot.s.trades[0]
    assert t["reason"] == "zarar-kes" and -53 < t["pnl_pct"] < -49


def test_trailing_profit_and_cash_adds_up(tmp_path):
    bot, _ = make(tmp_path, FakeMarket([coin()], prices=[1, 1.2, 1.6, 1.4]))
    assert bot.try_buy(bot.scan()[0])
    for _ in range(3):
        if bot.s.position:
            bot.watch()
    t = bot.s.trades[0]
    assert t["reason"].startswith("kar-al") and 30 < t["pnl_pct"] < 40
    assert bot.s.cash == pytest.approx(30 + t["pnl_usd"])


def test_costs_make_flat_price_a_loss(tmp_path):
    bot, _ = make(tmp_path, FakeMarket([coin()]))
    bot.run(1)
    assert bot.s.trades and all(t["pnl_usd"] < 0 for t in bot.s.trades)


def test_expensive_round_trip_is_skipped(tmp_path):
    bot, _ = make(tmp_path, FakeMarket([coin()], fee=0.05))
    assert not bot.try_buy(bot.scan()[0])
    assert bot.s.position is None and bot.s.cash == 30


def test_unsellable_coin_becomes_total_loss(tmp_path):
    bot, _ = make(tmp_path, FakeMarket([coin()], prices=[1, NotFound("no route")]))
    bot.run(0.5)
    t = bot.s.trades[0]
    assert t["reason"] == "satilamadi" and t["proceeds"] == 0
    assert bot.s.halted and len(bot.s.trades) == 1


def test_only_one_position_and_cooldown(tmp_path):
    bot, _ = make(tmp_path, FakeMarket([coin(), coin(address="B", symbol="BBB")]))
    bot.run(1.9)
    ts = bot.s.trades
    assert len(ts) >= 2
    for a, b in zip(ts, ts[1:]):
        assert b["opened_at"] >= a["closed_at"]
    for i, a in enumerate(ts):
        for b in ts[i + 1:]:
            if a["address"] == b["address"]:
                assert b["opened_at"] - a["closed_at"] >= 3600


def test_restart_keeps_open_position(tmp_path):
    m = FakeMarket([coin()])
    bot, _ = make(tmp_path, m)
    bot.try_buy(bot.scan()[0])
    again, _ = make(tmp_path, m)
    assert again.s.position == bot.s.position and again.s.cash == bot.s.cash
    assert "Acik pozisyon" in report(again.s)


def test_deepest_pool_of_requested_token_wins():
    def pair(addr, base, liq):
        return dict(pairAddress=addr, baseToken=dict(address=base, symbol="X"), priceUsd="1",
                    liquidity=dict(usd=liq))

    class H:
        def get(self, url):
            return [pair("small", "A", 5), pair("big", "A", 50), pair("other", "Z", 500)]

    coins, errors = Market(H()).coins({"A"})
    assert not errors and coins["A"].pair == "big" and set(coins) == {"A"}


def test_parse_pair_tolerates_missing_fields():
    c = parse_pair(dict(pairAddress="P", baseToken=dict(address="A")))
    assert c.price == 0 and rules.market_risk(c, Config(), NOW)


def test_config_rejects_typos(tmp_path):
    f = tmp_path / "c.json"
    f.write_text(json.dumps(dict(stop_los_pct=5)))
    with pytest.raises(ValueError):
        Config.load(f)


def test_outage_is_not_a_total_loss(tmp_path):
    bot, t = make(tmp_path, FakeMarket([coin()], prices=[1] + [ApiError("down")] * 300 + [1]))
    assert bot.try_buy(bot.scan()[0])
    t[0] += 8 * 3600  # computer slept
    for _ in range(301):
        bot.watch()
    assert bot.s.trades[0]["reason"] == "sure doldu" and bot.s.trades[0]["pnl_pct"] > -5


def test_unexpected_error_does_not_stop_the_bot(tmp_path):
    m = FakeMarket([coin()])
    real, calls = m.coins, []

    def flaky(addresses):
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("odd data")
        return real(addresses)

    m.coins = flaky
    bot, _ = make(tmp_path, m)
    bot.run(1)
    assert bot.s.trades
