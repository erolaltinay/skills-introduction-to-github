"""Watches the price gap between exchanges and trades it with pretend money."""
import csv
import json
import os
import time
from datetime import datetime

GAPS = ["zaman", "tarama", "en_iyi_fark_yuzde", "al", "sat", "gereken_yuzde", "en_iyi_net_yuzde"]
CHANCES = ["zaman", "al", "sat", "alis", "satis", "fark_yuzde", "gereken_yuzde", "beklenen_kar"]
TRADES = ["zaman", "al", "sat", "btc", "odenen", "alinan", "ucret", "kar", "sonuc"]


def fill(levels, qty):
    """Average price for qty when it eats through the order book, or None if too thin."""
    left, total = qty, 0.0
    for price, size in levels:
        take = min(left, size)
        total += take * price
        left -= take
        if left <= qty * 1e-9:
            return total / qty
    return None


def outcome(buy_book, sell_book, qty, buy_fee, sell_fee):
    """What buying qty here and selling it there costs and brings, fees included."""
    a, b = fill(buy_book["asks"], qty), fill(sell_book["bids"], qty)
    if a is None or b is None:
        return None
    fee = qty * a * buy_fee + qty * b * sell_fee
    return {"alis": a, "satis": b, "odenen": qty * a, "alinan": qty * b, "ucret": fee,
            "kar": qty * (b - a) - fee}


