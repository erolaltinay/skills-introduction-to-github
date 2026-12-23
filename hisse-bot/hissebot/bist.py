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
    raise RuntimeError(f"gecersiz yanit: {url}")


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


def prices(ticker, folder, end):
    path = os.path.join(folder, "fiyat", f"{ticker}.pkl")
    if os.path.exists(path):
        return pd.read_pickle(path)
    try:
        out = parse_prices(fetch_data(f"{DATA}/HisseTekil?hisse={ticker}&startdate=01-01-2010"
                                      f"&enddate={end:%d-%m-%Y}", folder))
    except Missing:
        out = pd.DataFrame()       # listed in the report as a share without prices
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out.to_pickle(path)
    return out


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


def reports(ticker, folder, last_year):
    path = os.path.join(folder, "mali", f"{ticker}.pkl")
    if os.path.exists(path):
        return pd.read_pickle(path)
    years, rows = list(range(last_year, 2009, -1)), []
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


def load(folder, log=print):
    sectors = company_list(folder)
    today = pd.Timestamp.now(tz="Europe/Istanbul").tz_localize(None).normalize()
    got = {}
    with ThreadPoolExecutor(4) as pool:
        for n, (t, p) in enumerate(zip(sectors, pool.map(
                lambda t: prices(t, folder, today), sectors)), 1):
            if not p.empty:
                got[t] = p
            if n % 50 == 0:
                log(f"  BIST fiyat {n}/{len(sectors)}")
    price, mcap, turnover = (pd.DataFrame({t: p[c] for t, p in got.items()}).sort_index()
                             for c in ("price", "mcap", "turnover"))
    market = pd.concat([p[["xu100", "usdtry"]] for p in got.values()]).groupby(level=0).median()

    # Financials are only needed for shares that were ever liquid enough to be chosen.
    top, liquid = MARKETS["bist"].top_by_turnover, set()
    for d in rebalance_dates(price.index, range(1, 13)) + [price.index[-1]]:
        m = turnover.loc[:d].iloc[-126:].fillna(0).median()
        liquid |= set(m[m > 0].nlargest(top + 20).index)
    liquid = sorted(liquid)
    reps, none = [], []
    with ThreadPoolExecutor(4) as pool:
        for n, (t, r) in enumerate(zip(liquid, pool.map(
                lambda t: reports(t, folder, today.year - 1), liquid)), 1):
            reps.append(r) if len(r) else none.append(t)
            if n % 50 == 0:
                log(f"  BIST mali {n}/{len(liquid)}")
    absent = sorted(set(sectors) - set(got))
    notes = [f"Kaynakta fiyati olmayan {len(absent)} hisse: {', '.join(absent[:10])}",
             f"{len(price.columns)} hissenin fiyati, {len(liquid) - len(none)} hissenin mali verisi var; "
             f"{len(none)} hissede mali veri yok.",
             "Liste bugunku sirketlerden olusuyor: borsadan cikan veya batan sirketler eksik.",
             "BIST 100 temettuleri icermez, hisse fiyatlari icerir: bu fark botun lehine."]
    d = Data(price, mcap, turnover, pd.concat(reps, ignore_index=True), sectors,
             market.xu100.ffill(), None, notes)
    d.usdtry = market.usdtry.ffill()
    return d
