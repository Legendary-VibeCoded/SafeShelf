# ShelfLove change checklist

Run through this after **any change to search, the ingredient vocabulary, the avoid list or the product
catalogue**. The goal: everything search can find is also flagged on product labels, and nothing that
used to be flagged stops being flagged.

Search and flagging use **different code paths**, so a term can easily be findable but never flagged
(or the other way round). Most of the checks below exist because of that.

## 1. Vocabulary: findable = flagged

- [ ] Every new name, alias, code or translation added for search (catalogue `hay`, `desc`, `SYN`) is also
      in the matching data: `alts` for single terms and additives, `hit` / `exact` / `maybe` for groups.
- [ ] New additives and colours: name, E-number, CI number(s) and Dutch name all in one entry
      (`ENUMS`, `E2CI`, `CIONLY`), so adding any one form catches all the others.
- [ ] No duplicates: if a built-in entry (`SINGLES`) shares a name with an additive, it's merged, not listed twice.
- [ ] Group exclusions (`not`) still make sense for the new terms (e.g. mineral sulfates are not cleansing sulfates).
- [ ] Very short terms (4 letters or fewer) can't match inside unrelated words (substring matching).
- [ ] A name that is also part of other ingredient names (ethanol → phenoxyethanol, triethanolamine) goes in
      `WORDONLY` so it only matches as a whole word; if only a few names clash (appel → appelzuur, apple → pineapple),
      list them in `NOT_INSIDE` instead.
- [ ] The Popular list in the search bar (`POPULAR_ING`) only points to entries that exist; re-check it against
      current allergy statistics now and then (last: Nov 2026, ESSCA / RIVM / EuroPrevall / EAACI).
- [ ] Chemical (IUPAC) names: add the full name **and** a distinctive fragment (e.g. `dimethylbutanamide`), so labels
      written with dots, without brackets or abbreviated still match. Long names also match punctuation-free (`altHit`).
      `normRaw()` turns a dot between digits into a comma (2.4- → 2,4-, after % amounts are stripped), so search,
      pasted lists and labels all treat 2.4-… and 2,4-… the same. Test the search box with both forms.

- [ ] Pattern alts: an alt starting with `re:` is a regular expression tested on the normalised ingredient (`altHit`, `hitStr`),
      `k:` is a name used only to find the entry (search, `knownIng`, paste-a-list). Both stay out of `hay` (`plainAlts`).
      Regexes containing `|` or `;` go in the pattern array after `MORE_SINGLES`, not in the `MORE_SINGLES` string.
      Group `hit` entries may also be `re:`; every `g.hit.some(...)` must go through `hitStr`.
- [ ] Abbreviations (PET, DEA, PCA, DBP, lye, mel …) are in `WORDONLY`, so petrolatum is not PET and caramel is not mel.
      A new short alt that is also part of longer words needs `WORDONLY` or a `NOT_INSIDE` entry (keyed by norm or by the raw `re:` alt).
- [ ] TEA: `tea-…` and `tea lauryl/cocoyl/stearate…` are triethanolamine; tea, green tea, black tea and tea tree are not.
- [ ] Run t106 (pattern hits and false positives: bacon, teeth, cocoa, caramel, polyethylene glycol vs ethylene glycol,
      terephthalate vs phthalate, aminomethyl propanol vs propanol).

- [ ] Family entries (`FAMILY`: AHA, Phthalates, Polymers, Citrus oils …) never absorb an additive in `catalog()`; an E-number
      whose name is one of their alts (lactic acid E270) stays its own entry.
- [ ] A line or search that contains a known name (“cananga odorata flower oil”, “pelargonium graveolens * oil”) maps to that
      entry via `bulkContains` (longest name wins; `*` is ignored). Run t116 with a list to check recognition.

## 2. Spelling and normalising

- [ ] Changes to `norm()` / `spell()` apply equally to all four sides:
      - label ingredients (`parseList`)
      - avoid-list terms (`termAlts`)
      - group lists (`spl` in `G`)
      - search queries (`combo`)
- [ ] `spell()` in the app and `spell()` in `tools/build_catalogue.py` stay identical: the name index
      files are keyed by a word's first three letters *after* spelling rules (oestr → estr changes the key).
- [ ] Display still looks right: `codes()` capitalises E-numbers and CI numbers in verdicts.

## 2b. Splitting labels into ingredients

