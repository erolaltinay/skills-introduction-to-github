"""Public BTC/USDT order books. No account, no key, and no way to send an order."""
import json
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

URLS = {
    "binance": "https://api.binance.com/api/v3/depth?symbol=BTCUSDT&limit=20",
    "btcturk": "https://api.btcturk.com/api/v2/orderbook?pairSymbol=BTCUSDT&limit=20",
    "coinbase": "https://api.exchange.coinbase.com/products/BTC-USDT/book?level=2",
    "kraken": "https://api.kraken.com/0/public/Depth?pair=XBTUSDT&count=20",
}
TIMEOUT = 1.5  # an answer slower than this is too old to compare with the others
FROZEN = 60    # seconds without any change before a book counts as stuck
PAUSE = 30     # seconds to leave an exchange alone after it says "too many requests"


class Refused(Exception):
    """The exchange does not serve this location."""


class Busy(Exception):
    """The exchange asked us to slow down."""


def parse(name, raw):
    d = json.loads(raw)
    if name == "btcturk":
        d = d["data"]
    elif name == "kraken":
        if d["error"]:
            raise ValueError(d["error"])
        d = next(iter(d["result"].values()))
    book = {side: [(float(x[0]), float(x[1])) for x in d[side]] for side in ("bids", "asks")}
    book["bids"].sort(reverse=True)
    book["asks"].sort()
    if not book["bids"] or not book["asks"] or book["bids"][0][0] >= book["asks"][0][0]:
        raise ValueError("empty or crossed book")
    return book


def fetch(name):
    request = urllib.request.Request(URLS[name], headers={"User-Agent": "farkbot-paper/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as r:
            return parse(name, r.read())
    except urllib.error.HTTPError as e:
        if e.code in (403, 451):
            raise Refused(e.code) from e
        if e.code in (418, 429):
            raise Busy(e.code) from e
        raise


class Market:
    def __init__(self, names, fetch=fetch, clock=time.time, log=print):
        self.names, self.fetch, self.clock, self.log = list(names), fetch, clock, log
        self.pool = ThreadPoolExecutor(max(1, len(self.names)))
        self.last, self.changed, self.wait, self.errors = {}, {}, {}, {}

    def books(self):
        """One simultaneous look at every exchange; those without a fresh answer are left out."""
        start = self.clock()
        jobs = {n: self.pool.submit(self.fetch, n) for n in self.names if self.wait.get(n, 0) <= start}
        out = {}
        for name, job in jobs.items():
            try:
                book = job.result()
            except Refused as e:
                self.names.remove(name)
                self.log(f"{name}: bu konumdan erişim vermiyor (kod {e}), bu çalışmada kullanılmayacak.")
                continue
            except Busy:
                self.wait[name] = self.clock() + PAUSE
                self.errors[name] = self.errors.get(name, 0) + 1
                continue
            except Exception:
                self.errors[name] = self.errors.get(name, 0) + 1
                continue
            now = self.clock()
            if book != self.last.get(name):
                self.last[name], self.changed[name] = book, now
            if now - self.changed[name] < FROZEN:
                out[name] = book
        return out
