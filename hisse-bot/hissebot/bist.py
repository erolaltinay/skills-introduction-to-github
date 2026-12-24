"""Borsa Istanbul data from Is Yatirim's public pages (undocumented, may change)."""
import io
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from .config import MARKETS
from .engine import Data, rebalance_dates
from .http import Missing, fetch

SITE = "https://www.isyatirim.com.tr"
DATA = SITE + "/_layouts/15/IsYatirim.Website/Common/Data.aspx"
GROUPS = ("XI_29", "UFRS", "UFRS_K")
# First code that has a value wins. Banks have no gross profit or comparable cash flow.
ITEMS = {
    "XI_29": dict(net_income=["3Z", "3L"], gross_profit=["3D"], cfo=["4C"],
                  equity=["2O", "2N"], assets=["1BL"]),
    "UFRS": dict(net_income=["3Z"], gross_profit=[], cfo=[], equity=["2O"], assets=["1Z"]),
}
ITEMS["UFRS_K"] = ITEMS["UFRS"]


def published(year):
    """Safe assumption for when annual reports are out; exact dates are not in the source.

    Inflation accounting (2023 onwards) came with a ten week extension.
    """
    return pd.Timestamp(year, 12, 31) + pd.Timedelta(days=150 if year >= 2023 else 90)

MAX_MOVE = 0.25


class Unreliable(Exception):
    """The source kept failing for this request."""


def fetch_data(url, folder, tries=6):
    """The busy server sometimes answers with a non-JSON page: wait and ask again.

    A proper reply that reports an error twice means the source has no usable record.
    """
    refused = 0
    for attempt in range(tries):
        body = fetch(url, folder, cache=False)
        try:
            if json.loads(body).get("ok"):
                return body
            refused += 1
        except ValueError:
            pass
        if refused == 2:
            raise Missing(url)
        time.sleep(min(10 * 2 ** attempt, 120))
    raise Unreliable(url)


def company_list(folder):
    html = fetch(f"{SITE}/tr-tr/analiz/hisse/Sayfalar/Temel-Degerler-Ve-Oranlar.aspx", folder)
    t = next(t for t in pd.read_html(io.BytesIO(html)) if "Sektör" in t.columns)
    return dict(zip(t["Kod"], t["Sektör"]))


def parse_prices(payload):
    v = pd.DataFrame(json.loads(payload).get("value") or [])
    if v.empty:
        return v
    v.index = pd.to_datetime(v.HGDG_TARIH, format="%d-%m-%Y")
    out = v[["HGDG_KAPANIS", "PD", "HGDG_HACIM", "END_DEGER", "DD_DEGER"]].astype(float)
    out.columns = ["price", "mcap", "turnover", "xu100", "usdtry"]
    out = out[~out.index.duplicated(keep="last")].sort_index()
    return out.where(out > 0)


def prices(ticker, folder, end, first=2010):
    path = os.path.join(folder, "fiyat", f"{ticker}.pkl")
    if os.path.exists(path):
        return pd.read_pickle(path)
    def ask(a, b, tries):
        return parse_prices(fetch_data(f"{DATA}/HisseTekil?hisse={ticker}&startdate={a:%d-%m-%Y}"
                                       f"&enddate={b:%d-%m-%Y}", folder, tries))

    try:
        out = ask(pd.Timestamp(first, 1, 1), end, 2)
    except (Missing, Unreliable, OSError):
        # Some long histories always fail in one piece: ask for a few years at a time.
        parts = []
        for y in range(first, end.year + 1, 3):
            try:
                parts.append(ask(pd.Timestamp(y, 1, 1), min(end, pd.Timestamp(y + 2, 12, 31)), 4))
            except Missing:
                pass
        parts = [x for x in parts if not x.empty]
        out = pd.concat(parts) if parts else pd.DataFrame()   # empty = listed in the report
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out.to_pickle(path)
    return out


def recent(ticker, since, until, folder):
    """Daily closes of the last weeks, with some days before `since` to compare with other sources."""
    since = since - pd.Timedelta(days=12)
    time.sleep(1)
    p = parse_prices(fetch_data(f"{DATA}/HisseTekil?hisse={ticker}&startdate={since:%d-%m-%Y}"
                                f"&enddate={until:%d-%m-%Y}", folder, 4))
    if p.empty:
        raise Missing(ticker)
    return p.price


def parse_reports(ticker, group, years, payload):
    items = {r["itemCode"]: r for r in json.loads(payload).get("value") or []}
    out = []
    for n, year in enumerate(years, 1):
        row = dict(ticker=ticker, available=published(year), period_end=pd.Timestamp(year, 12, 31))
        for name, codes in ITEMS[group].items():
            found = [items[c][f"value{n}"] for c in codes if c in items and items[c][f"value{n}"]]
            row[name] = float(found[0]) if found else None
        if row["assets"]:
            out.append(row)
    return out


