import argparse
import os
import pickle
import time

import pandas as pd

from . import adaylar, bist, sanal, us
from .config import HOLDOUT, MARKETS, START, Rules
from .engine import backtest, choose, equal_weight, scores, stats

LOADERS = {"us": us.load, "bist": bist.load}
OFFSETS = ((2, 5, 8, 11), (1, 4, 7, 10), (3, 6, 9, 12))


def data(name, folder):
    """Loaded market data, kept for a day."""
    path = os.path.join(folder, f"{name}.pkl")
    if not os.path.exists(path) or time.time() - os.path.getmtime(path) > 86400:
        d = LOADERS[name](os.path.join(folder, name))
        with open(path, "wb") as f:
            pickle.dump(d, f)
    with open(path, "rb") as f:    # our own file, written above
        return pickle.load(f)


def table(series, periods):
    rows = []
    for label, a, b in periods:
        for name, s in series.items():
            part = s.loc[a:b].dropna()
            if len(part) > 60:
                x = stats(part)
                rows.append([label, name, f"%{x['yillik']:.1f}", f"%{x['oynaklik']:.0f}",
                             f"%{x['en_buyuk_dusus']:.0f}"])
    return pd.DataFrame(rows, columns=["donem", "portfoy", "yillik getiri", "oynaklik",
                                       "en buyuk dusus"]).to_string(index=False)


def run_backtest(name, d):
    m, rules = MARKETS[name], Rules()
    print(f"\n=== {m.name} GECMIS TESTI (gercek para yok) ===")
    print("\n".join("- " + n for n in d.notes))
    main = backtest(d, rules, m, START)
    nav = main["nav"]
    first = nav.index[0]
    series = {"bot": nav, "endeks": d.benchmark.loc[first:],
              "esit agirlik": equal_weight(d, rules, m, main["picks"])}
    periods = [("once", first, pd.Timestamp(HOLDOUT) - pd.Timedelta(days=1)),
               ("sonra", HOLDOUT, None), ("tumu", first, None)]
    print(f"\n{first:%Y-%m-%d} - {nav.index[-1]:%Y-%m-%d}, {m.currency}, masraf dusulmus")
    print(table(series, periods))
    years = (nav.index[-1] - first).days / 365.25
    print(f"\nIslem: {main['trades']} (yilda {main['trades'] / years:.0f}), "
          f"toplam masraf {main['costs']:,.0f} {m.currency}")
    yearly = pd.DataFrame({k: s.groupby(s.index.year).last().pct_change() * 100
                           for k, s in series.items()}).dropna()
    beat = (yearly.bot > yearly.endeks).sum(), (yearly.bot > yearly["esit agirlik"]).sum()
    print(f"Tam yillarda endeksi gecme: {beat[0]}/{len(yearly)}, "
          f"esit agirligi gecme: {beat[1]}/{len(yearly)}")
    print(yearly.round(0).astype(int).to_string())
    print("\nSans kontrolu: ayni kurallar, farkli alim aylari")
    for months in OFFSETS:
        r = backtest(d, rules, m, START, months)["nav"]
        print(f"  aylar {months}: yillik %{stats(r)['yillik']:.1f}, "
              f"{HOLDOUT[:4]} sonrasi %{stats(r.loc[HOLDOUT:])['yillik']:.1f}")
    if d.usdtry is not None:
        fx = d.usdtry
        print("\nDolar karsiligi")
        print(table({k: s / fx.reindex(s.index).ffill() for k, s in series.items()}, periods))


def run_picks(name, d):
    m, rules = MARKETS[name], Rules()
    day = d.price.index[-1]
    if d.price.loc[day].notna().mean() < 0.5:      # today's session may still be incomplete
        day = d.price.index[-2]
    ranked = scores(d, day, rules, m)
    chosen = ranked.loc[choose(ranked, set(), rules)]
    print(f"\n=== {m.name}: {day:%Y-%m-%d} itibariyla kurallarin sectigi hisseler ===")
    print("Yatirim tavsiyesi degildir; sanal takip icindir.")
    print(chosen.round(2).to_string())


def main():
    ap = argparse.ArgumentParser(prog="hissebot")
    ap.add_argument("command", choices=["backtest", "picks", "adaylar", "sanal"],
                    help="backtest: gecmis testi, picks: bugunku secim, "
                         "adaylar: yeni stratejilerin testi, sanal: sanal portfoy")
    ap.add_argument("step", nargs="*", help="sanal icin: kontrol | karar ID sat|tut NEDEN | bitir | durum")
    ap.add_argument("--market", choices=[*MARKETS, "all"], default="all")
    ap.add_argument("--data", default="data")
    a = ap.parse_args()
    if a.command == "sanal":
        return sanal.run(a.step[0] if a.step else "", a.step[1:], a.data)
    for name in MARKETS if a.market == "all" else [a.market]:
        d = data(name, a.data)
        if a.command == "adaylar":
            adaylar.run(name, d, Rules(), os.path.join(a.data, "fon"))
        else:
            {"backtest": run_backtest, "picks": run_picks}[a.command](name, d)


if __name__ == "__main__":
    main()
