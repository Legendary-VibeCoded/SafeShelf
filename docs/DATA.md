# Where ShelfLove's data comes from, and what it can't reliably get

## Sources
- **Open Food Facts / Open Beauty Facts** (open databases): products, photos, ingredient lists, allergen and label tags. Weekly catalogue build in `catalogue/` (brands, products, ingredient-name index) plus live lookups per barcode.
- **USDA FoodData Central** (needs your own api.data.gov key, stored in the browser only): US branded food, barcode lookups.
- **Hand-found lists** (`data/ingredient-sources.json`): ingredient lists copied from shop pages, re-checked weekly by `tools/verify_sources.py`.
- **EAN-Search / UPCitemdb**: product names for barcodes only, no ingredients.
- **Built-in ingredient catalogue** in `index.html`: ~700 ingredient entries, groups, E-numbers, CI colourants and their other names.
- **Extra sources, your own free key (Settings > Barcode scan)**: INCI API (inciapi.com, by barcode, 2,000/month), Barcode Lookup by Data and APIs (by barcode, 500/month, food) and Dermalytics (by product name, cosmetics, 100 welcome credits). Keys stay in the browser. Only asked when nothing else had an ingredient list; misses are remembered 30 days; the app counts use and stops when a service says it's used up.
- **Your own input**: pasted lists, label photos, your avoid/safe/care lists (stay on your device).
- "Check database" asks Open Food Facts, Open Beauty Facts, USDA and the hand-found list in turn and keeps every source it finds.

## Can't reliably get yet
- Ingredient lists for most cosmetics and many shop-brand products (Open Beauty Facts is patchy; INCI and CodeCheck refused API access).
- Current formulas: lists go out of date when a brand reformulates.
- Which variant/size an ingredient list belongs to.
- Prices, availability and where a product is sold.
- Reliable "vegan/cruelty-free" status (only what labels or databases tag).
- Clean category data from open databases: wrong brands/ingredient names exist (importer lines, addresses); filtered, but not solved at the source.
- Photos for many products.
