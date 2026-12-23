"""Do shares rise after contract and investment news on KAP? Rules: STRATEJILER.md. No network here."""
import re

import numpy as np
import pandas as pd

from .engine import eligible
from .haber import lower

HORIZONS = (5, 21, 63)
LAST_HOUR = 17                     # later news can only be bought at the next day's close
LIMIT_UP = 0.095                   # a share closing at its daily limit has no sellers
FREE = "özel durum açıklaması"
DEAL_SUBJECT = {"yeni iş ilişkisi", "ihale süreci / sonucu"}
DEAL = re.compile(r"sözleşme\S* imza|yeni iş ilişki|sipariş|ihale\S* kazan|ihale sonu|iş anlaşma|anlaşma\S* imza")
NOT_DEAL = re.compile(r"fesih|fesh|iptal|sona er|değişikli|kredi|toplu iş|likidite|kira|esas sözleşme|"
                      r"ana sözleşme|derecelendirme|kaybed|erteleme|aracılık|piyasa yapıcı")
INVEST_SUBJECT = {"maddi duran varlık alımı", "finansal duran varlık edinimi"}
INVEST = re.compile(r"yatırım karar|yeni yatırım|kapasite art|yeni tesis|yeni fabrika|yatırım teşvik|"
                    r"tesis\S* yatırım|fabrika\S* yatırım|devreye al")
NOT_INVEST = re.compile(r"satış|satım|durdur|yangın|iptal|vazgeç|yatırım fon|girişim sermayesi")
UNITS = {"bin": 1e3, "milyon": 1e6, "milyar": 1e9}
AMOUNT = re.compile(r"(\d{1,3}(?:[.,]\d{3})+(?:[.,]\d{1,2})?|\d+(?:[.,]\d+)?)\s*[-,]*\s*(bin|milyon|milyar)?\s*"
                    r"(tl\b|türk liras|try\b|usd|abd dolar|amerikan dolar|dolar|\$|eur\b|euro|avro|€)")


def kind(subject, summary):
    """'anlasma', 'yatirim' or None, from the title alone."""
    s, text = lower(subject).strip(), lower(summary)
    if (s in DEAL_SUBJECT or s == FREE and DEAL.search(text)) and not NOT_DEAL.search(text):
        return "anlasma"
    if (s in INVEST_SUBJECT or s == FREE and INVEST.search(text)) and not NOT_INVEST.search(text):
        return "yatirim"
    return None


def number(text, unit=False):
    """Turkish or English thousands separators: '1.250.000,50' and '1,250,000.50'.

    Before a unit such as 'milyon' a single comma is a decimal: '3,265 milyar'."""
    digits = re.split(r"[.,]", text)
    if len(digits) > 1 and (len(digits[-1]) != 3 or unit and len(digits) == 2 and "," in text):
        return float("".join(digits[:-1]) + "." + digits[-1])
    return float("".join(digits))


def amount(text, usdtry, eurtry):
    """Largest money amount named in the text, in lira."""
    best = None
    for value, unit, money in AMOUNT.findall(lower(text)):
        rate = 1 if money.startswith(("tl", "türk", "try")) else eurtry if money[0] in "ea€" and money != "abd dolar" \
            and not money.startswith("amerikan") else usdtry
        total = number(value, bool(unit)) * rate
        if len(re.findall(r"[.,]", value)) < 2:        # '37.824.363 milyon' is a typing mistake
            total *= UNITS.get(unit, 1)
        best = total if best is None else max(best, total)
    return best


def collect(rows, names, index):
    """One event per share, kind and decision day."""
    out, wanted = [], set(names)
    for x in rows:
        k = kind(x["subject"], x["summary"])
        if not k:
            continue
        when = pd.to_datetime(x["publishDate"], format="%d.%m.%Y %H:%M:%S")
        day = when.normalize() + pd.Timedelta(days=int(when.hour >= LAST_HOUR))
        i = index.searchsorted(day)
        if i < len(index):
            out += [dict(hisse=t, tur=k, gun=index[i], no=x["disclosureIndex"], baslik=x["summary"])
                    for t in re.split(r"[,\s]+", x["stockCodes"] or "") if t in wanted]
    return pd.DataFrame(out).sort_values("no").drop_duplicates(["hisse", "tur", "gun"]).reset_index(drop=True)


def measure_events(events, d, rules, market):
    """Return after each event minus the average candidate and minus the index, for each horizon."""
    price = d.price.ffill()
    daily = price.pct_change(fill_method=None)
    cache, rows = {}, []
    for e in events.itertuples():
        i = price.index.get_loc(e.gun)
        if e.gun not in cache:
            names = eligible(d, e.gun, rules, market)
            later = {h: price.iloc[i + h][names] / price.iloc[i][names] - 1 for h in HORIZONS if i + h < len(price)}
            cache[e.gun] = names, later
        names, later = cache[e.gun]
        if e.hisse not in names or daily.at[e.gun, e.hisse] >= LIMIT_UP:
            continue
        r = dict(hisse=e.hisse, tur=e.tur, gun=e.gun, no=e.no)
        for h, v in later.items():
            base = d.benchmark.iloc[i + h] / d.benchmark.iloc[i] - 1
            r[f"aday{h}"], r[f"endeks{h}"] = v[e.hisse] - v.mean(), v[e.hisse] - base
        rows.append(r)
    return pd.DataFrame(rows)


def average(values, days):
    """Mean of monthly means and its t value: news of one month moves together."""
    v = pd.Series(np.asarray(values, dtype=float), index=pd.DatetimeIndex(days)).dropna()
    m = v.groupby([v.index.year, v.index.month]).mean()
    return m.mean(), m.mean() / (m.std() / np.sqrt(len(m))), len(v)
