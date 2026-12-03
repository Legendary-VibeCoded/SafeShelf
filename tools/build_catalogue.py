#!/usr/bin/env python3
"""Build Safe Shelf's product catalogue from the Open Beauty Facts / Open Food Facts dumps.

Keeps every cosmetic product, and food sold in the Netherlands (or tagged as sold at Kruidvat,
Holland & Barrett or Etos) plus food from Belgium, Germany, Italy and Spain that has an ingredient
list. Each product needs a name, a brand and a photo or ingredient list. Writes:

  <out>/brands.json          {"updated": "...", "count": N, "brands": [[name, slug, count, types], ...]}
  <out>/b/<slug>.json        {"brand": name, "products": [[code, name, type, qty, img, ingredients, tags, date], ...]}
  <out>/n/<abc>.json         {"p": [[brand index in brands.json, code, name, type, flags], ...]}
                             product-name search index: one file per first three letters of each word in a
                             product name, so the app can search every product without loading every brand.
                             flags: 1 = has ingredients, 2 = has photo.
  <out>/i/<abc>.json         {"i": [[ingredient name, number of products], ...]}
                             every ingredient name found on at least MIN_ING_PRODUCTS labels, keyed the same way,
                             so the app can suggest any ingredient that really occurs on products.

type: s = skin & body, h = hair, f = food & drink.
tags use the same compact codes as the app: A:<allergen>, T:<trace>, L:<label>, X:<analysis>.

Usage: build_catalogue.py dumpfile.jsonl.gz:b [dumpfile.jsonl.gz:f ...] outdir
       build_catalogue.py --index-only outdir   (only rebuild the name and ingredient indexes)
       (b = beauty dump, f = food dump)
"""
import collections, datetime, gzip, json, os, re, shutil, sys, unicodedata

STORE_KEYS = (b"kruidvat", b"holland-and-barrett", b"holland-barrett", b"etos")
# cosmetics: every country (she orders from Italy, Spain, Germany, and Korean brands sell through them)
# food: the Netherlands, plus nearby countries she buys from, but only products with an ingredient list
FOOD_EXTRA = ("en:belgium", "en:germany", "en:italy", "en:spain")
FOOD_EXTRA_KEYS = tuple(c.encode() for c in FOOD_EXTRA)
STORE_TAGS = ("kruidvat", "holland-and-barrett", "holland-barrett", "etos")
MAX_PER_BRAND = 4000
WORD = re.compile(r"[a-z][a-z0-9]{2,}")
STOP = {"and", "the", "with", "for", "van", "met", "voor", "een", "des", "aux", "les", "une", "avec", "pour", "und", "mit", "der", "die", "das", "von"}
MIN_ING_PRODUCTS = 2  # names seen on one label only are mostly importer lines, addresses and typos
# same as COSMETIC_RE / FOOD_GUARD in the app: products in the food dump whose name is obviously a cosmetic
COSMETIC = re.compile(r"(^|[^a-z])(spf ?\d|spf|bb[ -]?cream|cc[ -]?cream|dagcreme|nachtcreme|handcreme|oogcreme|gezichtscreme|bodycreme|voetcreme|body ?lotion|body ?milk|bodymelk|body ?butter|lotion|serum|foundation|concealer|mascara|eyeliner|oogschaduw|eyeshadow|lipstick|lippenstift|lipgloss|lip ?balm|lippenbalsem|nagellak|nail polish|deodorant|deo|anti-?transpirant|douchegel|shower ?gel|doucheschuim|badschuim|bath foam|shampoo|shampoing|droogshampoo|conditioner|cremespoeling|haarmasker|hair ?mask|haarlak|hairspray|haargel|zonnebrand|sunscreen|sun ?cream|after ?sun|zonnemelk|micellair|micellar|make-?up|reinigingsmelk|gezichtsreiniger|cleanser|toner|tandpasta|toothpaste|mondwater|mouthwash|scheerschuim|scheergel|shaving|aftershave|eau de toilette|eau de parfum|huidskleur|huidverzorging|skin ?care|moisturi[sz]er|anti-?rimpel|anti-?aging|handzeep|zeep|soap|gezichtsmasker|face ?mask|sheet ?mask|billendoekjes|luiercreme|zinkzalf|vaseline)([^a-z]|$)")
FOOD_GUARD = re.compile(r"(creme fraiche|slagroom|kookroom|roomijs|saus|soep|chocolade|koek|taart|brood|yoghurt|kaas|thee|koffie|drink|sap|snoep|spread)")
INDEX_VERSION = 4  # bump when index format or cleaning changes: the workflow rebuilds indexes when the marker file is missing
ING_JUNK = re.compile(r"(\bs\.\s?a\b|\bs\.\s?r\.\s?l\b|\bltd\b|\bgmbh\b|\bllc\b|\bb\.\s?v\b|\bco\.|\bruc\b|\blegajo\b|\belaborado\b|\bimportad|\bfabricado|\bdistribu|\bmade in\b|\bmanufactur|\bpara\s|\bespana\b|\bargentina\b|\bperu\b|\bcolombia\b|\blote\b|\bbatch\b|\bavenue\b|\bstreet\b|\bcalle\b|\ufffd|may contain|kan sporen|bevat|contains|ingredi|inci|www\.|http|\d{4,}|:)")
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
ANALYSIS = {"en:vegan": "vegan", "en:non-vegan": "non-vegan", "en:maybe-vegan": "maybe-vegan", "en:vegetarian": "vegetarian",
            "en:non-vegetarian": "non-vegetarian", "en:maybe-vegetarian": "maybe-vegetarian",
            "en:palm-oil": "palm", "en:palm-oil-free": "palm-free"}


