#!/usr/bin/env python3
"""Weekly check of the ingredient lists found by hand.

For every product in data/ingredient-sources.json that has a stored `ingredients` list, open the page the list came
from (the source marked "list": true) and check that the same ingredients still appear there.

Writes a status file the app reads:
  {"checked": "...", "products": {"<barcode>": {"state": "same|changed|gone|unreachable|blocked",
                                                 "checked": "YYYY-MM-DD", "found": n, "total": n, "url": "..."}}}

- same:        at least 90% of the stored ingredients are on the page
- changed:     the page loads but fewer than 60% are there (the formula or the page changed)
- gone:        the page returns 404/410
- unreachable: network error or a server error (says nothing about the product; tried again next run)
- blocked:     the site's robots.txt asks automated visitors not to open this page (only checked by hand)

Results younger than MAX_AGE_DAYS are kept from the previous run, so frequent deploys don't hit the shops.
Usage: verify_sources.py data/ingredient-sources.json data/ingredient-sources-status.json [--force]
"""
import datetime, html, json, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request, urllib.robotparser

UA = "ShelfLoveSourceCheck/1.0 (+https://github.com/Legendary-VibeCoded/SafeShelf; weekly check of one page per product)"
MAX_AGE_DAYS = 6


def norm(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def items(listing):
    """Split an ingredient list into names; drop bracketed translations so 'Aqua (Water)' matches 'Aqua'."""
    out = []
    for part in re.split(r"[,;](?![^()]*\))", listing):
        short, full = norm(re.sub(r"\([^)]*\)", " ", part)), norm(part)
        if len(short) >= 3:
            out.append((short, full))  # matches with or without the bracketed part
    return out


def page_text(raw):
    raw = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", raw)
    return norm(html.unescape(re.sub(r"<[^>]+>", " ", raw)))


def allowed(url, cache={}):
    p = urllib.parse.urlsplit(url)
    root = f"{p.scheme}://{p.netloc}"
    if root not in cache:
        rp = urllib.robotparser.RobotFileParser(root + "/robots.txt")
        try:
            rp.read()
        except Exception:
            rp = None  # no readable robots.txt: allowed
        cache[root] = rp
    rp = cache[root]
    return True if rp is None else rp.can_fetch(UA, url)


def check(url, listing):
    names = items(listing)
    if not names:
        return {"state": "unreachable", "found": 0, "total": 0}
    if not allowed(url):
        return {"state": "blocked", "found": 0, "total": len(names)}
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en,nl;q=0.8,*;q=0.5"})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            body = r.read(3_000_000).decode(r.headers.get_content_charset() or "utf-8", "replace")
    except urllib.error.HTTPError as e:
        return {"state": "gone" if e.code in (404, 410) else "unreachable", "found": 0, "total": len(names), "http": e.code}
    except Exception as e:
        return {"state": "unreachable", "found": 0, "total": len(names), "error": type(e).__name__}
    text = " " + page_text(body) + " "
    found = sum(1 for a, b in names if f" {a} " in text or f" {b} " in text)
    share = found / len(names)
    return {"state": "same" if share >= 0.9 else "changed" if share < 0.6 else "partial", "found": found, "total": len(names)}


def main():
    src, out = sys.argv[1], sys.argv[2]
    force = "--force" in sys.argv
    data = json.load(open(src, encoding="utf-8"))
    try:
        prev = json.load(open(out, encoding="utf-8")).get("products", {})
    except Exception:
        prev = {}
    today = datetime.date.today()
    result = {}
    for p in data.get("products", []):
        code, listing = str(p.get("code", "")), str(p.get("ingredients") or "").strip()
        if not code or not listing:
            continue
        srcs = p.get("sources") or []
        s = next((x for x in srcs if x.get("list")), srcs[0] if srcs else None)
        if not s or not str(s.get("url", "")).startswith("https://"):
            continue
        old = prev.get(code)
        if old and not force and old.get("url") == s["url"] and old.get("state") != "unreachable":
            try:
                if (today - datetime.date.fromisoformat(old["checked"])).days < MAX_AGE_DAYS:
                    result[code] = old
                    continue
            except Exception:
                pass
        r = check(s["url"], listing)
        r.update(checked=today.isoformat(), url=s["url"])
        result[code] = r
        print(f"SOURCE {code} {r['state']} {r['found']}/{r['total']} {s['url'][:90]}", flush=True)
        time.sleep(2)  # be gentle with the shops
    json.dump({"checked": today.isoformat(), "products": result}, open(out, "w", encoding="utf-8"), indent=1)
    print(f"SOURCES checked={len(result)} " + " ".join(f"{k}={sum(1 for v in result.values() if v['state']==k)}"
          for k in ("same", "partial", "changed", "gone", "unreachable", "blocked")))


if __name__ == "__main__":
    main()
