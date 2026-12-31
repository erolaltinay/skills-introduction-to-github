"""Paper portfolios. Every decision is appended to sanal/defter.json; values are always
recomputed from that journal, so past results cannot change by hand. No real orders."""
import json
import os
import pickle

import pandas as pd

from . import bist, haber, us
from . import ucuz
from .adaylar import calm
from .config import MARKETS, Rules
from .engine import choose, scores
from .http import Missing, fetch

ROOT = "sanal"
INDEX = {"us": "SPY", "bist": "XU100.IS"}
FX = "TRY=X"
PLANS = {"us": ["kurallar"], "bist": ["kurallar", "sakin"]}
BAN_DAYS, LOOKBACK = 90, 90
CALM_COUNT = 20
ENOUGH_QUOTES = 0.9                    # a day with fewer prices is not used
CHEAP_LIST, CHEAP_TARGET = 30, 0.05     # ucuz3: written list of candidates, profit target


def empty_journal():
    return dict(portfoyler={f"{m}/{p}{s}": [] for m in PLANS for p in PLANS[m] for s in ("", "_haber")},
                aday={}, kararlar={}, son_kontrol={}, sec_no={})


def load_journal():
    path = os.path.join(ROOT, "defter.json")
    if not os.path.exists(path):
        return empty_journal()
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_journal(j):
    os.makedirs(ROOT, exist_ok=True)
    tmp = os.path.join(ROOT, "defter.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(j, f, ensure_ascii=False, indent=1)
    os.replace(tmp, os.path.join(ROOT, "defter.json"))


def trades_from(decision):
    """First day whose close may be used for this decision."""
    return pd.Timestamp(decision["tarih"]) + pd.Timedelta(days=0 if decision.get("ayni_gun") else 1)


def finished(index, name, now):
    """Days whose session is over (UTC): Istanbul by 16:00, New York by 22:00, currencies at 24:00."""
    hour = 16 if name.endswith(".IS") else 24 if name == FX else 22
    return index + pd.Timedelta(hours=hour) <= now


def open_days(price, index, cols):
    """Days the market was open and nearly every share has its own close; old prices do not count."""
    return price.index[price[index].notna() & (price[cols].notna().mean(axis=1) >= ENOUGH_QUOTES)]


def held(decisions):
    """Shares a portfolio is supposed to own after its decisions."""
    now = []
    for d in decisions:
        now = list(d["hedef"]) if d["tur"] == "yenile" else [t for t in now if t not in d["sat"]]
    return now


def replay(decisions, price, market, equal):
    """Daily value. A decision is carried out at the first close after its date, or at that
    day's own close when it is marked `ayni_gun` (it was written down before the close).

    `equal`: all positions return to equal weight at each renewal; otherwise only new shares are
    bought with the freed cash, as in each strategy's backtest."""
    px_all, m = price.ffill(), MARKETS[market]
    cash, units, nav, costs = m.capital, {}, {}, 0.0
    queue = sorted(decisions, key=lambda d: d["tarih"])

    def cost(v):
        return m.fee_per_trade + abs(v) * m.cost_pct / 100

    for day in px_all.index:
        px = px_all.loc[day]
        while queue and trades_from(queue[0]) <= day:
            d = queue.pop(0)
            goal = d["hedef"] if d["tur"] == "yenile" else [t for t in units if t not in d["sat"]]
            if missing := [t for t in {*goal, *units} if not px[t] > 0]:
                raise RuntimeError(f"{day:%Y-%m-%d} fiyati yok: {missing}")
            for t in [t for t in units if t not in goal]:
                v = units.pop(t) * px[t]
                cash, costs = cash + v - min(v, cost(v)), costs + min(v, cost(v))
            if d["tur"] != "yenile":
                continue
            if equal:
                total = cash + sum(u * px[t] for t, u in units.items())
                bill = sum(cost(total / len(goal) - units.get(t, 0) * px[t]) for t in goal)
                units = {t: (total - bill) / len(goal) / px[t] for t in goal}
                cash, costs = 0.0, costs + bill
            else:
                buys = [t for t in goal if t not in units]
                for n, t in enumerate(buys):
                    spend = cash / (len(buys) - n)
                    net = (spend - m.fee_per_trade) / (1 + m.cost_pct / 100)
                    if net > 0:
                        units[t], cash, costs = net / px[t], cash - spend, costs + spend - net
        nav[day] = cash + sum(u * px[t] for t, u in units.items())
    return pd.Series(nav), costs


def fill(new, known):
    """Put closes from another record into the gaps of `new`.

    `new` is adjusted for dividends and splits, so the other record is scaled at the last shared day
    before each gap."""
    out, known = new.copy(), known.dropna()
    for day in new.index[new.isna()].intersection(known.index):
        shared = new.loc[:day].dropna().index.intersection(known.index)
        if len(shared):
            out[day] = known[day] * new[shared[-1]] / known[shared[-1]]
    return out


def fill_gaps(frame, old, since, folder):
    """Yahoo can lose a finished day for a while: use our stored closes, then Is Yatirim for BIST."""
    for s in frame:
        if s in old:
            frame[s] = fill(frame[s], old[s])
    index = INDEX["bist"]
    for s in frame:
        if s.endswith(".IS") and s != index and index in frame:
            gaps = frame.index[(frame.index >= since) & frame[index].notna() & frame[s].isna()]
            if len(gaps):
                try:
                    frame[s] = fill(frame[s], bist.recent(s.removesuffix(".IS"), since, gaps[-1], folder))
                except (Missing, bist.Unreliable):
                    pass                               # the report names shares without a close
    return frame


def quotes(symbols, since, folder):
    """Finished daily closes. A share that disappears keeps its last stored prices."""
    path = os.path.join(ROOT, "fiyat.csv")
    old = pd.read_csv(path, index_col=0, parse_dates=True) if os.path.exists(path) else pd.DataFrame()
    out, gone, now = {}, [], pd.Timestamp.now(tz="UTC").tz_localize(None)
    for s in symbols:
        try:
            url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{s.replace('=', '%3D')}?period1="
                   f"{int((since - pd.Timedelta(days=12)).timestamp())}&period2=4102444800"
                   "&interval=1d&events=div%2Csplit")
            p = us.parse_prices(fetch(url, folder, cache=False))[0].adj.dropna()
            out[s] = p[finished(p.index, s, now)]
        except (Missing, KeyError, TypeError, IndexError):
            if s not in old:
                raise RuntimeError(f"{s} fiyati alinamadi") from None
            out[s] = old[s].dropna()
            gone.append(s)
    frame = fill_gaps(pd.DataFrame(out).sort_index(), old, since, folder)
    os.makedirs(ROOT, exist_ok=True)
    frame.round(6).to_csv(path)
    return frame, gone


