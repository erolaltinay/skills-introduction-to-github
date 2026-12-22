"""The bot: scan, filter, buy one coin, watch it, sell, repeat. Paper money only."""
import csv
import json
import os
import time
from dataclasses import asdict, dataclass, field

from . import rules
from .sources import USDC, ApiError, NotFound

TRADE_FIELDS = ["symbol", "address", "opened_at", "closed_at", "cost", "proceeds",
                "pnl_usd", "pnl_pct", "reason"]


@dataclass
class State:
    cash: float
    start: float
    peak_equity: float
    position: dict | None = None
    trades: list = field(default_factory=list)
    verdicts: dict = field(default_factory=dict)   # address -> latest reason, "" = passed
    cooldown: dict = field(default_factory=dict)   # address -> unix time
    halted: bool = False


class Bot:
    def __init__(self, cfg, market, folder, clock=time.time, sleep=time.sleep, log=print):
        self.cfg, self.market, self.folder = cfg, market, folder
        self.clock, self.sleep, self._log = clock, sleep, log
        self.path = os.path.join(folder, "state.json")
        self.universe = {}       # address -> last time a list showed it
        self.contracts = {}      # (address, pair) -> (time, reason)
        self.next_discovery = 0
        self.no_route = 0        # consecutive "no route" answers for the open position
        os.makedirs(folder, exist_ok=True)
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as f:
                self.s = State(**json.load(f))
        else:
            self.s = State(cfg.start_usd, cfg.start_usd, cfg.start_usd)

    # --- bookkeeping -------------------------------------------------------
    def log(self, text):
        self._log(f"[{time.strftime('%H:%M:%S', time.localtime(self.clock()))}] {text}")

    def save(self):
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(asdict(self.s), f, indent=1)
        os.replace(tmp, self.path)
        with open(os.path.join(self.folder, "trades.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, TRADE_FIELDS)
            w.writeheader()
            w.writerows(self.s.trades)

    # --- simulated execution ----------------------------------------------
    def buy_quote(self, address, usd):
        """Raw token amount that `usd` buys after simulated costs."""
        spend = usd - self.cfg.network_fee_usd
        if spend <= 0:
            raise ApiError("bakiye ucreti karsilamiyor")
        raw = self.market.quote(USDC, address, int(spend * 1e6))
        return int(raw * (1 - self.cfg.extra_slippage_pct / 100))

    def sell_quote(self, address, raw):
        """USD received for `raw` tokens after simulated costs."""
        usd = self.market.quote(address, USDC, raw) / 1e6
        return max(0.0, usd * (1 - self.cfg.extra_slippage_pct / 100) - self.cfg.network_fee_usd)

    # --- scanning ----------------------------------------------------------
    def scan(self):
        """Refresh the universe. Returns buy candidates, best first."""
        now, cfg = self.clock(), self.cfg
        if now >= self.next_discovery:
            found, errors = self.market.discover(cfg.discover_pages)
            self.universe.update(dict.fromkeys(found, now))
            self.next_discovery = now + cfg.discover_every_s
            for e in errors:
                self.log(f"UYARI kesif: {e}")
        self.universe = {a: t for a, t in self.universe.items()
                         if now - t < cfg.universe_ttl_min * 60}
        coins, errors = self.market.coins(self.universe)
        if errors:
            self.log(f"UYARI fiyat: {len(errors)} istek basarisiz ({errors[0]})")

        safe = []
        for c in coins.values():
            reason = rules.market_risk(c, cfg, now) or self.contract_check(c)
            self.s.verdicts[c.address] = reason or ""
            if reason is None:
                safe.append(c)
        scored = [(rules.entry_score(c, cfg), c) for c in safe
                  if now >= self.s.cooldown.get(c.address, 0)]
        picks = sorted((x for x in scored if x[0] is not None), key=lambda x: -x[0])
        self.log(f"{len(coins)} coin tarandi, {len(coins) - len(safe)} elendi, "
                 f"{len(safe)} guvenli, {len(picks)} alim sinyali")
        self.save()
        return [c for _, c in picks]

    def contract_check(self, c):
        now, key = self.clock(), (c.address, c.pair)
        cached = self.contracts.get(key)
        if cached and now - cached[0] < self.cfg.safety_cache_min * 60:
            return cached[1]
        try:
            reason = rules.contract_risk(self.market.safety_report(c.address), c.pair, self.cfg)
        except NotFound:
            reason = "guvenlik raporu yok"
        except ApiError:
            return "guvenlik kontrolu yapilamadi"  # not cached: retry next scan
        self.contracts[key] = (now, reason)
        return reason

    # --- trading -----------------------------------------------------------
    def try_buy(self, c):
        usd = self.s.cash * self.cfg.position_pct / 100
        try:
            raw = self.buy_quote(c.address, usd)
            back = self.sell_quote(c.address, raw)
        except ApiError as e:
            self.log(f"{c.symbol}: alinmadi, fiyat teklifi yok ({e})")
            return False
        loss = (1 - back / usd) * 100
        if loss > self.cfg.max_round_trip_loss_pct:
            self.s.verdicts[c.address] = "al-sat maliyeti yuksek"
            self.log(f"{c.symbol}: alinmadi, al-sat maliyeti %{loss:.1f}")
            return False
        now = self.clock()
        self.s.cash -= usd
        self.s.position = dict(address=c.address, symbol=c.symbol, raw=raw, cost=usd,
                               value=back, peak=back, opened_at=now)
        self.no_route = 0
        self.save()
        self.log(f"ALIS {c.symbol} ${usd:.2f}  (5dk %{c.change_m5:+.1f}, 1sa %{c.change_h1:+.1f})")
        return True

    def watch(self, force_close=None):
        """Re-price the open position and sell it if an exit rule fires."""
        p, now = self.s.position, self.clock()
        try:
            p["value"] = self.sell_quote(p["address"], p["raw"])
        except NotFound as e:
            # Counted per answer, not by clock: an outage or a sleeping computer
            # says nothing about whether the coin can be sold.
            self.no_route += 1
            if self.no_route * self.cfg.monitor_every_s >= self.cfg.dead_route_min * 60:
                self.close(0.0, "satilamadi")
            else:
                self.log(f"UYARI {p['symbol']} icin alici yok: {e}")
            return
        except ApiError as e:
            self.log(f"UYARI {p['symbol']} fiyati alinamadi: {e}")
            return
        self.no_route = 0
        p["peak"] = max(p["peak"], p["value"])
        reason = rules.exit_reason(p["cost"], p["value"], p["peak"],
                                   (now - p["opened_at"]) / 60, self.cfg) or force_close
        if reason:
            self.close(p["value"], reason)
        else:
            self.save()

    def close(self, proceeds, reason):
        p, now, s = self.s.position, self.clock(), self.s
        pnl = proceeds - p["cost"]
        s.cash += proceeds
        s.trades.append(dict(
            symbol=p["symbol"], address=p["address"], opened_at=p["opened_at"], closed_at=now,
            cost=p["cost"], proceeds=proceeds, pnl_usd=pnl, pnl_pct=pnl / p["cost"] * 100,
            reason=reason))
        s.position = None
        s.cooldown[p["address"]] = now + self.cfg.cooldown_min * 60
        s.peak_equity = max(s.peak_equity, s.cash)
        if s.cash <= s.peak_equity * (1 - self.cfg.max_drawdown_pct / 100):
            s.halted = True
        self.save()
        self.log(f"SATIS {p['symbol']} {reason}: %{pnl / p['cost'] * 100:+.1f} "
                 f"(${pnl:+.2f})  bakiye ${s.cash:.2f}")

    # --- main loop ---------------------------------------------------------
    def step(self):
        if self.s.position:
            self.watch()
            self.sleep(self.cfg.monitor_every_s)
        elif not any(self.try_buy(coin) for coin in self.scan()):
            self.sleep(self.cfg.scan_every_s)

    def run(self, hours):
        end = self.clock() + hours * 3600
        while self.clock() < end:
            if self.s.halted and not self.s.position:
                self.log("DURDU: azami dusus sinirina ulasildi.")
                return
            try:
                self.step()
            except Exception as e:  # unattended for days: log odd data and carry on
                self.log(f"HATA: {e!r}")
                self.sleep(self.cfg.scan_every_s)
        # Out of time: sell what is open. Retry until quoted or written off.
        while self.s.position:
            self.watch(force_close="calisma suresi bitti")
            if self.s.position:
                self.sleep(self.cfg.monitor_every_s)


def report(s):
    equity = s.cash + (s.position["value"] if s.position else 0)
    wins = [t for t in s.trades if t["pnl_usd"] > 0]
    losses = [t for t in s.trades if t["pnl_usd"] <= 0]
    rejected = {}
    for reason in s.verdicts.values():
        if reason:
            rejected[reason] = rejected.get(reason, 0) + 1

    def avg(ts):
        return sum(t["pnl_pct"] for t in ts) / len(ts) if ts else 0

    lines = [
        "=== SIMULASYON RAPORU (gercek para yok) ===",
        f"Bakiye          ${s.start:.2f} -> ${equity:.2f}  (%{(equity / s.start - 1) * 100:+.1f})",
        f"Taranan coin    {len(s.verdicts)}",
        f"Elenen coin     {sum(rejected.values())}",
        f"Islem           {len(s.trades)}  ({len(wins)} karli, {len(losses)} zararli)",
        f"En iyi haric    ${sum(t['pnl_usd'] for t in s.trades) - max((t['pnl_usd'] for t in s.trades), default=0):+.2f}"
        "  (en karli islem olmasaydi toplam kar/zarar)",
        f"Ortalama        kazanc %{avg(wins):+.1f}, kayip %{avg(losses):+.1f}",
    ]
    if s.position:
        lines.append(f"Acik pozisyon   {s.position['symbol']} (${s.position['value']:.2f})")
    if rejected:
        lines.append("Eleme nedenleri")
        lines += [f"  {n:5}  {r}" for r, n in sorted(rejected.items(), key=lambda x: -x[1])]
    return "\n".join(lines)
