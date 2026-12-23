"""US data: S&P 500 membership (Wikipedia), filings (SEC EDGAR), prices (Yahoo)."""
import io
import json
import os
import re
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from .engine import Data, rebalance_dates
from .http import Missing, fetch

API = ("https://en.wikipedia.org/w/api.php?action=query&format=json&prop=revisions"
       "&titles=List_of_S%26P_500_companies&rvlimit=500&rvprop=ids%7Ctimestamp")
# Weighted-average share count is in A-share units while the traded line is B.
SKIP = {"BRK-B"}
FLOW_TAGS = {
    "net_income": ["NetIncomeLoss", "ProfitLoss"],
    "gross_profit": ["GrossProfit"],
    "revenue": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues",
                "SalesRevenueNet", "RevenueFromContractWithCustomerIncludingAssessedTax"],
    "cost": ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold"],
    "cfo": ["NetCashProvidedByUsedInOperatingActivities",
            "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"],
}
STOCK_TAGS = {
    "equity": ["StockholdersEquity",
               "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
    "assets": ["Assets"],
}
SHARE_TAGS = ["WeightedAverageNumberOfDilutedSharesOutstanding",
              "WeightedAverageNumberOfSharesOutstandingBasic", "CommonStockSharesOutstanding"]


def snapshot(html):
    """ticker -> (CIK or None, sector) from one version of the Wikipedia page."""
    for t in pd.read_html(io.BytesIO(html), extract_links="body"):
        cols = {str(c).lower(): c for c in t.columns}
        symbol = next((c for k, c in cols.items() if k in ("symbol", "ticker symbol", "ticker")), None)
        sector = next((c for k, c in cols.items() if k.startswith("gics") and "sub" not in k), None)
        if symbol is None or sector is None or not 480 <= len(t) <= 520:
            continue
        out = {}
        for _, row in t.iterrows():
            cik = None
            for k, c in cols.items():
                text, link = row[c] if isinstance(row[c], tuple) else (row[c], None)
                m = re.search(r"cik=0*(\d{3,10})(?!\w)", link or "", re.I)
                if k == "cik" and str(text).isdigit():
                    cik = int(text)
                elif m and cik is None:
                    cik = int(m[1])
            out[str(row[symbol][0]).strip().replace(".", "-")] = (cik, row[sector][0])
        return out
    return None


def snapshots(folder, dates):
    """Index members as listed on Wikipedia at each date."""
    revs, more = [], ""
    while True:
        r = json.loads(fetch(f"{API}&rvend=2009-01-01T00:00:00Z{more}", folder))
        revs += next(iter(r["query"]["pages"].values()))["revisions"]
        if "continue" not in r:
            break
        more = "&rvcontinue=" + urllib.parse.quote(r["continue"]["rvcontinue"])
    out = {}
    for date in dates:
        older = [v["revid"] for v in revs if v["timestamp"][:10] < f"{date:%Y-%m-%d}"]
        for rev in older[:6]:      # step back past a vandalised or broken version
            snap = snapshot(fetch(f"https://en.wikipedia.org/w/index.php?oldid={rev}", folder, 3650))
            if snap:
                out[date] = snap
                break
    return out


def membership(snaps, index):
    """One ticker per company. Returns (member frame, ticker -> CIK, ticker -> sector, unknown)."""
    dates = sorted(snaps)
    cik_of, latest = {}, {}
    for d in dates:
        for t, (cik, _) in snaps[d].items():
            if cik:
                cik_of[t] = cik
    for d in dates:                # the last ticker used by a company is the one Yahoo keeps
        for t in sorted(snaps[d], reverse=True):
            if t in cik_of:
                latest[cik_of[t]] = t
    sector, unknown, member = {}, set(), pd.DataFrame(False, index, sorted(latest.values()))
    for a, b in zip(dates, dates[1:] + [index[-1] + pd.Timedelta(days=1)]):
        for t, (_, s) in snaps[a].items():
            if t in cik_of:
                name = latest[cik_of[t]]
                sector[name] = s
                member.loc[(index >= a) & (index < b), name] = True
            else:
                unknown.add(t)
    return member, {t: c for c, t in latest.items()}, sector, unknown


def _rows(facts, tags, units=("USD",)):
    """Every filed value of the listed tags. `priority` prefers earlier tags."""
    out = []
    for priority, tag in enumerate(tags):
        for unit in units:
            for f in ((facts.get(tag) or {}).get("units") or {}).get(unit, []):
                if f.get("form", "").startswith(("10-K", "10-Q")) and f.get("val") is not None:
                    out.append((f.get("start"), f["end"], f["filed"], priority, float(f["val"])))
    df = pd.DataFrame(out, columns=["start", "end", "filed", "priority", "val"])
    for c in ("start", "end", "filed"):
        df[c] = pd.to_datetime(df[c])
    return df.sort_values(["filed", "priority"])


def _ttm(df, end):
    """Twelve-month total ending at `end` from already-filed facts, or None."""
    df = df.assign(days=(df.end - df.start).dt.days)
    tol = pd.Timedelta(days=10)

    def pick(rows):
        return None if rows.empty else rows.sort_values(
            ["priority", "filed"], ascending=[True, False]).val.iloc[0]

    here = df[(df.end - end).abs() <= pd.Timedelta(days=3)]
    full = pick(here[here.days.between(350, 380)])
    if full is not None:
        return full
    ytd = here[here.days < 350]
    if ytd.empty:
        return None
    ytd = ytd.sort_values(["days", "priority", "filed"], ascending=[False, True, False]).iloc[0]
    year = df[df.days.between(350, 380) & ((df.end - ytd.start).abs() <= tol)]
    before = df[((df.end - (ytd.end - pd.DateOffset(years=1))).abs() <= tol)
                & ((df.days - ytd.days).abs() <= 10)]
    last_year, last_ytd = pick(year), pick(before)
    return None if last_year is None or last_ytd is None else last_year + ytd.val - last_ytd


def reports(ticker, payload):
    """One row per filing date with the figures known on the following day."""
    facts = json.loads(payload).get("facts", {}).get("us-gaap", {})
    flows = {k: _rows(facts, tags) for k, tags in FLOW_TAGS.items()}
    stocks = {k: _rows(facts, tags) for k, tags in STOCK_TAGS.items()}
    shares = _rows(facts, SHARE_TAGS, ("shares",))
    out = []
    for filed in sorted(stocks["assets"].filed.unique()):
        known = stocks["assets"][stocks["assets"].filed <= filed]
        end = known.end.max()
        row = dict(ticker=ticker, available=filed + pd.Timedelta(days=1), period_end=end)
        for k, df in stocks.items():
            v = df[(df.filed <= filed) & (df.end == end)].sort_values(
                ["priority", "filed"], ascending=[True, False]).val
            row[k] = v.iloc[0] if len(v) else None
        for k, df in flows.items():
            row[k] = _ttm(df[df.filed <= filed], end)
        if row["gross_profit"] is None and None not in (row["revenue"], row["cost"]):
            row["gross_profit"] = row["revenue"] - row["cost"]
        s = shares[(shares.filed <= filed) & (shares.val > 0)]
        s = s[s.end == s.end.max()].sort_values(["priority", "start"], ascending=[True, False])
        row["shares"] = s.val.iloc[0] if len(s) else None
        row["shares_filed"] = s.filed.iloc[0] if len(s) else None
        out.append(row)
    return pd.DataFrame(out)


def prices(ticker, folder):
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
           "?period1=1262304000&period2=4102444800&interval=1d&events=div%2Csplit")
    return parse_prices(fetch(url, folder, max_age_days=1))


