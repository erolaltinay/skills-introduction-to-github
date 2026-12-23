"""Polite, cached downloads."""
import gzip
import hashlib
import http.client
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

GAPS = {"data.sec.gov": 0.15, "www.sec.gov": 0.15, "query1.finance.yahoo.com": 0.35,
        "www.isyatirim.com.tr": 0.3, "en.wikipedia.org": 10}
_last, _lock = {}, threading.Lock()


class Missing(Exception):
    """The source has no such record."""


def fetch(url, folder, max_age_days=7, tries=8, cache=True):
    path = os.path.join(folder, "http", hashlib.sha256(url.encode()).hexdigest()[:32] + ".gz")
    if cache and os.path.exists(path) and time.time() - os.path.getmtime(path) < max_age_days * 86400:
        with gzip.open(path, "rb") as f:
            return f.read()
    host = urllib.parse.urlsplit(url).netloc
    for attempt in range(tries):
        pause = min(3 * 2 ** attempt, 90)
        with _lock:
            at = max(time.monotonic(), _last.get(host, 0) + GAPS.get(host, 1))
            _last[host] = at
        time.sleep(max(0, at - time.monotonic()))
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "Mozilla/5.0 (compatible; research-backtest/1.0)",
                "Accept-Encoding": "gzip"})
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    body = gzip.decompress(body)
            break
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):
                raise Missing(url) from e
            if attempt == tries - 1 or (e.code != 429 and e.code < 500):
                raise
            asked = e.headers.get("Retry-After", "")
            pause = max(pause, min(int(asked) + 5, 300) if asked.isdigit() else 0)
        except (OSError, http.client.HTTPException):
            if attempt == tries - 1:
                raise
        time.sleep(pause)
    if not cache:
        return body
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{threading.get_ident()}.tmp"
    with gzip.open(tmp, "wb") as f:
        f.write(body)
    os.replace(tmp, path)
    return body
