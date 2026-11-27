#!/usr/bin/env python3
"""Build Safe Shelf's product catalogue from the Open Beauty Facts / Open Food Facts dumps.

Keeps products sold in the Netherlands (or tagged as sold at Kruidvat, Holland & Barrett
or Etos) that have a name, a brand and a photo or ingredient list, and writes:

  <out>/brands.json          {"updated": "...", "count": N, "brands": [[name, slug, count, types], ...]}
  <out>/b/<slug>.json        {"brand": name, "products": [[code, name, type, qty, img, ingredients, tags, date], ...]}

type: s = skin & body, h = hair, f = food & drink.
tags use the same compact codes as the app: A:<allergen>, T:<trace>, L:<label>, X:<analysis>.

Usage: build_catalogue.py dumpfile.jsonl.gz:b [dumpfile.jsonl.gz:f ...] outdir
       (b = beauty dump, f = food dump)
"""
import collections, datetime, gzip, json, os, re, shutil, sys, unicodedata

STORE_KEYS = (b"kruidvat", b"holland-and-barrett", b"holland-barrett", b"etos")
STORE_TAGS = ("kruidvat", "holland-and-barrett", "holland-barrett", "etos")
MAX_PER_BRAND = 4000
QTY = re.compile(r"\b\d+([.,]\d+)?\s*(ml|l|g|kg|cl|st|stuks|x)\b")

HAIR = re.compile(r"(^|[^a-z])(haar|hair|shampo|shampoing|conditioner|cremespoeling|spoeling|droogshampoo|anti-roos|antiroos|dandruff|krul|curl|keratin|coloration|haarverf|dercos|elvive|fructis|taft|got2b|hair-care|shampoos|conditioners)")

ALLERGENS = {"gluten", "milk", "eggs", "nuts", "peanuts", "soybeans", "sesame-seeds", "fish", "crustaceans",
             "molluscs", "celery", "mustard", "lupin", "sulphur-dioxide-and-sulphites"}
LABELS = {"en:vegan": "vegan", "en:vegetarian": "vegetarian", "en:gluten-free": "gluten-free", "en:no-gluten": "gluten-free",
          "en:no-lactose": "lactose-free", "en:lactose-free": "lactose-free", "en:organic": "organic", "en:eu-organic": "organic",
          "en:not-tested-on-animals": "cruelty-free", "en:cruelty-free": "cruelty-free", "en:leaping-bunny": "cruelty-free",
          "en:fair-trade": "fairtrade", "en:fairtrade-international": "fairtrade", "en:halal": "halal", "en:kosher": "kosher",
          "en:palm-oil-free": "palm-free", "en:no-palm-oil": "palm-free", "en:no-added-sugar": "no-sugar", "en:sugar-free": "no-sugar",
          "en:fragrance-free": "fragrance-free", "en:without-perfume": "fragrance-free", "en:hypoallergenic": "hypoallergenic"}
ANALYSIS = {"en:vegan": "vegan", "en:non-vegan": "non-vegan", "en:vegetarian": "vegetarian", "en:non-vegetarian": "non-vegetarian",
            "en:palm-oil": "palm", "en:palm-oil-free": "palm-free"}