def parse_prices(payload):
    """Daily adjusted close, close, volume and splits from Yahoo's reply."""
    r = json.loads(payload)["chart"]["result"][0]
    if not r.get("timestamp"):
        raise Missing("fiyat")
    idx = pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert(
        r["meta"]["exchangeTimezoneName"]).tz_localize(None).normalize()
    q = r["indicators"]["quote"][0]
    df = pd.DataFrame(dict(adj=r["indicators"]["adjclose"][0]["adjclose"], close=q["close"],
                           volume=q["volume"]), index=idx, dtype=float)
    events = ((r.get("events") or {}).get("splits") or {}).values()
    splits = pd.Series([e["numerator"] / e["denominator"] for e in events], dtype=float,
                       index=pd.DatetimeIndex([pd.to_datetime(e["date"], unit="s").normalize()
                                               for e in events]))
    return df[~df.index.duplicated(keep="last")], splits


def share_count(rep, splits, index):
    """Shares outstanding per day, in today's split units like Yahoo's close."""
    rep = rep.dropna(subset=["shares"])
    if rep.empty:
        return pd.Series(index=index, dtype=float)
    factor = [splits[splits.index > f].prod() for f in rep.shares_filed]
    s = pd.Series(rep.shares.values * factor, index=pd.DatetimeIndex(rep.available))
    return s.groupby(level=0).last().sort_index().reindex(index, method="ffill")