- [ ] `parseList()` in the app and `split_ingredients()` / `clean_ingredient()` in `tools/build_catalogue.py` split
      the same way: top-level commas and semicolons, **not** commas between digits (2,4-…, 1,2-hexanediol, 12,5%),
      brackets attached to a chemical name stay part of it.

- [ ] List quality: a list without a single real word (4+ letters, like "Ty" or "-") is unusable in the app
      (`listUsable`) **and** dropped by the builder; skin and hair lists with fewer than 3 ingredients get
      "may be incomplete" (`looksIncomplete`), never a plain "Looks fine".

- [ ] Product types: `COSMETIC_RE` / `FOOD_GUARD` in the app and `COSMETIC` / `FOOD_GUARD` in the builder stay identical,
      and type comparisons use `typeOf()`, not the raw `cat` (which only says which database a product came from).

## 3. Entries she already saved

- [ ] Never rename a term, code or group key. Add aliases instead; saved entries are linked by their `term` / `key`.
- [ ] Old saved entries pick up new aliases through `ALTMAP` (`ids` must include every form the entry could have been saved under).
- [ ] Backup / restore still accepts every avoid-entry type (`group`, `term`, `rule`, `brand`, `product`), and so does the private data repo sync once it exists.

## 4. Avoid-entry types (group, term, rule, brand, product)

- [ ] A new type is excluded from ingredient matching in **both** places in `matchItem`, and handled in:
      - `ingAvoid()`
      - `avoidKind()`, plus its filter chip
      - `allergenLabel()`
      - the row text in `renderAllergens()`
      - `avoidOf()` / `avoidedBy()`
- [ ] Custom text rules (`ruleHit`: contains / begins with / ends with) use the same normalised names as the rest of
      the matching, and the preview on the avoid list page uses the same `ruleHit`.
- [ ] `analyze()` still marks avoided brands and products Not safe, and alternatives skip them (pass `name`, `brand`, `ean`).

- [ ] Paste a list (`bulkSplit`/`bulkFind`/`bulkStatus`/`bulkAdd`): splits on new lines, `;` and commas, but not on a comma
      between digits (1,4-dioxane) or inside brackets. Matching: exact names, then alts, then group hits; notes in [ ],
      bracket text and text after two spaces are tried away. Three lists: Found, Not found, Removed. Remove / Put back only
      redraw `#bulkres` (no scroll jump) and statuses are recomputed, so a duplicate takes over when the first line is removed.
      Nothing is added before she presses Add; Removed lines go nowhere. Clear (`bulkclr`, shown only when there is text or
      a result) empties the box and the three lists without a re-render.
      The Add button sits under all three lists; after Check the list the page scrolls to it. Her own list stays on her device, never in the repo.
- [ ] Paste a list exists on all three lists (`bulkCard('avoid'|'safe'|'care')`, state per list in `ui.bulks`, ids with
      suffix '' / '-s' / '-c', acts `bulkchk:L`, `bulkrm:L|i`). Lines already on another of the three lists are skipped,
      groups are skipped for the safe list.
- [ ] Safe and Use with care pages mirror the avoid list: kind chips (`kindChips`, `ui.sfilt`/`ui.cfilt`), a “which products”
      line per entry (`safeImpact`, `careImpact`), text rule, paste a list, Good to know.
- [ ] Not found lines are added as her own text **and** to `safeshelf-missing-ing` (`missIngNote`). Missing info shows them
      in their own section, counts them in the menu, Copy list / Send to GitHub include them as bare names only.

- [ ] Text rules exist on all three lists (`ruleCard('')`, `'-s'`, `'-c'`; form ids `frule`, `frule-s`, `frule-c`).
      A rule on the safe list goes through `safeIng`, on the care list through `careOf`; labels via `allergenLabel`/`careLabel`.
      A new rule mode must work in `ruleHit` for all three. Lists that show alts filter out `re:`/`k:` names (`isPat`).

- [ ] Avoid list ⇄ Use with care: rows have Move buttons (`moveEntry`, keeps the entry as is, Undo in the toast; brands
      stay on the avoid list). Adding from search to one list while it is on the other asks first (`okToAvoidCare`, `addCare`).
      A new entry type must work in `sameEntry` and on both lists.

## 4b. Safe list

