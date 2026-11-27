# Safe Shelf

Safe Shelf checks your favourite beauty, hair, skin and food products against your own list of ingredients to avoid. It compares every source it has for a product, so a quiet reformulation (say, coconut oil added to a shampoo you've used for years) gets caught before you buy it again.

## What it does

- **Avoid list:** search for what you react to. Groups such as Coconut, Dairy, Gluten, Tree nuts or Fragrance know the Latin, English and Dutch names (cocos nucifera, coco-glucoside, kokos, melk, wei, triticum…). Any other ingredient or E-number can be added too.
- **Watchlist:** add products by brand and name, with suggestions from a built-in list of Dutch brands and from the open product databases.
- **Sources compared:** ingredient lists from the open databases, shop pages, brand sites and your own label photos, side by side. Red means a recent source lists something you avoid, even if the others don't. Amber means the sources disagree, the information is old, or an ingredient is often coconut-derived.
- **Update checks:** products with a barcode are looked up again in [Open Beauty Facts](https://world.openbeautyfacts.org) and [Open Food Facts](https://world.openfoodfacts.org) when opened (at most weekly), or all at once with "Check all for updates". A changed ingredient list is added as a new dated source.
- **Missing products:** if a barcode isn't in the databases yet, Safe Shelf links you to add it there, so it can be found and checked next time.
- **Quick check:** paste an ingredient list in the shop to check it on the spot without saving it.

## Where your data lives

On this site everything is stored in your own browser (localStorage). Nothing is sent anywhere except the product lookups to the open databases. Use **Backup and restore** in the menu to move your data to another device or browser.

## Important

Safe Shelf helps you decide what to double-check. It reads ingredient lists, but can't guarantee them: the packaging in your hand is always the final word.

## Hosting

It's one self-contained `index.html` with no build step. GitHub Pages serves it from the `main` branch root.

Product data and photos: © Open Beauty Facts / Open Food Facts contributors, under the [Open Database License](https://opendatacommons.org/licenses/odbl/1-0/).