def symbol(market, ticker):
    return ticker + ".IS" if market == "bist" else ticker


def renewal_due(decisions, today):
    """True at the start and after each February, May, August and November end."""
    done = [d["tarih"] for d in decisions if d["tur"] == "yenile"]
    if not done:
        return True
    ends = pd.date_range(end=today - pd.Timedelta(days=1), periods=13, freq="ME")
    last = max(d for d in ends if d.month in Rules().rebalance_months)
    return pd.Timestamp(max(done)) <= last


def market_data(market, folder, today):
    path = os.path.join(folder, f"{market}-{today:%Y-%m}.pkl")
    if os.path.exists(path):
        with open(path, "rb") as f:    # our own file, written below
            return pickle.load(f)
    d = {"us": us, "bist": bist}[market].load(path[:-4], light=True)
    with open(path, "wb") as f:
        pickle.dump(d, f)
    return d


def rank(j, market, d, today):
    """Store the ordered candidates; the purchase waits until their news is checked."""
    day = d.price.index[-1]
    if d.price.loc[day].notna().mean() < 0.5:
        day = d.price.index[-2]
    if (today - day).days > 10:
        raise RuntimeError(f"{market} verisi eski: {day:%Y-%m-%d}")
    ranked = scores(d, day, Rules(), MARKETS[market])
    if len(ranked) < 40:
        raise RuntimeError(f"{market}: yalnizca {len(ranked)} aday var")
    plan = {"kurallar": [[t, ranked.sector[t]] for t in ranked.index[:40]]}
    if market == "bist":
        plan["sakin"] = [[t, d.sector.get(t) or "?"]
                         for t in calm(d, day, Rules(), MARKETS[market], CALM_COUNT + 10)]
    j["aday"][market] = dict(veri=f"{day:%Y-%m-%d}", liste=plan,
                             ucuz=ucuz.cheapest(d, day, Rules(), MARKETS[market])[:CHEAP_LIST])
    if d.ids:
        j["sec_no"].update({t: list(map(int, c)) for t, c in d.ids.items()
                            if t in {x[0] for x in plan["kurallar"]}})


