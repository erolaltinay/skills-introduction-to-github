import argparse
import os
import sys

from .config import Config
from .engine import Bot, report
from .sources import Market


def main():
    ap = argparse.ArgumentParser(prog="memebot", description="Meme coin simulasyon botu")
    ap.add_argument("command", choices=["run", "scan", "report"],
                    help="run: botu calistir, scan: tek tarama, report: sonuclar")
    ap.add_argument("--hours", type=float, default=6)
    ap.add_argument("--config", help="ayar dosyasi (JSON)")
    ap.add_argument("--data", default="data", help="kayit klasoru")
    args = ap.parse_args()
    sys.stdout.reconfigure(errors="replace")  # emoji symbols on Windows consoles
    try:
        cfg = Config.load(args.config)
    except (OSError, ValueError, TypeError) as e:
        sys.exit(f"Ayar hatasi: {e}")
    if args.command == "report" and not os.path.exists(os.path.join(args.data, "state.json")):
        sys.exit("Henuz kayit yok. Once: python3 -m memebot run")

    bot = Bot(cfg, Market(), args.data)
    try:
        if args.command == "run":
            bot.run(args.hours)
        elif args.command == "scan":
            for c in bot.scan():
                print(f"  {c.symbol:12} {c.address}  5dk %{c.change_m5:+.1f}  1sa %{c.change_h1:+.1f}")
    except KeyboardInterrupt:
        print("\nDurduruldu. Ayni komutla kaldigi yerden devam eder.")
    print(report(bot.s))


if __name__ == "__main__":
    main()
