import argparse
import json

from .borsalar import Market
from .bot import Bot, report


def main():
    p = argparse.ArgumentParser(prog="farkbot", description="Borsalar arası fark botu, yalnızca sahte para")
    p.add_argument("--ayar", default="ayar.json")
    p.add_argument("--klasor", default="data")
    sub = p.add_subparsers(dest="komut", required=True)
    run = sub.add_parser("basla", help="izle ve sahte işlem yap (durdurmak için Ctrl+C)")
    run.add_argument("--dakika", type=float)
    sub.add_parser("rapor", help="şimdiye kadarki sonuç")
    args = p.parse_args()
    with open(args.ayar, encoding="utf-8") as f:
        cfg = json.load(f)
    if args.komut == "basla":
        names = [n for n, x in cfg["borsalar"].items() if x["acik"]]
        Bot(cfg, Market(names), args.klasor).run(args.dakika)
    print(report(cfg, args.klasor))


main()