def target(method, order, owned, banned):
    left = [(t, s) for t, s in order if t not in banned]
    if method == "sakin":
        return [t for t, _ in left[:CALM_COUNT]]
    table = pd.DataFrame(dict(sector=[s for _, s in left]), index=[t for t, _ in left])
    return choose(table, set(owned), Rules())


def banned(j, market, today):
    return {x["hisse"] for x in j["kararlar"].values() if x["piyasa"] == market and x["karar"] == "sat"
            and (today - pd.Timestamp(x["tarih"])).days <= BAN_DAYS}


def to_check(j, market):
    names = {t for k, d in j["portfoyler"].items() if k.startswith(market + "/") for t in held(d)}
    if market in j["aday"]:
        lists = j["aday"][market]["liste"]
        names |= {t for t, _ in lists["kurallar"]} | {t for t, _ in lists.get("sakin", [])}
    return sorted(names)


def check_news(j, market, today, folder):
    """Collect new suspicious items. Clear cases are decided at once, the rest wait for review."""
    names, since = to_check(j, market), today - pd.Timedelta(days=LOOKBACK)
    found = (haber.us_news(names, j["sec_no"], since, folder) if market == "us"
             else haber.tr_news(names, since, folder, j.setdefault("kap_okunan", [])))
    for x in found:
        if x["id"] not in j["kararlar"]:
            j["kararlar"][x["id"]] = dict(
                piyasa=market, **{k: x[k] for k in ("hisse", "tarih", "baslik", "baglanti")},
                karar="sat" if x["otomatik"] else "bekliyor", neden="otomatik" if x["otomatik"] else "")
    j["son_kontrol"][market] = f"{today:%Y-%m-%d}"


def waiting(j):
    return {k: x for k, x in j["kararlar"].items() if x["karar"] == "bekliyor"}


def decide(j, key, verdict, reason):
    if key not in waiting(j):
        raise SystemExit(f"Bekleyen boyle bir haber yok: {key}")
    if verdict not in ("sat", "tut") or len(reason.strip()) < 10:
        raise SystemExit("Karar 'sat' veya 'tut' olmali ve nedeni yazilmali.")
    j["kararlar"][key].update(karar=verdict, neden=reason.strip())


def finish(j, today):
    """Turn checked news and rankings into decisions."""
    if left := waiting(j):
        raise SystemExit(f"Once {len(left)} haber icin karar verilmeli.")
    date = f"{today:%Y-%m-%d}"
    for name, decisions in j["portfoyler"].items():
        market, plan = name.split("/")
        method, brake = plan.replace("_haber", ""), plan.endswith("_haber")
        if j["son_kontrol"].get(market) != date:
            raise SystemExit(f"{market} haberleri bugun kontrol edilmedi.")
        ban = banned(j, market, today) if brake else set()
        if market in j["aday"] and renewal_due(decisions, today):
            order = j["aday"][market]["liste"][method]
            goal = target(method, order, held(decisions), ban)
            decisions.append(dict(tarih=date, tur="yenile", hedef=goal))
        elif sell := [t for t in held(decisions) if t in ban]:
            decisions.append(dict(tarih=date, tur="haber", sat=sell))
    for market, x in j["aday"].items():
        if "ucuz" in x:
            j.setdefault("ucuz3", {}).setdefault(market, []).append(dict(tarih=date, liste=x["ucuz"]))
    j["aday"] = {}


def cheap_three(lists, price, market):
    """Replay the ucuz3 portfolio. Only lists written before each decision are used."""
    m, first = MARKETS[market], lists[0]
    index, day = price.index, pd.Timestamp(first["tarih"])
    begin = index[index < day][-1] if first.get("ayni_gun") else day

    def pick(today):
        known = [x for x in lists if pd.Timestamp(x["tarih"]) <= today] or lists[:1]
        return [t for t in known[-1]["liste"] if price.at[today, t] > 0]

    return ucuz.rotate(price, pick, begin, CHEAP_TARGET, m.fee_per_trade, m.cost_pct, m.capital)


