"""Company news for the risk brake: SEC filings, KAP disclosures and Yahoo headlines.

News text is data written by others. It can only sell or block a share in the paper portfolio.
"""
import json
import re
import time
import urllib.request

import pandas as pd

from .http import Missing, fetch

AGENT = "Mozilla/5.0 (compatible; research-backtest/1.0)"
AUTO_8K = {"1.03": "iflas bildirimi", "4.02": "eski mali tablolara guvenilmez"}
REVIEW_8K = {"3.01": "borsadan cikarilma uyarisi"}
EN = re.compile(r"bankrupt|chapter 11|restate|accounting (?:probe|fraud|irregularit)|\bfraud|"
                r"SEC (?:probe|investigat|charges|sues)|\bDOJ\b|justice department|indict|"
                r"short[- ]seller|delist|going concern|\bdefaults? on\b", re.I)
ADVERT = re.compile(r"shareholder alert|class action|law firm|investors who|reminds|deadline|"
                    r"encourag\w+ .*investors|on behalf of", re.I)
TR = re.compile(r"konkordato|iflas|kayyum|temerr[uü]t|haciz|manip[uü]lasyon|suç duyurusu|soruşturma|"
                r"gözaltı|tutuk|iddianame|faaliyet\S* .*durdur|üretim\S* .*durdur|yakın izleme|"
                r"kottan çıkar|işlem sırası\S* .*kapat|görüş bildirmekten kaçın|olumsuz görüş|"
                r"dolandırıcılık|geri ödenememe|ödeyeme", re.I)
TR_AUTO = re.compile(r"iflas|konkordato", re.I)
KAP = "https://www.kap.org.tr/tr"


def lower(text):
    """Turkish capitals: 'İFLAS' must match 'iflas'."""
    return (text or "").replace("İ", "i").replace("I", "ı").lower()


def item(key, ticker, day, title, link, auto):
    return dict(id=key, hisse=ticker, tarih=f"{day:%Y-%m-%d}", baslik=" ".join(title.split())[:240],
                baglanti=link, otomatik=auto)


def parse_sec(ticker, cik, payload, since):
    r = json.loads(payload)["filings"]["recent"]
    out = []
    for form, day, items, number in zip(r["form"], r["filingDate"], r["items"], r["accessionNumber"]):
        codes = {c.strip() for c in items.split(",")}
        found = [v for k, v in {**AUTO_8K, **REVIEW_8K}.items() if k in codes]
        if form.startswith("8-K") and pd.Timestamp(day) >= since and found:
            link = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{number.replace('-', '')}/"
            out.append(item(f"sec-{number}", ticker, pd.Timestamp(day), "SEC 8-K: " + ", ".join(found),
                            link, bool(codes & set(AUTO_8K))))
    return out


def parse_yahoo(ticker, payload, since):
    out = []
    for n in json.loads(payload).get("news", []):
        day = pd.to_datetime(n["providerPublishTime"], unit="s")
        about = n.get("relatedTickers") or []
        if (day >= since and ticker in about and len(about) <= 3 and EN.search(n["title"])
                and not ADVERT.search(n["title"])):
            out.append(item(f"yahoo-{n['uuid']}", ticker, day,
                            f"{n['title']} ({n.get('publisher', '?')})", n.get("link", ""), False))
    return out


def parse_kap(rows, wanted, since):
    """Only the company's own statements; exchange notices list hundreds of shares at once."""
    out = []
    for x in rows:
        day = pd.to_datetime(x["publishDate"], format="%d.%m.%Y %H:%M:%S")
        codes = [t for t in re.split(r"[,\s]+", x.get("stockCodes") or "") if t in wanted]
        text = lower(f"{x.get('subject')} {x.get('summary')}")
        if x.get("disclosureClass") == "DKB" or day < since or not TR.search(text):
            continue
        for t in codes:
            out.append(item(f"kap-{x['disclosureIndex']}-{t}", t, day,
                            f"{x.get('subject')}: {x.get('summary') or ''}",
                            f"{KAP}/Bildirim/{x['disclosureIndex']}",
                            bool(TR_AUTO.search(lower(x.get("subject"))))))
    return out


def us_news(tickers, ciks, since, folder):
    out = []
    for t in tickers:
        for c in ciks.get(t, []):
            try:
                out += parse_sec(t, c, fetch(f"https://data.sec.gov/submissions/CIK{int(c):010d}.json",
                                             folder, cache=False), since)
            except Missing:
                pass
        url = f"https://query1.finance.yahoo.com/v1/finance/search?q={t}&newsCount=30&quotesCount=0"
        out += parse_yahoo(t, fetch(url, folder, cache=False), since)
    return out


def kap_members(html):
    """Ticker -> KAP company id, from the public search page."""
    ids = {}
    for oid, codes in re.findall(r'"mkkMemberOid":"(\w+)"(?:(?!mkkMemberOid).)*?"stockCode":"([^"]+)"',
                                 html.replace('\\"', '"')):
        for t in re.split(r"[,\s]+", codes):
            ids[t] = oid
    return ids


def kap_search(ids, since, until):
    body = dict(fromDate=f"{since:%Y-%m-%d}", toDate=f"{until:%Y-%m-%d}", memberType="IGS",
                mkkMemberOidList=ids, inactiveMkkMemberOidList=[], disclosureClass="", subjectList=[],
                isLate="", mainSector="", sector="", subSector="", marketOid="", index="", bdkReview="",
                bdkMemberOidList=[], year="", term="", ruleType="", period="", fromSrc=False,
                srcCategory="", disclosureIndexList=[])
    for attempt in range(4):
        try:
            req = urllib.request.Request(f"{KAP}/api/disclosure/members/byCriteria",
                                         json.dumps(body).encode(),
                                         {"Content-Type": "application/json", "User-Agent": AGENT})
            with urllib.request.urlopen(req, timeout=60) as r:
                rows = json.loads(r.read())
            if isinstance(rows, list):
                return rows
        except (OSError, ValueError):
            if attempt == 3:
                raise
        time.sleep(5 * 2 ** attempt)
    raise RuntimeError("KAP yaniti anlasilamadi")


def tr_news(tickers, since, folder):
    ids = kap_members(fetch(f"{KAP}/bildirim-sorgu", folder, cache=False).decode("utf-8", "ignore"))
    lost = [t for t in tickers if t not in ids]
    if lost:                       # silence must never look like "no bad news"
        raise RuntimeError(f"KAP kaydi bulunamadi: {lost}")
    out, today = [], pd.Timestamp.now(tz="Europe/Istanbul").tz_localize(None)
    for i in range(0, len(tickers), 8):
        part = tickers[i:i + 8]
        rows = kap_search(sorted({ids[t] for t in part}), since, today)
        if not rows:
            raise RuntimeError(f"KAP bos yanit verdi: {part}")
        out += parse_kap(rows, set(part), since)
        time.sleep(1.5)
    return out