- [ ] Safe ingredients (`safeIng`) are skipped in **both** `matchItem` and `avoidEntryFor`; they match by name or any
      of their aliases (exact name, not "contains", so a safe "glycerin" doesn't exempt "ethylhexylglycerin").
- [ ] Safe products (`safeProduct`) always count as fine in `analyze()`, also over a brand on the avoid list.
- [ ] Something can't be on both lists: adding to one asks which list to keep (`addSafeIng`, `addSafeProd`, `okToAvoidSafe`).
- [ ] `S.safe` is saved everywhere the avoid list is: localStorage, Claude account sync (settings doc), backup copy and restore.
- [ ] Search rows show the ✓ for safe items and offer Add to / Remove from safe list (not for groups or custom text).

## 4c. Broad filter (diets) and the 14 allergens

- [ ] Diet rules live in `DIETS`, `DLIST`, `DMAYBE`, `DPORK`, `DBEEF`, `DALC`, `DLACT` and `dietRules()`. A new animal ingredient goes in the right list; a plant ingredient with an animal word in its name ("cocoa butter", "kokosmelk", "graham") goes in `PLANT_NOT`.
- [ ] Watch for short words hiding inside other words ("bone" in "bonen", "ham" in "graham", E120 in E1200): use the exact list or a regex instead of a plain substring.
- [ ] `dietCheck()` skips safe-list ingredients and respects labels (vegan/vegetarian label turns a hard hit into Needs a look; lactose-free label clears lactose).
- [ ] `withDiet()` folds diet results into `analyze()`, so dashboard, watchlist, verdicts, search marking/hiding and alternatives all follow. Check `markUnsafe` and the FULL fetch in `searchStatus` still run when only diets are set (no avoid list).
- [ ] One main diet at a time (`DIET_MAIN`, radio buttons); extra restrictions combine freely. `DIET_COVERS` says which extras a main diet already includes (shown as "included with …"). Old saved data with several main diets is cleaned by `normDiet()`.
- [ ] `DIET_ALG` lists which of the 14 allergens each diet already rules out; their buttons show "via <diet>" and switch on and off with the diet without touching the avoid list.
- [ ] Multi-word entries stay whole in the word lists ("fish oil", not "fish" + "oil"); Dutch compounds (kipfilet, rundergehakt) are caught by the word-start regex on `DLIST.meat`, with exceptions in `MEAT_NOT` (kippeneieren, kipkruiden).
- [ ] Barcode Scan (EAN) (menu item `quick`, hidden on computers unless Settings → Barcode scan → Show is on; `isDesk()`,
      `scanInMenu()`). Capture method `prefs.scanMode` = scan / photo / both (Settings only), buttons from `scanButtons()`.
      Results open in the card over the current page (`openSheet`/`renderSheet`/`closeSheet`, `#qsheet`, 1 s fade):
      watchlist / avoid / safe / scan another at the top (`sheetTop`, `sheetAct`). Back and Escape close the card.
- [ ] Scan flow: the header icon / Capture opens the phone camera straight away (`#qcap`), live scan runs on the
      Barcode scan page; the card only opens with a result or a not-found (`lookupToCard`). Opening the page from the
      menu stays at the top. Recent scans (`safeshelf-scans`, `recordScan`, `recentScans`) under the buttons; how many
      is `prefs.scanRecent` (1-15, default 5) in Settings → Barcode scan.
- [ ] Alternatives also load the product's own brand file (`cataBrand`) and show the same product in other sizes first
      (`isVariant`, `nameCore` strips sizes/packs; only generic words in `VAR_OK` may differ, never a flavour or line like Ultra), with "Use this list" when the product has no ingredient list.
- [ ] USDA FoodData Central fallback (`fdcSearch`, `fdcByBarcode`): only when Open Food Facts has no ingredient list
      for a food barcode (or doesn't know it); also feeds "same product" alternatives by name. The key is `prefs.fdcKey`,
      entered in Settings → Barcode scan, stored in this browser only. NEVER put a key in the code or the repo: USDA
      deactivates keys found online. Without a key `DEMO_KEY` is used (a few lookups per hour).
      Also used by the database update check (`refresh`) for food products without a list.
      The card and update messages always say whether USDA was checked and why it failed (`fdcNote`, `ui.fdcErr`:
      key refused / demo key refused / hourly limit / not reachable).
- [ ] "Probably the same product" (`sameBox`): on the scan card and on watchlist products without a list, the best
      variant from `findAlternatives` (catalogue / Open Food Facts first, then USDA by name) with Use this list. The
      find-the-list help has UK shop searches (Tesco, Sainsbury's, Ocado) for food. For barcodes without a name it links
      EAN-Search (names only, no ingredients; automated use needs a paid account).
- [ ] Hand-found lists (`handFor`): an entry in `data/ingredient-sources.json` with a word-for-word `ingredients` list is
      used as a source ("Found by hand: <site>") after Open Food Facts and USDA, in scans and in the update check.
      The weekly source check (`tools/verify_sources.py` → `data/ingredient-sources-status.json`, read into `HSTAT`)
      downgrades a product to Needs a look when its source page changed, partly matches or is gone (`handState`, in analyze).
- [ ] Missing info (menu → Settings and data): `missingList()` = scans and search results without a list or photo
      (`missNote`, `safeshelf-missing`, on this device only) + watchlist products without them, minus removed ones
      (`safeshelf-missing-hide`) and ones solved since (list found, hand-found list added). Copy list (`missingText`) and
      Send to GitHub (pre-filled public issue, label `missing-info`, only barcodes and names).
- [ ] Missing photos: `variantPhoto()` takes the photo of the same product in another size from its brand file
      (watchlist update check and scan card), shown with "Photo: same product, other size" (`imgVar`).
      One-tap setup: opening `…/#fdckey=KEY` saves the key on that device and strips it from the address.
- [ ] Lookup links (`lookupLinks`, cosmetics only, by brand + name): EWG Skin Deep, SkinSAFE (via a Google site search;
      their own search URL couldn't be verified), INCIDecoder. Also in `qnfHelp(code,p)`. These only open the sites, no data is copied.
- [ ] Phones (≤1100 px, list and details stacked): a dark line labelled "Product details" separates the watchlist from the
      product below it (`main:not(.wide)>#detail`). Not shown on desktop, where they sit side by side.
      Between the tiles and that header a small bouncing down-arrow (`#downhint`) shows when the list has at least 1 tile.
- [ ] Avoid list rows: the red/yellow "Not safe: … / Needs a look: …" product names are links (`goprod:<id>`) that open the
      watchlist on that product and flash its tile (`#list .flash`); "N more" opens the matching status filter.
- [ ] A dark divider (`hr.listdiv`, list width) ends the list on the Avoid list (before Custom text rule) and on Use with
      care (before Products on your watchlist).
- [ ] Dashboard: group tags (`.dchips.dkinds`) are inverted so they don't look like list entries.
- [ ] Alternatives: no button; product pages show "Scroll down to find alternatives" and `altBottom()` loads them when
      the bottom comes into view (`armAlts()`, IntersectionObserver; in the card the card is the scroll root).
      `findAlternatives` only keeps candidates that share the database category (`specCat`) or have the product-type word
      in their name (`altScore`); shared name words and brand rank them. Never trust the databases' full-text search alone:
      "energy" matches the nutrition table of every product.
- [ ] Quick check internals (`startScan`, `quickEan`, `quickLanding`): a scanned barcode goes through `quickLookup` → `runQuick`, so the result uses the same `analyze()` as everything else. The camera stops when leaving the page or hiding the app.
      `lookupEan` tries 12-digit codes as 13 digits with a leading 0 too (and the other way round), `offName()` accepts a
      name in any language (or the brand) for barcode hits, and a database that errors (e.g. 429) is reported as
      "didn't answer", never as "not found". Not found shows `qnfHelp()`: web search, INCI Beauty, add to OFF/OBF.
- [ ] New EU allergen: add a group to `GROUPS`, an entry in `EU14`, `G2B` and `BADGE`, and an icon in `ICONS`.
- [ ] Vegan leaf: `veganState()` (label/analysis tags, or name-index flag 4) and never when the ingredient list has a clear animal ingredient.
- [ ] Search: diet words in `DIET_WORDS` show a Broad filter row with Turn on/off.
- [ ] `S.diet` is saved in localStorage, the account sync settings doc and backups.

## 4d. Use with care (orange)

- [ ] `S.care` holds ingredients/groups that are fine in small amounts. `withCare()` runs last in `analyze()`: orange (`status:'care'`) when one is in the top quarter or middle of the list, or 2+ are present; low in the list stays ok with a note.
- [ ] The watchlist page has two filter rows that combine: status (`ui.filter`: all/ok/attn/care/bad, chips in `#lstat`) and type (`ui.cat`). The selected product follows the filters. A new status needs a chip there.
      Counts on the chips are **products**. The care filter shows "Watching for:" with her care ingredients and an empty
      pill (`careEmpty()`). All product counts for care use one sentence, `careSentence(n)`: "None of your products contain
      this ingredient" / "2 of your products contain these ingredients" (watchlist pill, listed-under note, care page). An empty filter hides the product page (`ui.lempty`); a product picked from
      outside the list (search, Recent, add) that the filters hide resets both filters to All (`ui.lastSel`/`ui.listPick`).
- [ ] Anything that counts statuses must know `care`: `passes()`/`FILTERS`, menu counts, dashboard counters, list dots (`s-care`), verdict colours.
- [ ] Items already flagged by the avoid list or marked safe are skipped by `careCheck()`. Adding to care asks before moving something off the avoid or safe list.
- [ ] `S.care` is saved in localStorage, the account sync settings doc and backups.
- [ ] Back/forward: each page change pushes a browser history entry (`syncHistory`, key = `pageKey()`: view, the
      open product, a Quick check result). `popstate` restores the page, filters and scroll position, so Back only leaves
      the site from the first page. Filter changes update the entry instead of adding one. New views need nothing extra,
      but new per-page state that should come back on Back belongs in `snapView()`.
- [ ] A refresh or pull-down stays on the same page: `saveView()`/`restoreView()` keep view, filters, selected product,
      settings tab and scroll position in sessionStorage (`safeshelf-view`, per tab). A new page needs adding to `VIEWS`.
- [ ] Menu order: Dashboard, Quick check, Broad filter, then the collapsible **My lists** section (`sec('l',…)`):
      Watchlist, Safe list, Use with care, Avoid list. Then Settings and data, then Recent.
      List icons are coloured (Watchlist plain/black, Safe list green, Use with care yellow, Avoid list red; `lc-*`),
      and a list name turns bold, in the same colour, when it has at least 1 item (`has`); Watchlist stays black.
- [ ] Use with care has its own menu item in My lists with the ingredient count (`nav('care',…)`). It holds
      ingredients and groups only, never products or brands. Adding one jumps to the page and highlights it (`ui.justCare`).
      The page lists the ingredients first, then the watchlist products that contain them. The tour has a Use with care step.
- [ ] The "To add something, search…" card on the Avoid list, Use with care and Safe list pages only shows while that
      list is empty, in the same layout with a Search to add button.

- [ ] Products can be on Use with care (`type:'product'`, `careProduct`, `addCareProd`): orange unless the ingredients make
      it Needs a look / Not safe; safe and avoid lists still win. `careOf` skips product entries. Moving between avoid,
      safe and care asks first. Search shows Use with care on products and on free-text ingredients too.

## 5. Adding products

- [ ] Every path that puts a product on the watchlist goes through `guardWatch()` (conflict dialog):
      - search
      - the preview's Add button
      - the manual form
      - "Use this" on a database result
      - Claude's suggestions
- [ ] Products from the name index are lightweight: anything that adds or previews one calls `fullDb()`
      first, so the ingredient list comes along (otherwise it can't be checked).

## 6. Search results

- [ ] New term types appear under "Ingredients", and show **Remove** when already on her avoid or safe list.
- [ ] Exact matches still come before typo matches, and typo matches don't drown out real results.
- [ ] Custom "Avoid “…”" row only shows when nothing real matched.
- [ ] Every scope in the search dropdown (All, Ingredients, Products, Brands) still shows the right kinds of results;
      new result kinds are assigned to a scope in `gsItems`.
- [ ] Ingredients are ranked by their own name (`ingScore`), not by words in their description.
- [ ] Duplicate hiding (`dedupeResults`, Settings toggle) only merges the same brand + name in other sizes or packs
      (`PACK_RE`); variants such as "Zero" or another flavour stay separate, and the entry with an ingredient list wins.
- [ ] Every result kind does something when its row is clicked (`gsPick`), not only via its buttons.
- [ ] Unsafe products in search (`searchStatus` / `markUnsafe`) handle every result kind and avoid-entry type,
      and respect the Settings choice (light red or hidden; watchlist items always stay visible).

- [ ] Anything that fetches during search (`searchStatus` FULL lookups, `loadBrand`, live search) must try each item once and only redraw on new data. A fetch that "fails" and redraws will loop and freeze the page. `gsCombo.redraw()` is coalesced to one draw per frame.

- [ ] An exact other name or abbreviation (TEA, PET, DEA, BP, mel, lye) counts as an exact match in `ingScore` and in the
      Best match `strength`, and the result says “also written TEA”. Two-letter searches work when they are a known name (BP).

- [ ] The last row of the search dropdown always offers “Search for … on” Google, Open Food/Beauty Facts, INCI Beauty,
      INCIDecoder, EWG, SkinSAFE, CodeCheck, USDA (plus EAN-Search for barcodes), opening in a new tab (`extSites`).
      A new outside source goes in `extSites`, which also feeds the brand window.
- [ ] Tapping a brand in search opens the brand window (`openBrandPop`): products from the catalogue file, the open
      databases and known names, watchlist items first; tapping one opens it like a search result.

- [ ] Enter in the search bar (nothing highlighted) opens the results page (`openResults`/`resultsPage`): Ingredients,
      Brands and Products, each row with the same buttons as the dropdown, then Add it yourself and Search elsewhere.
      Barcodes still open the lookup, a pasted list still opens the list check. Limits grow via `GSFULL`/`lim()`; anything
      new in `gsItems` that caps results should use `lim()`. Async results call `gsRedraw()`, which also refreshes this page.
      The page survives Back and refresh (`rq` in `snapView`/`saveView`, `pageKey`).

- [ ] Wildcards: `*` = any words (`wildRx`, `hasWild`). Search with * runs the normal search on the words, then keeps only
      results whose name matches in order, adds catalogue ingredient names that match, and offers an “Every ingredient like …”
      pattern row (avoid / care / safe). Works in the dropdown and on the Enter results page.
- [ ] Rule mode `wild` (“Matches pattern”) works in `ruleHit` on all three lists; paste-a-list lines with * become pattern rules.

## 7. Catalogue and name index

- [ ] `data/ingredient-sources.json` (hand-checked links per barcode) is copied to the site by the workflow and shown by `srcCard()`. Keep entries to pages you've checked show the same product.

- [ ] Search scope "INCI list": a pasted list (3+ items, 2+ commas) is checked by `inciCheck()` with the same `analyze()`; also works in All. INCI names leave out food-only E-numbers.
- [ ] Search speed with the big catalogue (~48,500 brands): `norm()` is memoised (`NORMC`) and `brandList()` is cached; never call `normRaw()` in a per-keystroke loop. Test with CPU throttling (t77, 4×): every keystroke should stay well under 300 ms.
- [ ] Which products the build keeps: all cosmetics; food from NL (and NL stores) plus `FOOD_EXTRA` countries when they have an ingredient list. Watch the catalogue size in the build log ("not tagged as sold in NL" count) when changing this.

- [ ] Format changes in `catalogue/b/*.json`, `catalogue/n/*.json` (product names) or `catalogue/i/*.json` (ingredient names)
      are mirrored in the app's loaders (`cataBrand`, `idxLoad`, `iidxLoad`).
- [ ] Ingredient names from the catalogue that the built-in list already covers are hidden in search (`knownIng`);
      new built-in entries automatically take over from them.
- [ ] When the index format or ingredient cleaning changes, bump `INDEX_VERSION` in `tools/build_catalogue.py`
      **and** the `index-vN.txt` name in `.github/workflows/pages.yml`, so the next push rebuilds the indexes.
- [ ] New catalogue files can be rebuilt from the cached catalogue (`--index-only`) or a full rebuild is triggered.
      Otherwise they only appear after the Monday rebuild.
- [ ] After deploy: check a shard on the live site, e.g. `catalogue/n/ket.json` and `catalogue/i/pan.json`.

## 7b. Where to buy

- [ ] Shop search links (`SHOPS` in the app) were checked in Nov 2026 against real links and the shops' robots.txt.
      If a shop redesigns and a link lands on an error page, update its entry; DA uses a Google site search
      because it has no public search link.
- [ ] Shops' robots.txt files forbid automated access to their search pages, so any automatic "in stock" check
      must stay user-triggered, low-volume and cached, or use an official API.

## 8. Verdicts

- [ ] Verdicts and the bell are calculated live, so new terms apply immediately.
      If a stored or cached verdict is ever added, recompute it after vocabulary changes, without notifying her about every product.
- [ ] The scheduled re-check (private data repo, planned) must use the same matching code as the app.
- [ ] The dashboard's "Needs attention" and counts use the same `analyze()` statuses as the watchlist and the bell.
- [ ] Links that mean "home" (logo, phone title, Cancel, empty states) go to the dashboard (`data-act="home"` or `"dash"`).
- [ ] The auto-refresh countdown line (`barState`), the Settings field and the default (5 minutes) agree. Any input
      (mouse, keys, scroll, touch) turns the line grey and restarts the countdown; it refreshes after a full quiet interval.
- [ ] Avoid list edges (`avoidImpact()`): red = the entry flags a Not safe product, yellow = only Needs a look products.
      It maps each flagged ingredient back with `avoidEntryFor()`, so a new entry type needs a case there and in `matchItem()`.
- [ ] Auto-refresh still only runs on the dashboard while nobody is using the app (`autoOk`, `userActive`), and calls the same `refreshAll()`.

## 9. Tests before pushing

- [ ] For each new term: search finds it, **and** a sample label containing it is flagged.
      Test both spellings and every code form.
- [ ] An entry saved in the old format is still flagged.
- [ ] Run the browser tests: search ranking, avoid list, E/CI numbers, spelling variants, avoid brands and products, conflict dialogs.
- [ ] Desktop and phone screenshots of the changed screens.
- [ ] Update help texts ("Good to know", How it works) if what she can add or search for changed.

## Tidy up, layout and category fixes (Dec 2026)
- [x] Parser splits "Titanium dioxide . zinc oxide" (stray " . " separators) into separate ingredients
- [x] Tidy up card on avoid/safe/use-with-care lists: split stuck-together entries, merge spelling variants, remove doubles (with Undo)
- [x] Product page: ingredients full width with Alternatives below, both closed by default, thin lines between ingredient rows; ✓ safe button sits left next to +
- [x] Bug: "peel oil" matched the fish term "eel " and showed Fish / not vegan. Removed the term (the exact word "eel" still matches)
- [x] Ingredient suggestions no longer show importer/address lines or brand names (client filter + catalogue builder drops them; names seen on only one label are skipped)
- [ ] Still to check on the live catalogue: other wrong categories (needs the weekly build to run again)
- [x] Recent list in the menu: small red "Clear" link next to the label, only visible on hover (always visible on touch screens), with Undo
- [x] Dropdown shows more per category; grey inline auto-predict (Tab or → accepts); ingredient suggestions also hide names containing a brand word
- [x] docs/DATA.md: data sources and what cannot be pulled reliably
- [x] Tried extra API sources (INCI API, Data and APIs, Dermalytics): removed again. Not free long-term / blocked from a web page (CORS)
- [x] Backup and restore: Save backup (.shelf file) and Load backup (with Undo) replace the old "Copy my data" text box
- [x] Search: remembers the last search and refills it (selected) when the empty bar is clicked; Settings > Search > "Remember last search" (on by default)
- [x] Search stays open when you tap Add to avoid/safe/care/watchlist in the dropdown (page changes behind it, list refreshes); closes when you click outside
- [x] Use with care colours brighter (orange and yellow, light and dark theme); the "Use with care" menu item now uses the orange
- [x] Missing info: every product page shown without an ingredient list, or with a very short one (under 3 ingredients), is added automatically (not only products found via search)
- [x] .shelf backup now holds lists, watchlist, broad filter, missing info (products, dismissed, unrecognised ingredients), preferences incl. USDA key and last search, recent scans, search scope; older backups still load
- [x] "Scan ingredients text from label (OCR)" link on every product page: photo is read on the device (Tesseract.js, English + Dutch, loaded once from a CDN), text is cleaned and shown for correction, compared with the saved list (new / missing ingredients), then added as a new "Label photo (OCR)" source with today's date (Undo available)
- [ ] Test the OCR on real photos of her products (could only be tested with a stand-in reader here); consider hosting Tesseract files in the repo
- [x] OCR: the link opens the phone camera directly (plus "or choose a photo"); reader tuned for one block of text, symbols blocked, unsure short words dropped, stray marks at line ends removed
- [x] OCR clean-up from a real photo (Treacle Moon label): drops noise words at line starts (numbers, words ending in ":", lone lowercase/ALL-CAPS words), cuts trailing text after the list, restores missing commas after known ingredient names, offers one-tap fixes for words one letter off a known ingredient (Gycerin -> Glycerin)
- [x] OCR "Not found" list under the scan check: names not in the ingredient database each get Add anyway, Did you mean? (up to 5 spelling suggestions from the catalogue) or Ignore (left out when the list is added), with Undo. Replaces the old tap-to-fix chips.