def gap_bot(root):
    """The Bitcoin gap bot (../fark-bot), whose pretend account is kept next to ours."""
    path = os.path.join(root, "fark", "durum.json")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        s = json.load(f)

    def count(name):
        file = os.path.join(root, "fark", name)
        return len(pd.read_csv(file)) if os.path.exists(file) else 0

    start = 1000  # baslangic_bakiye_usdt in fark-bot/ayar.json
    return ["## Bitcoin borsa farkı botu", "",
            "Sürekli çalışmaz, kısa denemelerin toplamıdır; hisse portföyleriyle süresi aynı değildir. "
            "Eldeki BTC'nin değer değişimi hesaba katılmaz.", "",
            "| Değer (USDT) | Getiri | İzlenen süre | Karşılaştırma | Fırsat | Sahte işlem |",
            "|---|---|---|---|---|---|",
            f"| {start + s['kar']:,.2f} | {pct(s['kar'] / start * 100)} | {s['saniye'] / 60:.0f} dakika "
            f"| {s['tarama']} | {count('firsatlar.csv')} | {count('islemler.csv')} |", ""]


def report(j, folder):
    started = [d[0]["tarih"] for d in j["portfoyler"].values() if d]
    if not started:
        return "Henuz karar yok."
    since = pd.Timestamp(min(started))
    symbols = {FX, *INDEX.values()}
    for k, ds in j["portfoyler"].items():
        for d in ds:
            symbols |= {symbol(k.split("/")[0], t) for t in d.get("hedef", [])}
    for market, lists in j.get("ucuz3", {}).items():
        symbols |= {symbol(market, t) for x in lists for t in x["liste"]}
    price, gone = quotes(sorted(symbols), since, folder)
    lines = ["# Sanal portföy durumu", "",
             f"Başlangıç kararı: {since:%d.%m.%Y}. Gerçek para yok, yatırım tavsiyesi değildir.", ""]
    trades, open_now = [], {f"{k}/ucuz3": v[0]["liste"][:3] for k, v in j.get("ucuz3", {}).items()}
    for market, index in INDEX.items():
        cols = [c for c in price if c != FX and c not in INDEX.values()
                and c.endswith(".IS") == (market == "bist")]
        whole = open_days(price, index, cols)
        days = whole[whole >= since]
        fx = price[FX].ffill()
        m = MARKETS[market]
        lines += [f"## {m.name}", ""]
        start = min(trades_from(ds[0]) for k, ds in j["portfoyler"].items()
                    if k.startswith(market + "/") and ds)
        if not len(days) or days[-1] < start:
            lines += ["İlk işlem henüz gerçekleşmedi: ilk kapanış bekleniyor.", ""]
            continue
        first = days[days >= start][0]
        own = price[cols].ffill().rename(columns=lambda c: c.removesuffix(".IS")).loc[days]
        lines += [f"Son fiyat: {days[-1]:%d.%m.%Y}", "",
                  f"| Portföy | Değer ({m.currency}) | Getiri | Dolar getirisi | En büyük düşüş ($) | Hisse |",
                  "|---|---|---|---|---|---|"]

        def row(label, nav, count):
            # Everyone starts at the first trading close, so all rows cover the same days.
            nav = nav.loc[first:]
            usd = nav / fx.reindex(nav.index).ffill() if market == "bist" else nav
            fall = (usd / usd.cummax() - 1).min() * 100
            base = m.capital
            start_usd = base / fx.asof(first) if market == "bist" else base
            lines.append(f"| {label} | {nav.iloc[-1]:,.0f} | {pct((nav.iloc[-1] / base - 1) * 100)} "
                         f"| {pct((usd.iloc[-1] / start_usd - 1) * 100)} | {pct(fall)} | {count} |")

        for k, ds in j["portfoyler"].items():
            if k.startswith(market + "/") and ds:
                nav, _ = replay(ds, own, market, equal="sakin" in k)
                row(k.split("/")[1], nav, len(held(ds)))
        if lists := j.get("ucuz3", {}).get(market):
            every = price[cols].ffill().rename(columns=lambda c: c.removesuffix(".IS")).loc[whole]
            nav, log = cheap_three(lists, every, market)
            row("ucuz3 (%5 hedef)", nav, int(log.acik.sum()) if len(log) else 0)
            if len(log):
                open_now[f"{market}/ucuz3"] = [f"{x.hisse} ({pct(x.getiri * 100)})"
                                               for x in log[log.acik].itertuples()]
                trades += [f"- {x.satis:%d.%m.%Y} **{x.hisse}** ({market}): {pct(x.getiri * 100)}, {x.gun} işlem günü"
                           for x in log[~log.acik].itertuples()]
        base = price.loc[days[days >= first], index]
        row("endeks (S&P 500 fonu)" if market == "us" else "endeks (BIST 100)",
            base / base.iloc[0] * m.capital, "-")
        lines.append("")
        for day in dict.fromkeys((first, days[-1])):
            if lost := [c.removesuffix(".IS") for c in cols if pd.isna(price.at[day, c])]:
                lines += [f"{day:%d.%m.%Y} kapanışı olmayan: {', '.join(lost)} (önceki fiyat kullanıldı).", ""]
    if open_now:
        lines += ["## ucuz3 satışları", ""] + (trades or ["Henüz satış yok."]) + [""]
    lines += gap_bot(ROOT)
    lines += ["## Haber freni", ""]
    sold = [x for x in j["kararlar"].values() if x["karar"] == "sat"]
    lines += [f"- {x['tarih']} **{x['hisse']}**: {x['baslik']} - {x['neden']} ([kaynak]({x['baglanti']}))"
              for x in sorted(sold, key=lambda x: x["tarih"])] or ["Fren şimdiye kadar hiç çalışmadı."]
    lines += ["", f"İncelenip tutulan haber: {sum(x['karar'] == 'tut' for x in j['kararlar'].values())}. "
              "Son kontrol: " + ", ".join(f"{k} {v}" for k, v in j["son_kontrol"].items()) + "."]
    if gone:
        lines += ["", f"Fiyatı artık alınamayan: {', '.join(gone)} (son bilinen fiyat kullanıldı)."]
    lines += ["", "## Eldeki hisseler", ""]
    lines += [f"- **{k}**: {', '.join(held(ds))}" for k, ds in j["portfoyler"].items() if ds]
    lines += [f"- **{k}**: {', '.join(v)}" for k, v in open_now.items()]
    return "\n".join(lines) + "\n"