def norm(s):
    s = unicodedata.normalize("NFKD", str(s).lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", norm(s)).strip("-")[:60] or "brand"


def compact_tags(p):
    out = set()
    for t in p.get("allergens_tags") or []:
        k = str(t).split(":", 1)[-1]
        if k in ALLERGENS:
            out.add("A:" + k)
    for t in p.get("traces_tags") or []:
        k = str(t).split(":", 1)[-1]
        if k in ALLERGENS:
            out.add("T:" + k)
    for t in p.get("labels_tags") or []:
        if t in LABELS:
            out.add("L:" + LABELS[t])
    for t in p.get("ingredients_analysis_tags") or []:
        if t in ANALYSIS:
            out.add("X:" + ANALYSIS[t])
    return sorted(out)


def folder(code):
    c = code
    if c.isdigit() and len(c) < 13:
        c = c.zfill(13)
    if c.isdigit() and len(c) >= 9:
        return f"{c[0:3]}/{c[3:6]}/{c[6:9]}/{c[9:]}"
    return code


def image(p, code, base):
    small = ((p.get("selected_images") or {}).get("front") or {}).get("small") or {}
    for lang in ("nl", "en", "fr", "de"):
        if isinstance(small.get(lang), str) and small[lang].startswith("https://"):
            return small[lang]
    for v in small.values():
        if isinstance(v, str) and v.startswith("https://"):
            return v
    imgs = p.get("images") or {}
    for lang in ("nl", "en", "fr", "de"):
        im = imgs.get("front_" + lang)
        if isinstance(im, dict) and im.get("rev"):
            return f"{base}/images/products/{folder(code)}/front_{lang}.{im['rev']}.200.jpg"
    return ""


def first(*vals):
    for v in vals:
        if isinstance(v, str) and v.strip():
            return v.strip()
    return ""


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    *inputs, out = argv[1:]
    brands = {}
    stats = collections.Counter()
    for spec in inputs:
        path, kind = spec.rsplit(":", 1)
        base = "https://images.openfoodfacts.org" if kind == "f" else "https://images.openbeautyfacts.org"
        print(f"Reading {path} ({'food' if kind == 'f' else 'beauty'})", flush=True)
        with gzip.open(path, "rb") as fh:
            for n, line in enumerate(fh):
                if n and n % 500000 == 0:
                    print(f"  {n:,} lines, {stats['kept']:,} kept", flush=True)
                if b"en:netherlands" not in line and not any(k in line for k in STORE_KEYS):
                    continue
                try:
                    p = json.loads(line)
                except ValueError:
                    continue
                countries = p.get("countries_tags") or []
                stores = " ".join(p.get("stores_tags") or []) + " " + str(p.get("stores") or "").lower()
                if "en:netherlands" not in countries and not any(s in stores for s in STORE_TAGS):
                    continue
                code = str(p.get("code") or p.get("_id") or "").strip()
                name = first(p.get("product_name_nl"), p.get("product_name"), p.get("product_name_en"))
                brand = first(*(str(p.get("brands") or "").split(",")[:1]))
                if not code or not name or not brand:
                    stats["skip_incomplete"] += 1
                    continue
                img = image(p, code, base)
                ing = first(p.get("ingredients_text_nl"), p.get("ingredients_text"), p.get("ingredients_text_en"))[:2500]
                if not img and not ing:
                    stats["skip_empty"] += 1
                    continue
                if kind == "f":
                    typ = "f"
                else:
                    typ = "h" if HAIR.search(norm(name + " " + " ".join(p.get("categories_tags") or []))) else "s"
                lm = p.get("last_modified_t")
                date = datetime.datetime.fromtimestamp(int(lm), datetime.timezone.utc).strftime("%Y-%m-%d") if isinstance(lm, (int, float)) else ""
                key = norm(brand).strip()
                b = brands.setdefault(key, {"names": collections.Counter(), "items": {}})
                b["names"][brand] += 1
                b["items"][code] = [code, name[:160], typ, str(p.get("quantity") or "")[:40], img, ing, compact_tags(p), date]
                stats["kept"] += 1
                stats["with_image"] += bool(img)
                stats["with_ingredients"] += bool(ing)
    if os.path.isdir(os.path.join(out, "b")):
        shutil.rmtree(os.path.join(out, "b"))
    os.makedirs(os.path.join(out, "b"), exist_ok=True)
    index, used = [], {}
    for key, b in brands.items():
        display = b["names"].most_common(1)[0][0]
        s = slug(display)
        if s in used:
            s = f"{s}-{used[s]}"
        used[s] = used.get(s, 1) + 1
        merged = {}
        for r in sorted(b["items"].values(), key=lambda r: r[7], reverse=True):
            k = QTY.sub("", norm(r[1])).strip()
            k = re.sub(r"\s+", " ", k)
            cur = merged.get(k)
            if cur is None:
                merged[k] = r
                continue
            # keep the most complete entry (ingredients, then photo); borrow a photo from a duplicate
            if (bool(r[5]) * 2 + bool(r[4])) > (bool(cur[5]) * 2 + bool(cur[4])):
                r, cur = cur, r
                merged[k] = cur
            if not cur[4] and r[4]:
                cur[4] = r[4]
            stats["merged"] += 1
        items = list(merged.values())[:MAX_PER_BRAND]
        types = "".join(t for t in "shf" if any(r[2] == t for r in items))
        with open(os.path.join(out, "b", s + ".json"), "w", encoding="utf-8") as fh:
            json.dump({"brand": display, "products": items}, fh, ensure_ascii=False, separators=(",", ":"))
        index.append([display, s, len(items), types])
    index.sort(key=lambda r: (-r[2], norm(r[0])))
    with open(os.path.join(out, "brands.json"), "w", encoding="utf-8") as fh:
        json.dump({"updated": datetime.date.today().isoformat(), "count": stats["kept"], "brands": index}, fh,
                  ensure_ascii=False, separators=(",", ":"))
    print(f"Done: {stats['kept']:,} products ({stats['with_image']:,} with photo, {stats['with_ingredients']:,} with ingredients) "
          f"in {len(index):,} brands ({stats['merged']:,} duplicates merged). Skipped {stats['skip_incomplete']:,} incomplete, {stats['skip_empty']:,} without photo or ingredients.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