def load(folder, log=print):
    spy, _ = prices("SPY", folder)
    index = spy.index
    dates = [d for d in rebalance_dates(index, range(2, 13, 3)) if d.year >= 2011] + [index[-1]]
    member, cik, sector, unknown = membership(snapshots(folder, dates), index)
    names = [t for t in member.columns if t not in SKIP]

    def one(t):
        try:
            px, splits = prices(t, folder)
        except (Missing, KeyError, TypeError, IndexError):
            return t, "fiyat yok", None, None
        cache = os.path.join(folder, "sec", f"{t}.pkl")
        if os.path.exists(cache):
            rep = pd.read_pickle(cache)
        else:
            try:
                rep = reports(t, fetch(
                    f"https://data.sec.gov/api/xbrl/companyfacts/CIK{int(cik[t]):010}.json", folder))
            except Missing:
                return t, "SEC kaydi yok", None, None
            os.makedirs(os.path.dirname(cache), exist_ok=True)
            rep.to_pickle(cache)
        if rep.empty:
            return t, "SEC kaydi yok", None, None
        return t, None, px.reindex(index), rep, share_count(rep, splits, index)

    price, mcap, turnover, reps, missing = {}, {}, {}, [], {}
    with ThreadPoolExecutor(6) as pool:
        for n, r in enumerate(pool.map(one, names), 1):
            if r[1]:
                missing.setdefault(r[1], []).append(r[0])
            else:
                t, _, px, rep, sh = r
                price[t], mcap[t], turnover[t] = px.adj, px.close * sh, px.close * px.volume
                reps.append(rep)
            if n % 100 == 0:
                log(f"  ABD {n}/{len(names)}")
    price = pd.DataFrame(price)
    listed = member.loc["2012":].sum(axis=1)
    member = member.reindex(columns=price.columns)
    covered = (member & price.notna()).loc["2012":].sum(axis=1) / listed * 100
    notes = [f"Verisi bulunan endeks uyeleri: 2012 basi %{covered.iloc[0]:.0f}, "
             f"2016 basi %{covered.loc['2016':].iloc[0]:.0f}, 2021 basi "
             f"%{covered.loc['2021':].iloc[0]:.0f}, bugun %{covered.iloc[-1]:.0f}. "
             "Eksikler cogunlukla satin alinan veya batan sirketler."]
    notes += [f"{why}: {len(ts)} hisse" for why, ts in missing.items()]
    if unknown:
        notes.append(f"SEC kodu bulunamayan: {len(unknown)} hisse")
    return Data(price, pd.DataFrame(mcap), pd.DataFrame(turnover), pd.concat(reps),
                sector, spy.adj, member, notes)