class Bot:
    def __init__(self, cfg, market, folder="data", clock=time.time, sleep=time.sleep, log=print):
        self.cfg, self.market, self.folder = cfg, market, folder
        self.clock, self.sleep, self.log = clock, sleep, log
        self.fee = {n: x["ucret_yuzde"] / 100 for n, x in cfg["borsalar"].items()}
        self.margin = cfg["guvenlik_payi_yuzde"] / 100
        self.open, self.pending, self.minute = set(), [], None
        self.path = os.path.join(folder, "durum.json")
        self.state = None
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as f:
                self.state = json.load(f)

    def stamp(self):
        return datetime.fromtimestamp(self.clock()).strftime("%Y-%m-%d %H:%M:%S")

    def write(self, name, header, row):
        os.makedirs(self.folder, exist_ok=True)
        path = os.path.join(self.folder, name)
        new = not os.path.exists(path)
        with open(path, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, header)
            if new:
                w.writeheader()
            w.writerow({k: round(v, 8) if isinstance(v, float) else v for k, v in row.items()})

    def save(self):
        os.makedirs(self.folder, exist_ok=True)
        with open(self.path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(self.state, f, indent=1)
        os.replace(self.path + ".tmp", self.path)

    def start(self, books):
        """Half of each exchange's share waits as USDT, half as BTC: a gap closes long before
        coins could be sent from one exchange to another."""
        share = self.cfg["baslangic_bakiye_usdt"] / len(books) / 2
        self.state = {
            "baslangic": self.stamp(), "tarama": 0, "eksik_tarama": 0, "saniye": 0.0, "kar": 0.0,
            "usdt": {n: share for n in books},
            "btc": {n: share / b["asks"][0][0] for n, b in books.items()},
        }

    def best(self, books):
        """Every buy-here-sell-there route, judged for the configured trade size."""
        out = []
        for a in books:
            for b in books:
                if a == b:
                    continue
                qty = self.cfg["islem_tutari_usdt"] / books[a]["asks"][0][0]
                r = outcome(books[a], books[b], qty, self.fee[a], self.fee[b])
                if r:
                    out.append({"al": a, "sat": b, **r, "fark": r["satis"] / r["alis"] - 1,
                                "gereken": self.fee[a] + self.fee[b] + self.margin,
                                "net": r["kar"] / r["odenen"]})
        return out

    def trade(self, books):
        """Carry out trades that have waited out the delay, at the prices of now."""
        now, waiting = self.clock(), []
        for when, a, b in self.pending:
            if now < when:
                waiting.append((when, a, b))
                continue
            row = {"zaman": self.stamp(), "al": a, "sat": b, "btc": 0.0, "odenen": 0.0, "alinan": 0.0,
                   "ucret": 0.0, "kar": 0.0}
            usdt, btc = self.state["usdt"], self.state["btc"]
            if a not in books or b not in books:
                self.write("islemler.csv", TRADES, {**row, "sonuc": "fiyat yok, yapılmadı"})
                continue
            price = books[a]["asks"][0][0]
            # 1% spare so that a price moving through the book cannot overdraw the account
            qty = min(self.cfg["islem_tutari_usdt"] / price, btc.get(b, 0.0),
                      usdt.get(a, 0.0) / price / (1 + self.fee[a]) * 0.99)
            r = outcome(books[a], books[b], qty, self.fee[a], self.fee[b]) if qty * price >= 10 else None
            if r is None:
                self.write("islemler.csv", TRADES, {**row, "sonuc": "bakiye ya da derinlik yetmedi"})
                continue
            usdt[a] -= r["odenen"] * (1 + self.fee[a])
            btc[a] += qty
            btc[b] -= qty
            usdt[b] += r["alinan"] * (1 - self.fee[b])
            self.state["kar"] += r["kar"]
            self.write("islemler.csv", TRADES, {**row, "btc": qty, "sonuc": "yapıldı",
                       **{k: r[k] for k in ("odenen", "alinan", "ucret", "kar")}})
            self.log(f"{self.stamp()} sahte işlem: {a} al, {b} sat, kâr {r['kar']:+.3f} USDT")
        self.pending = waiting

    def record(self, routes):
        """Keep the best gap of every minute."""
        top, net = max(routes, key=lambda r: r["fark"]), max(r["net"] for r in routes)
        key = self.stamp()[:16]
        if self.minute and self.minute["zaman"] != key:
            self.flush()
        m = self.minute or {"zaman": key, "tarama": 0, "en_iyi_fark_yuzde": float("-inf"),
                            "en_iyi_net_yuzde": float("-inf")}
        m["tarama"] += 1
        if top["fark"] * 100 > m["en_iyi_fark_yuzde"]:
            m.update(en_iyi_fark_yuzde=top["fark"] * 100, al=top["al"], sat=top["sat"],
                     gereken_yuzde=top["gereken"] * 100)
        m["en_iyi_net_yuzde"] = max(m["en_iyi_net_yuzde"], net * 100)
        self.minute = m

    def flush(self):
        if self.minute:
            self.write("farklar.csv", GAPS, self.minute)
            self.minute = None

    def step(self):
        books = self.market.books()
        if self.state is None:
            if len(books) < 2:
                return None
            self.start(books)
        self.trade(books)
        routes = self.best(books)
        if not routes:
            self.state["eksik_tarama"] += 1
            return None
        self.state["tarama"] += 1
        self.record(routes)
        good = {(r["al"], r["sat"]): r for r in routes if r["net"] > self.margin}
        for (a, b), r in good.items():
            if (a, b) in self.open:
                continue  # still the same gap, not a new one
            self.write("firsatlar.csv", CHANCES, {
                "zaman": self.stamp(), "al": a, "sat": b, "alis": r["alis"], "satis": r["satis"],
                "fark_yuzde": r["fark"] * 100, "gereken_yuzde": r["gereken"] * 100, "beklenen_kar": r["kar"]})
            self.pending.append((self.clock() + self.cfg["gecikme_saniye"], a, b))
        self.open = set(good)
        return max(routes, key=lambda r: r["fark"])

    def run(self, minutes=None):
        begin = last = shown = self.clock()
        try:
            while minutes is None or self.clock() - begin < minutes * 60:
                tick = self.clock()
                top = self.step()
                now = self.clock()
                if self.state:
                    self.state["saniye"] += now - last
                    self.save()
                last = now
                if top and (now - shown >= 60 or shown == begin):
                    shown = now
                    self.log(f"{self.stamp()} en iyi fark %{top['fark'] * 100:.3f} ({top['al']} al, "
                             f"{top['sat']} sat), gereken %{top['gereken'] * 100:.2f}, "
                             f"toplam kâr {self.state['kar']:+.3f} USDT")
                gap = self.cfg["gecikme_saniye"] if self.pending else self.cfg["tarama_araligi_saniye"]
                self.sleep(max(0.0, gap - (self.clock() - tick)))
        except KeyboardInterrupt:
            self.log("Durduruldu.")
        finally:
            self.flush()
            if self.state:
                self.save()


def rows(folder, name):
    path = os.path.join(folder, name)
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def report(cfg, folder="data"):
    path = os.path.join(folder, "durum.json")
    if not os.path.exists(path):
        return "Henüz kayıt yok. Önce: python3 -m farkbot basla"
    with open(path, encoding="utf-8") as f:
        s = json.load(f)
    gaps, chances, trades = (rows(folder, n) for n in ("farklar.csv", "firsatlar.csv", "islemler.csv"))
    done = [float(t["kar"]) for t in trades if t["sonuc"] == "yapıldı"]
    start = cfg["baslangic_bakiye_usdt"]
    out = [f"Başlangıç: {s['baslangic']}, izlenen süre: {s['saniye'] / 3600:.2f} saat, "
           f"{s['tarama']} karşılaştırma ({s['eksik_tarama']} kez yeterli fiyat gelmedi)",
           f"Borsalar: {', '.join(s['usdt'])}",
           f"Fırsat: {len(chances)}, yapılan sahte işlem: {len(done)}, yapılamayan: {len(trades) - len(done)}",
           f"Ücretlerden sonra kazandıran: {sum(x > 0 for x in done)}, kaybettiren: {sum(x <= 0 for x in done)}",
           f"En büyük kayıp: {min([0.0, *done]):.3f} USDT",
           f"Toplam sonuç: {s['kar']:+.3f} USDT (%{s['kar'] / start * 100:+.3f})"]
    if gaps:
        best = max(gaps, key=lambda g: float(g["en_iyi_fark_yuzde"]))
        middle = sorted(float(g["en_iyi_fark_yuzde"]) for g in gaps)[len(gaps) // 2]
        out += [f"Dakikaların en iyi farkı: tipik %{middle:.3f}, en büyük "
                f"%{float(best['en_iyi_fark_yuzde']):.3f} ({best['al']} al, {best['sat']} sat; "
                f"gereken %{float(best['gereken_yuzde']):.2f})",
                f"Ücretlerden sonra en iyi an: %{max(float(g['en_iyi_net_yuzde']) for g in gaps):+.3f}"]
    return "\n".join(out)
