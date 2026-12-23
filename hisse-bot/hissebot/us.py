"""US data: S&P 500 membership (Wikipedia), filings (SEC EDGAR), prices (Yahoo)."""
import io
import json
import os
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from .engine import Data
from .http import Missing, fetch

WIKI = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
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


def membership(html, index):
    """(member frame, current table). Rebuilt by undoing index changes one by one."""
    tables = pd.read_html(io.BytesIO(html))
    now = next(t for t in tables if "Symbol" in t.columns)
    log = next(t for t in tables if t.columns.nlevels == 2 and "Added" in t.columns.get_level_values(0))
    dates = pd.to_datetime(log.iloc[:, 0], errors="coerce", format="mixed")
    changes = pd.DataFrame(dict(date=dates, add=log[("Added", "Ticker")],
                                drop=log[("Removed", "Ticker")])).dropna(subset="date")

    def norm(t):
        return str(t).strip().replace(".", "-")

    current = {norm(t) for t in now.Symbol}
    member = pd.DataFrame(False, index, sorted(
        current | {norm(t) for c in ("add", "drop") for t in changes[c].dropna()}))
    upper = index[-1] + pd.Timedelta(days=1)
    for date, group in changes.sort_values("date", ascending=False).groupby("date", sort=False):
        member.loc[(index >= date) & (index < upper), sorted(current)] = True
        upper = min(upper, date)
        current -= {norm(t) for t in group["add"].dropna()}
        current |= {norm(t) for t in group["drop"].dropna()}
    member.loc[index < upper, sorted(current)] = True
    now = now.assign(ticker=now.Symbol.map(norm))
    return member, now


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
    """Daily adjusted close, close, volume and splits from Yahoo."""
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
           "?period1=1262304000&period2=4102444800&interval=1d&events=div%2Csplit")
    r = json.loads(fetch(url, folder, max_age_days=1))["chart"]["result"][0]
    if not r.get("timestamp"):
        raise Missing(ticker)
    idx = pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert(
        r["meta"]["exchangeTimezoneName"]).tz_localize(None).normalize()
    q = r["indicators"]["quote"][0]
    df = pd.DataFrame(dict(adj=r["indicators"]["adjclose"][0]["adjclose"], close=q["close"],
                           volume=q["volume"]), index=idx, dtype=float)
    splits = pd.Series({pd.to_datetime(s["date"], unit="s").normalize():
                        s["numerator"] / s["denominator"]
                        for s in ((r.get("events") or {}).get("splits") or {}).values()}, dtype=float)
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
    member, now = membership(fetch(WIKI, folder), index)
    active = member.loc["2010-06-01":].any()
    names = [t for t in member.columns[active] if t not in SKIP]
    cik = {v["ticker"]: v["cik_str"] for v in json.loads(
        fetch("https://www.sec.gov/files/company_tickers.json", folder)).values()}
    cik.update(zip(now.ticker, now.CIK))

    def one(t):
        try:
            px, splits = prices(t, folder)
        except (Missing, KeyError, TypeError, IndexError):
            return t, "fiyat yok", None, None
        if t not in cik:
            return t, "SEC kaydi yok", None, None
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
    member = member.reindex(columns=price.columns)
    everyone = active.index[active]
    full, _ = membership(fetch(WIKI, folder), index)
    covered = member.loc["2012":].sum(axis=1) / full.loc["2012":, everyone].sum(axis=1)
    notes = [f"Endeks uyelerinin verisi bulunanlari: 2012'de %{covered.iloc[0] * 100:.0f}, "
             f"bugun %{covered.iloc[-1] * 100:.0f}. Eksikler cogunlukla satilan veya batan sirketler."]
    notes += [f"{why}: {len(ts)} hisse" for why, ts in missing.items()]
    return Data(price, pd.DataFrame(mcap), pd.DataFrame(turnover), pd.concat(reps),
                dict(zip(now.ticker, now["GICS Sector"])), spy.adj, member, notes)
