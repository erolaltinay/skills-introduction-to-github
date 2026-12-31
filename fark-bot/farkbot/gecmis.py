"""What the last 30 days would have given: Coinbase against Kraken, one look per hour.

The two closing prices of an hour are the last trades of that hour, often minutes apart, and there
is no order book behind them. Both make gaps look larger than they were, so this is a ceiling, not
an estimate. BtcTurk and Binance are not included: their history is not reachable here.
"""
import json
import time
import urllib.request

HOUR = 3600
PAIR = ("coinbase", "kraken")


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "farkbot-paper/1.0"})
    with urllib.request.urlopen(request, timeout=20) as r:
        return json.loads(r.read())


def closes(now=None):
    """{hour: (coinbase, kraken)} for finished hours in which both exchanges traded."""
    now = int(now or time.time()) // HOUR * HOUR
    d = get("https://api.kraken.com/0/public/OHLC?pair=XBTUSDT&interval=60")
    if d["error"]:
        raise ValueError(d["error"])
    # Kraken repeats the old price in an hour without trades (count 0): that is not a quote.
    kraken = {int(r[0]): float(r[4]) for r in d["result"]["XBTUSDT"] if r[7] > 0 and r[0] < now}
    coinbase, begin = {}, min(kraken)
    while begin < now:
        end = min(begin + 299 * HOUR, now)
        for r in get("https://api.exchange.coinbase.com/products/BTC-USDT/candles?granularity=3600"
                     f"&start={begin}&end={end}"):
            coinbase[int(r[0])] = float(r[4])
        begin = end + HOUR
        time.sleep(0.5)
    return {h: (coinbase[h], kraken[h]) for h in sorted(kraken) if h in coinbase}


def replay(prices, fee_a, fee_b, margin, size):
    """Trade every hour whose gap beats both fees plus the margin, at those very prices."""
    out = {"saat": len(prices), "firsat": 0, "kar": 0.0, "en_buyuk": 0.0, "tipik": 0.0}
    gaps = []
    for a, b in prices.values():
        low, high, fee_low, fee_high = (a, b, fee_a, fee_b) if a < b else (b, a, fee_b, fee_a)
        gaps.append(high / low - 1)
        profit = size * (high / low - 1 - fee_low - fee_high * high / low)
        if profit > size * margin:
            out["firsat"] += 1
            out["kar"] += profit
    if gaps:
        out["en_buyuk"], out["tipik"] = max(gaps), sorted(gaps)[len(gaps) // 2]
    return out


def report(cfg, prices):
    fees = [cfg["borsalar"][n]["ucret_yuzde"] / 100 for n in PAIR]
    margin, size = cfg["guvenlik_payi_yuzde"] / 100, cfg["islem_tutari_usdt"]
    if not prices:
        return "Geçmiş fiyat alınamadı."
    day = lambda t: time.strftime("%d.%m.%Y", time.gmtime(t))
    real, low = replay(prices, *fees, margin, size), replay(prices, 0.001, 0.001, margin, size)
    return "\n".join([
        f"{' - '.join(PAIR)}, {day(min(prices))} - {day(max(prices))}, {real['saat']} saat (üst sınır)",
        f"Saat sonu farkı: tipik %{real['tipik'] * 100:.3f}, en büyük %{real['en_buyuk'] * 100:.3f}, "
        f"gereken yaklaşık %{(sum(fees) + margin) * 100:.2f}",
        f"Ayardaki ücretlerle: {real['firsat']} fırsat, {real['kar']:+.2f} USDT",
        f"Her borsada %0,10 ücretle: {low['firsat']} fırsat, {low['kar']:+.2f} USDT"])