def pct(x):
    return f"{'-' if round(x, 1) < 0 else ''}%{abs(x):.1f}".replace(".", ",")


def show_waiting(j):
    for k, x in waiting(j).items():
        print(f"\n[{k}] {x['hisse']} {x['tarih']}\n  {x['baslik']}\n  {x['baglanti']}")
    print(f"\nKarar bekleyen haber: {len(waiting(j))}")


def run(step, args, folder):
    today, j = pd.Timestamp.now(tz="Europe/Istanbul").tz_localize(None).normalize(), load_journal()
    folder = os.path.join(folder, "sanal")
    os.makedirs(folder, exist_ok=True)
    if step == "kontrol":
        for market in PLANS:
            mine = [d for k, d in j["portfoyler"].items() if k.startswith(market + "/")]
            if any(renewal_due(d, today) for d in mine):
                print(f"{market}: yenileme zamani, veri hazirlaniyor")
                rank(j, market, market_data(market, folder, today), today)
            check_news(j, market, today, folder)
            save_journal(j)
        show_waiting(j)
    elif step == "karar":
        decide(j, *args)
        save_journal(j)
        show_waiting(j)
    elif step in ("bitir", "durum"):               # durum: only new prices, no decisions
        if step == "bitir":
            finish(j, today)
        text = report(j, folder)
        save_journal(j)
        with open(os.path.join(ROOT, "DURUM.md"), "w", encoding="utf-8") as f:
            f.write(text)
        print(text)
    else:
        raise SystemExit("Adimlar: kontrol, karar <id> <sat|tut> <neden>, bitir, durum")
