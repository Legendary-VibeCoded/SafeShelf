# ShelfLove

ShelfLove checks your favourite beauty, hair, skin and food products against your own list of ingredients to avoid. It compares every source it has for a product, so a quiet reformulation (say, coconut oil added to a shampoo you've used for years) gets caught before you buy it again.

## What it does

- **Avoid list:** search for what you react to. Groups such as Coconut, Dairy, Gluten, Tree nuts or Fragrance know the Latin, English and Dutch names (cocos nucifera, coco-glucoside, kokos, melk, wei, triticum…). Any other ingredient or E-number can be added too.
- **Watchlist:** add products by brand and name, with suggestions from a built-in list of Dutch brands and from the open product databases.
- **Sources compared:** ingredient lists from the open databases, shop pages, brand sites and your own label photos, side by side. Red means a recent source lists something you avoid, even if the others don't. Amber means the sources disagree, the information is old, or an ingredient is often coconut-derived.
- **Update checks:** products with a barcode are looked up again in [Open Beauty Facts](https://world.openbeautyfacts.org) and [Open Food Facts](https://world.openfoodfacts.org) when opened (at most weekly), or all at once with "Check all for updates". A changed ingredient list is added as a new dated source.
- **Missing products:** if a barcode isn't in the databases yet, ShelfLove links you to add it there, so it can be found and checked next time.
- **Product catalogue:** every Monday a GitHub Action downloads the full Open Beauty Facts and Open Food Facts databases and keeps every cosmetic product (any country), food sold in the Netherlands (plus products tagged as sold at Kruidvat, Holland & Barrett or Etos), and food from Belgium, Germany, Italy and Spain that has an ingredient list. Brand and product suggestions come from it, with photos, barcodes and ingredient lists.
- **Product icons:** what a product contains (gluten, dairy, nuts, fragrance…), what it may contain, and labels such as vegan, organic or not tested on animals, from the ingredient list and the databases.
- **Quick check:** paste an ingredient list in the shop to check it on the spot without saving it.

## Where your data lives

On this site everything is stored in your own browser (localStorage). Nothing is sent anywhere except the product lookups to the open databases. Use **Backup and restore** in the menu to move your data to another device or browser.

## Important

ShelfLove helps you decide what to double-check. It reads ingredient lists, but can't guarantee them: the packaging in your hand is always the final word.

## Making changes

Before changing search, the ingredient vocabulary, the avoid list or the catalogue, go through
[docs/CHECKLIST.md](docs/CHECKLIST.md) so every searchable term is also flagged on product labels.

## Hosting

The app is one self-contained `index.html`. The workflow in `.github/workflows/pages.yml` deploys it to GitHub Pages together with the product catalogue:

- on every push to `main` (reusing the last catalogue),
- every Monday (rebuilding the catalogue from the latest database downloads),
- or by hand: Actions → "Build catalogue and deploy" → Run workflow (tick "Rebuild" for a fresh catalogue).

GitHub Pages must be set to **Settings → Pages → Source: GitHub Actions**.

`tools/build_catalogue.py` builds the catalogue (`catalogue/brands.json` plus one file per brand). The first build takes a while, because the Open Food Facts download is several gigabytes.

Product data and photos: © Open Beauty Facts / Open Food Facts contributors, under the [Open Database License](https://opendatacommons.org/licenses/odbl/1-0/).

## Where ingredient lists come from

1. **Open Food Facts / Open Beauty Facts**: the weekly catalogue and live barcode lookups. The only open source with
   European (including UK and Dutch) barcodes.
2. **USDA FoodData Central** (US government, public domain): used when Open Food Facts has no list for a food barcode,
   and by name to find the same product sold in the US. Needs a free key from fdc.nal.usda.gov/api-key-signup, entered
   in Settings → Barcode scan or with a setup link (`…/#fdckey=KEY`). Never put the key in this repo.
3. **The same product in another size or country**: when a barcode has no list, the app shows the closest match by
   brand and name ("Probably the same product") with its list, labelled with where it came from.
4. **Ingredient lists found by hand** (`data/ingredient-sources.json`, below).

Checked and not usable (Nov 2026): Tesco's public API (retired), Oxford's foodDB (research only), UK CoFID (generic
foods, no barcodes), the NHS Food Scanner data (paid licence), FatSecret (no ingredient lists), EWG Skin Deep, SkinSAFE,
INCI Beauty, INCIDecoder, SkinSort (no open data; the app links to their search pages instead), MyFoodData (built on
USDA and Open Food Facts). Open Food Repo (Switzerland) is open but food-only and not added yet.

## Ingredient lists found by hand

`data/ingredient-sources.json` lists products the open databases don't have yet, with links to pages that publish their full ingredient (INCI) list. The app shows those links on the product page, after a scan, and when a barcode isn't found. To add one:

1. Find a page with the full list (shop, brand site, ingredient site).
2. Check it's the same product: the barcode, or the exact name and size.
3. Add an entry with the barcode, brand, name, `cat` (skin, hair or food) and the source links (`name`, `url`, `what`,
   `checked` date; mark the page the list came from with `"list": true`).
4. Optionally add `ingredients`: the list copied word for word from that page, in label order, plus a top-level
   `checked` date. With it, the app uses the list for the verdict (labelled "found by hand") when the databases have
   none. Leave it empty rather than retyping or guessing a list.

Only the ingredient list itself and links are stored, never copies of the pages.

**Weekly check.** `tools/verify_sources.py` runs with every catalogue build (forced on the Monday build, otherwise at
most every 6 days) and re-opens the page each stored list came from. It respects robots.txt and opens one page per
product. Results go to `data/ingredient-sources-status.json` (not in git): `same`, `partial`, `changed`, `gone`,
`unreachable` or `blocked`. In the app a `changed`, `partial` or `gone` page means that product can no longer get
"Looks fine": it shows "Source page changed, check the label". A confirmed page keeps the list's date fresh. When a
page changes, look at it again and update or remove the stored list. If you're adding a product anyway, also consider adding it to Open Beauty Facts, so it ends up in the catalogue for everyone.