def norm(s):
    s = unicodedata.normalize("NFKD", str(s).lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def spell(w):
    """Same British/American spelling rules as spell() in the app, so index keys match the app's search."""
    w = w.replace("sulph", "sulf").replace("aluminium", "aluminum").replace("colour", "color").replace("flavour", "flavor").replace("fibre", "fiber")
    w = re.sub(r"^glycerine$", "glycerin", w)
    w = re.sub(r"(oxid|stabil|caramel|neutral|homogen|pasteur|emulsif|ioni)is(e|ed|er|ation)$", r"\1iz\2", w)
    w = re.sub(r"(hydro|ana)lys(ed|ate)$", r"\1lyz\2", w)
    return re.sub(r"^caesium", "cesium", w.replace("oestr", "estr"))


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


LANGS = ("nl", "en", "fr", "de")


def _pick_lang(d):
    """d maps language -> value; prefer Dutch, then English, French, German, then anything."""
    for lang in LANGS:
        if d.get(lang):
            return lang, d[lang]
    for lang, v in d.items():
        if v:
            return lang, v
    return None, None


def image(p, code, base):
    """Best front photo URL. Handles every shape the OFF/OBF dumps have used:
    ready-made URL fields, selected_images, the classic images{"front_nl": {...}, "1": {...}} map and the
    newer images{"selected": {"front": {"nl": {...}}}, "uploaded": {"1": {...}}} layout.
    Falls back to the first uploaded photo (usually the front) when no front is selected."""
    for k in ("image_front_small_url", "image_small_url", "image_front_url", "image_url"):
        v = p.get(k)
        if isinstance(v, str) and v.startswith("https://"):
            return v
    for size in ("small", "display", "thumb"):
        d = ((p.get("selected_images") or {}).get("front") or {}).get(size) or {}
        if isinstance(d, dict):
            _, v = _pick_lang({k: v for k, v in d.items() if isinstance(v, str) and v.startswith("https://")})
            if v:
                return v
    imgs = p.get("images") or {}
    if not isinstance(imgs, dict):
        return ""
    path = f"{base}/images/products/{folder(code)}"
    # newer layout
    sel = ((imgs.get("selected") or {}).get("front")) if isinstance(imgs.get("selected"), dict) else None
    if isinstance(sel, dict):
        lang, im = _pick_lang({k: v for k, v in sel.items() if isinstance(v, dict) and v.get("rev")})
        if im:
            return f"{path}/front_{lang}.{im['rev']}.200.jpg"
    # classic layout: front_nl, front_en, ... in any language
    fronts = {k[6:]: v for k, v in imgs.items() if k.startswith("front_") and isinstance(v, dict) and v.get("rev")}
    lang, im = _pick_lang(fronts)
    if im:
        return f"{path}/front_{lang}.{im['rev']}.200.jpg"
    # nothing selected: the first uploaded photo
    up = imgs.get("uploaded") if isinstance(imgs.get("uploaded"), dict) else imgs
    ids = sorted(int(k) for k in up if str(k).isdigit())
    if ids:
        return f"{path}/{ids[0]}.400.jpg"
    return ""


def first(*vals):
    for v in vals:
        if isinstance(v, str) and v.strip():
            return v.strip()
    return ""


def split_ingredients(text):
    """Split a label into ingredient names the way the app does: top-level commas and semicolons,
    but not commas between digits (2,4-dihydroxy, 1,2-hexanediol); bracket contents count as names too."""
    text = re.sub(r"[\u2022\u00b7|\n\[\]]", ",", str(text or ""))
    parts, depth, cur = [], 0, ""
    for i, ch in enumerate(text):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        if ch in ",;" and depth == 0 and not (ch == "," and text[i - 1:i].isdigit() and text[i + 1:i + 2].isdigit()):
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    parts.append(cur)
    out = []
    for p in parts:
        if re.search(r"[\w-]\([^)]*\)[\w-]", p):  # chemical name: brackets are part of the name
            out.append(p)
            continue
        out.append(re.sub(r"\([^)]*\)?", " ", p))
        for inner in re.findall(r"\(([^)]*)\)?", p):
            out.extend(re.split(r"(?<!\d),|,(?!\d)", inner))
    return out


def clean_ingredient(name):
    n = norm(name)
    n = re.sub(r"\d+([.,]\d+)?\s*%", " ", n)
    n = re.sub(r"[*\u2020\u00b0_]+", " ", n)
    if n.count("(") != n.count(")"):  # unbalanced brackets from messy labels
        n = re.sub(r"\([^)]*$", " ", n).replace(")", " ").replace("(", " ")
    n = re.sub(r"\s+", " ", n).strip(" .:-,/")
    if not (3 <= len(n) <= 60) or len(re.findall(r"[a-z]", n)) < 3 or ING_JUNK.search(n):
        return ""
    return n


def write_ingredient_index(out, kept):
    """Ingredient names found on at least MIN_ING_PRODUCTS products, keyed by each word's first three letters."""
    counts = collections.Counter()
    for items in kept.values():
        for r in items:
            if r[5]:
                counts.update({n for n in (clean_ingredient(x) for x in split_ingredients(r[5])) if n})
    shards = collections.defaultdict(list)
    for name, c in counts.items():
        if c < MIN_ING_PRODUCTS:
            continue
        for k in {spell(w)[:3] for w in WORD.findall(name) if w not in STOP}:
            shards[k].append([name, c])
    if os.path.isdir(os.path.join(out, "i")):
        shutil.rmtree(os.path.join(out, "i"))
    os.makedirs(os.path.join(out, "i"), exist_ok=True)
    for k, entries in shards.items():
        entries.sort(key=lambda e: -e[1])
        with open(os.path.join(out, "i", k + ".json"), "w", encoding="utf-8") as fh:
            json.dump({"i": entries}, fh, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(out, f"index-v{INDEX_VERSION}.txt"), "w") as fh:
        fh.write(datetime.date.today().isoformat())
    print(f"Ingredient index: {sum(1 for c in counts.values() if c >= MIN_ING_PRODUCTS):,} names in {len(shards):,} files", flush=True)


def write_name_index(out, index, kept):
    """Product-name search index: one file per first three letters of each word in a product name."""
    shards = collections.defaultdict(list)
    for i, (_, s, _, _) in enumerate(index):
        for r in kept.get(s, []):
            tags = set(r[6] or [])
            vegan = ("L:vegan" in tags or "X:vegan" in tags) and ("X:non-vegan" not in tags or "L:vegan" in tags)
            entry = [i, r[0], r[1], r[2], (1 if r[5] else 0) | (2 if r[4] else 0) | (4 if vegan else 0)]
            for k in {spell(w)[:3] for w in WORD.findall(norm(r[1])) if w not in STOP}:
                shards[k].append(entry)
    if os.path.isdir(os.path.join(out, "n")):
        shutil.rmtree(os.path.join(out, "n"))
    os.makedirs(os.path.join(out, "n"), exist_ok=True)
    for k, entries in shards.items():
        with open(os.path.join(out, "n", k + ".json"), "w", encoding="utf-8") as fh:
            json.dump({"p": entries}, fh, ensure_ascii=False, separators=(",", ":"))
    print(f"Name index: {len(shards):,} files, {sum(len(v) for v in shards.values()):,} entries", flush=True)


def index_only(out):
    """Rebuild only the name index from an existing catalogue (brands.json + b/*.json)."""
    with open(os.path.join(out, "brands.json"), encoding="utf-8") as fh:
        index = json.load(fh)["brands"]
    kept = {}
    for _, s, _, _ in index:
        try:
            with open(os.path.join(out, "b", s + ".json"), encoding="utf-8") as fh:
                kept[s] = json.load(fh)["products"]
        except (OSError, ValueError, KeyError):
            pass
    write_name_index(out, index, kept)
    write_ingredient_index(out, kept)
    return 0


def main(argv):
    if len(argv) == 3 and argv[1] == "--index-only":
        return index_only(argv[2])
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
                if kind == "f" and b"en:netherlands" not in line and not any(k in line for k in STORE_KEYS) \
                        and not (any(k in line for k in FOOD_EXTRA_KEYS) and b'"ingredients_text' in line):
                    continue
                try:
                    p = json.loads(line)
                except ValueError:
                    continue
                countries = p.get("countries_tags") or []
                stores = " ".join(p.get("stores_tags") or []) + " " + str(p.get("stores") or "").lower()
                dutch = "en:netherlands" in countries or any(s in stores for s in STORE_TAGS)
                extra = kind == "f" and not dutch and any(c in countries for c in FOOD_EXTRA)
                if kind == "f" and not dutch and not extra:
                    continue
                code = str(p.get("code") or p.get("_id") or "").strip()
                name = first(p.get("product_name_nl"), p.get("product_name"), p.get("product_name_en"))
                brand = first(*(str(p.get("brands") or "").split(",")[:1]))
                if not code or not name or not brand:
                    stats["skip_incomplete"] += 1
                    continue
                img = image(p, code, base)
                ing = first(p.get("ingredients_text_nl"), p.get("ingredients_text"), p.get("ingredients_text_en"))[:2500]
                if ing and not re.search(r"[a-z]{4,}", norm(ing)):  # "Ty", "-", "1": not an ingredient list
                    ing = ""
                    stats["junk_ingredients"] += 1
                if not img and not ing:
                    stats["skip_empty"] += 1
                    continue
                if extra and not ing:  # foreign food without an ingredient list: no use for checking
                    stats["skip_empty"] += 1
                    continue
                stats["foreign"] += (not dutch)
                if kind == "f":
                    typ = "f"
                    nn = norm(name)
                    if COSMETIC.search(nn) and not FOOD_GUARD.search(nn):  # cosmetic filed in the food database
                        typ = "h" if HAIR.search(nn) else "s"
                        stats["moved_to_cosmetic"] += 1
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
    index, used, kept = [], {}, {}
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
        kept[s] = items
    index.sort(key=lambda r: (-r[2], norm(r[0])))
    write_name_index(out, index, kept)
    write_ingredient_index(out, kept)
    with open(os.path.join(out, "brands.json"), "w", encoding="utf-8") as fh:
        json.dump({"updated": datetime.date.today().isoformat(), "count": stats["kept"], "brands": index}, fh,
                  ensure_ascii=False, separators=(",", ":"))
    print(f"Done: {stats['kept']:,} products ({stats['with_image']:,} with photo, {stats['with_ingredients']:,} with ingredients, {stats['foreign']:,} not tagged as sold in NL) "
          f"in {len(index):,} brands ({stats['merged']:,} duplicates merged, {stats['junk_ingredients']:,} broken ingredient lists dropped, {stats['moved_to_cosmetic']:,} cosmetics moved out of food). Skipped {stats['skip_incomplete']:,} incomplete, {stats['skip_empty']:,} without photo or ingredients.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