def reports(ticker, folder, last_year, first=2010):
    path = os.path.join(folder, "mali", f"{ticker}.pkl")
    if os.path.exists(path):
        return pd.read_pickle(path)
    years, rows = list(range(last_year, first - 1, -1)), []
    years += [years[-1] - 1 - i for i in range(-len(years) % 4)]
    for group in GROUPS:
        for i in range(0, len(years), 4):
            part = years[i:i + 4]
            q = "&".join(f"year{n}={y}&period{n}=12" for n, y in enumerate(part, 1))
            rows += parse_reports(ticker, group, part, fetch_data(
                f"{DATA}/MaliTablo?companyCode={ticker}&exchange=TRY&financialGroup={group}&{q}",
                folder))
            if not rows and i == 0:
                break              # wrong statement type or a new listing: try the next group
        if rows:
            break
    out = pd.DataFrame(rows)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out.to_pickle(path)
    return out


def gather(job, names, label, log):
    """Run `job` for every share. One stubborn share is reported, many stop the run."""
    def safe(t):
        try:
            return job(t)
        except (Unreliable, OSError):
            return None

    out, failed = {}, []
    with ThreadPoolExecutor(4) as pool:
        for n, (t, r) in enumerate(zip(names, pool.map(safe, names)), 1):
            if r is None:
                failed.append(t)
            else:
                out[t] = r
            if n % 50 == 0:
                log(f"  BIST {label} {n}/{len(names)}")
    if len(failed) > 0.02 * len(names):
        raise RuntimeError(f"{label}: {len(failed)} hisse indirilemedi, tekrar calistirin: {failed}")
    return out, failed


def clean(price, mcap):
    """Remove faulty records with one mechanical rule for every share.

    Around splits the source sometimes shows a wrong market value for a day: the ratio of value
    to adjusted price is replaced by its median over the last 5 days. Daily moves were limited to
    about 20% or less, so a larger one is a faulty adjustment and is taken out of the return.
    """
    ratio = (mcap / price).rolling(5, min_periods=1).median()
    value = (price * ratio).where(mcap.notna())
    move = price / price.ffill().shift() - 1
    jump = move.where(move.abs() > MAX_MOVE)
    # Rescale everything before each jump so that the day itself shows no change.
    factor = (1 + jump).fillna(1)[::-1].cumprod()[::-1].shift(-1).fillna(1)
    return price * factor, value, int(jump.notna().sum().sum())


def load(folder, log=print, light=False):
    """`light` loads only what today's choice needs: about 4 years of prices, 3 of reports."""
    sectors = company_list(folder)
    today = pd.Timestamp.now(tz="Europe/Istanbul").tz_localize(None).normalize()
    got, failed = gather(lambda t: prices(t, folder, today, today.year - 4 if light else 2010), list(sectors), "fiyat", log)
    got = {t: p for t, p in got.items() if not p.empty}
    price, mcap, turnover = (pd.DataFrame({t: p[c] for t, p in got.items()}).sort_index()
                             for c in ("price", "mcap", "turnover"))
    market = pd.concat([p[["xu100", "usdtry"]] for p in got.values()]).groupby(level=0).median()

    # Financials are only needed for shares that were ever liquid enough to be chosen.
    top, liquid = MARKETS["bist"].top_by_turnover, set()
    for d in ([] if light else rebalance_dates(price.index, range(1, 13))) + [price.index[-1]]:
        m = turnover.loc[:d].iloc[-126:].fillna(0).median()
        liquid |= set(m[m > 0].nlargest(top + 20).index)
    liquid = sorted(liquid)
    found, failed_reports = gather(lambda t: reports(t, folder, today.year - 1, today.year - 3 if light else 2010), liquid, "mali", log)
    reps = [r for r in found.values() if len(r)]
    price, mcap, faulty = clean(price, mcap)
    absent = sorted(set(sectors) - set(got))
    notes = [f"Kaynakta fiyati olmayan {len(absent)} hisse: {', '.join(absent[:10])}",
             f"{len(price.columns)} hissenin fiyati, {len(reps)} hissenin mali verisi var; "
             f"{len(liquid) - len(reps)} hissede mali veri yok.",
             f"Indirilemeyen: {', '.join(failed + failed_reports) or 'yok'}",
             f"Gunluk siniri asan {faulty} hatali fiyat sicramasi getiriden cikarildi.",
             "Liste bugunku sirketlerden olusuyor: borsadan cikan veya batan sirketler eksik.",
             "BIST 100 temettuleri icermez, hisse fiyatlari icerir: bu fark botun lehine."]
    table = pd.concat(reps, ignore_index=True)
    figures = ["net_income", "gross_profit", "cfo", "equity", "assets"]
    table[figures] = table[figures].apply(pd.to_numeric)      # None -> missing
    d = Data(price, mcap, turnover, table, sectors,
             market.xu100.ffill(), None, notes)
    d.usdtry = market.usdtry.ffill()
    return d
