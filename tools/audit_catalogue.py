"""Print coverage numbers for the built catalogue (barcodes and ingredient names) into the build log.

Usage: python tools/audit_catalogue.py catalogue
"""
import collections, glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from build_catalogue import split_ingredients, clean_ingredient  # same splitting and cleaning as the ingredient index


def ean_ok(c):
    if not c.isdigit() or len(c) not in (8, 12, 13, 14):
        return False
    d = [int(x) for x in c.zfill(14)]
    s = sum(v * (3 if i % 2 == 0 else 1) for i, v in enumerate(d[:-1]))
    return (10 - s % 10) % 10 == d[-1]


def main(out):
    fmt = collections.Counter(); ing_n = 0; total = 0; names = collections.Counter()
    for f in glob.glob(os.path.join(out, "b", "*.json")):
        try:
            prods = json.load(open(f, encoding="utf-8")).get("products", [])
        except ValueError:
            continue
        for p in prods:
            total += 1
            code = str(p[0])
            kind = {13: "EAN-13", 8: "EAN-8", 12: "UPC-A", 14: "GTIN-14"}.get(len(code), "other length") if code.isdigit() else "not a number"
            fmt[kind + (" (valid check digit)" if ean_ok(code) else " (check digit wrong)" if code.isdigit() and len(code) in (8, 12, 13, 14) else "")] += 1
            if p[5]:
                ing_n += 1
                for n in {clean_ingredient(x) for x in split_ingredients(p[5])} - {"", None}:
                    names[n] += 1
    print(f"AUDIT products={total} with_ingredients={ing_n}")
    for k, v in fmt.most_common():
        print(f"AUDIT code {k}: {v} ({v * 100 / max(total, 1):.1f}%)")
    print(f"AUDIT distinct_ingredient_names={len(names)}")
    top = names.most_common(1500)
    covered = sum(v for _, v in top); allv = sum(names.values())
    print(f"AUDIT top1500_share_of_mentions={covered * 100 / max(allv, 1):.1f}%")
    print("AUDIT_TOP " + json.dumps(top, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "catalogue")
