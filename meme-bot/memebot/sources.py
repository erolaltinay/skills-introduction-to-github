"""Read-only clients for the public market data APIs."""
import http.client
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
WSOL = "So11111111111111111111111111111111111111112"
NOT_MEMES = {
    USDC, WSOL,
    "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB",  # USDT
    "mSoLzYCxHdYgdzU16g5QSh3i5K3z3KZK7ytfqcJm7So",   # mSOL
    "J1toso1uCk3RLmjorhTtrVwY9HJ7X8V9yYac6Y7kGCPn",  # JitoSOL
}


class ApiError(Exception):
    """The source could not answer. Callers must treat this as 'unknown'."""


class NotFound(ApiError):
    pass


class Http:
    # Minimum seconds between requests, per host, to stay under free limits.
    GAPS = {
        "api.geckoterminal.com": 2.5,
        "api.dexscreener.com": 0.25,
        "api.rugcheck.xyz": 1.0,
        "lite-api.jup.ag": 1.1,
        "api.jup.ag": 1.1,
    }

    def __init__(self):
        self._last = {}

    def get(self, url, tries=3, headers=None):
        host = urllib.parse.urlsplit(url).netloc
        error = None
        for attempt in range(tries):
            wait = self._last.get(host, 0) + self.GAPS.get(host, 1) - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            self._last[host] = time.monotonic()
            req = urllib.request.Request(
                url, headers={"Accept": "application/json", "User-Agent": "paper-bot/1.0",
                              **(headers or {})})
            try:
                with urllib.request.urlopen(req, timeout=15) as r:
                    return json.load(r)
            except urllib.error.HTTPError as e:
                if e.code in (400, 404):
                    raise NotFound(f"{host}: HTTP {e.code}") from e
                error = f"HTTP {e.code}"
                if e.code != 429 and e.code < 500:
                    break
            except (OSError, ValueError, http.client.HTTPException) as e:
                error = str(e)
            if attempt < tries - 1:
                time.sleep(2 * (attempt + 1))
        raise ApiError(f"{host}: {error}")


def num(value):
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


@dataclass
class Coin:
    address: str
    symbol: str
    pair: str
    price: float
    liquidity: float
    fdv: float
    volume_m5: float
    volume_h1: float
    volume_h24: float
    change_m5: float
    change_h1: float
    buys_m5: int
    sells_m5: int
    sells_h1: int
    created_at: float  # unix seconds, 0 = unknown


def parse_pair(p):
    def group(name, window):
        return (p.get(name) or {}).get(window)

    def txns(window, side):
        return int(num((group("txns", window) or {}).get(side)))

    return Coin(
        address=p["baseToken"]["address"],
        symbol=p["baseToken"].get("symbol") or "?",
        pair=p["pairAddress"],
        price=num(p.get("priceUsd")),
        liquidity=num((p.get("liquidity") or {}).get("usd")),
        fdv=num(p.get("fdv") or p.get("marketCap")),
        volume_m5=num(group("volume", "m5")),
        volume_h1=num(group("volume", "h1")),
        volume_h24=num(group("volume", "h24")),
        change_m5=num(group("priceChange", "m5")),
        change_h1=num(group("priceChange", "h1")),
        buys_m5=txns("m5", "buys"),
        sells_m5=txns("m5", "sells"),
        sells_h1=txns("h1", "sells"),
        created_at=num(p.get("pairCreatedAt")) / 1000,
    )


class Market:
    def __init__(self, http=None):
        self.http = http or Http()
        # The keyless host is being phased out; a free key moves us to the main one.
        key = os.environ.get("JUPITER_API_KEY")
        self.jup_host = "api.jup.ag" if key else "lite-api.jup.ag"
        self.jup_headers = {"x-api-key": key} if key else None

    def discover(self, pages):
        """Solana token addresses that are new, trending or heavily traded.

        Returns (addresses, errors); one failing list does not hide the others.
        """
        found, errors = set(), []
        for kind in ("trending_pools", "new_pools", "pools"):
            for page in range(1, pages + 1):
                try:
                    data = self.http.get(
                        "https://api.geckoterminal.com/api/v2/networks/solana/"
                        f"{kind}?page={page}")
                    for pool in data.get("data") or []:
                        token = pool["relationships"]["base_token"]["data"]["id"]
                        found.add(token.removeprefix("solana_"))
                except (ApiError, KeyError, TypeError) as e:
                    errors.append(f"{kind}: {e!r}")
                    break
        for path in ("token-profiles/latest/v1", "token-boosts/latest/v1", "token-boosts/top/v1"):
            try:
                for t in self.http.get(f"https://api.dexscreener.com/{path}"):
                    if t["chainId"] == "solana":
                        found.add(t["tokenAddress"])
            except (ApiError, KeyError, TypeError) as e:
                errors.append(f"{path}: {e!r}")
        return found - NOT_MEMES, errors

    def coins(self, addresses):
        """Current data for each token, from its most liquid pool."""
        best, errors = {}, []
        addresses = sorted(addresses)
        for i in range(0, len(addresses), 30):
            batch = addresses[i:i + 30]
            try:
                pairs = self.http.get(
                    "https://api.dexscreener.com/tokens/v1/solana/" + ",".join(batch))
            except ApiError as e:
                errors.append(str(e))
                continue
            for p in pairs or []:
                try:
                    c = parse_pair(p)
                except (KeyError, TypeError):
                    continue
                if c.address in batch and (
                        c.address not in best or c.liquidity > best[c.address].liquidity):
                    best[c.address] = c
        return best, errors

    def safety_report(self, address):
        return self.http.get(f"https://api.rugcheck.xyz/v1/tokens/{address}/report")

    def quote(self, src, dst, raw_amount):
        """Units of dst received for raw_amount units of src, pool fees included."""
        q = urllib.parse.urlencode({
            "inputMint": src, "outputMint": dst, "amount": int(raw_amount), "slippageBps": 100})
        data = self.http.get(
            f"https://{self.jup_host}/swap/v1/quote?{q}", headers=self.jup_headers)
        try:
            out = int(data["outAmount"])
        except (KeyError, TypeError, ValueError) as e:
            raise ApiError(f"quote: {e!r}") from e
        if out <= 0:
            raise NotFound("quote: empty route")
        return out
