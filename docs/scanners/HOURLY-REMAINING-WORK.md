# Current hourly scanner backlog — 2026-12-16

This is the active remaining-work inventory. It supersedes earlier capture request lists and 76-target counts, not the historical evidence. No new parser was implemented in this audit.

## Verified inventory

| Runtime state | Count |
|---|---:|
| Target marketplaces | 75 |
| Registered diagnostic readers | 32 |
| Saved-page readers | 30 |
| Missing readers | 13 |
| Verified actual recurring live jobs | 0 |

A fresh no-network `acquisition_hourly_scan.py --qualify` reports 32 registered test candidates, 25 reader-present transport-pending, and 18 access-method-pending (13 missing readers + five reader-present). These three transport buckets are exclusive and total 75. Reader coverage is 62/75, not live coverage. The complete historical 91-source research roster is retained; 12 forum-only streams and four owner-deferred storefronts (Alo.bg, Rakuten FR, Tradera, Zoll-Auktion) are outside the active operation.

## P1 — offline readers: 13 outstanding

Round 5.zip is saved privately in project resources. SHA-256 `c8730daf19c1b3e56ad003b2a05d73e31a13384bfb24891c9cfe88a7c881f6c4`; 11 members; ZIP integrity passed. Inspected decoded HTML/DOM structure only, no listing material committed. Ten samples have promising listing links, cards or structured data; neither field extraction nor actual live transport is demonstrated.

| Source | Evidence | Next action |
|---|---|---|
| adverts-ie | Desktop/monitor classifieds; listing-shaped links | Bind native link/title/ask |
| car-gr | Current hardware classified head; item view links | Bind native fields; preserve access hold |
| hardverapro | Desktop listings with /apro/ links | Confirm native identity and price grammar |
| index-oglasi | PC category; ad-card containers | Verify native link/title/ask |
| kleinanzeigen | Newest PC accessories category; /s-anzeige links | Bind card and price |
| leboncoin | Computer category; /ad/ordinateurs links | Bind title/ID/price and exclude unrelated ads |
| markt-de | Twenty result-list-item containers | Verify native identity and ask; preserve access hold |
| njuskalo | PC component links; oglas ID-shaped paths | Verify title/price and exact identity |
| subito | Informatica category; listing-shaped links | Bind card title/price/identity |
| willhaben | ItemList JSON-LD and NEXT_DATA | Inspect native structured ad records; cross-check visible fields where present |
| tweakers | Wrong Round 5 capture: Pricewatch retail comparison | Owner: save loaded second-hand Vraag & Aanbod, candidate https://tweakers.net/basiscomponenten/aanbod/ |
| skelbiu | No matching supplied capture in rounds 1–5 | Owner: save loaded component category, candidate https://www.skelbiu.lt/skelbimai/kompiuterija/kompiuteriu-komponentai/stacionariems-kompiuteriams/ |
| facebook-marketplace | No supplied native listing/notification sample | Separate city pilot: Prague; owner can supply ordinary loaded listing-bearing capture or native notification, without credentials |

For each promising sample: implement source-local parser, bind native URL/ID, title and numeric or unknown ask/currency, exclude navigation/retail comparison and non-listing content, run source-specific regressions and report actual captured counts. Preserve repeats between scans. Failed or ambiguous sample fields remain unknown. Do not equate saved-page extraction with permission to poll.

Facebook: [109 candidate city scopes for all 27 EU countries](FACEBOOK-CITY-COVERAGE.md). Validate native location/radius, legal supported transport, cadence and shared origin limits before running city scopes. No actual city result or radius is qualified.

## P2/P3 — existing readers and transport

Already assembled readers must be reused, not rewritten. Existing five reader-present access-method holds: bolha, milanuncios, shpock, soov and vinted. Bolha's previously documented original AMD fixture is still absent here; request a fresh permitted loaded category sample for a real offline replay, not for new parser development. Earlier Luxmaart and Andele Mandele loaded DOM samples resolved the structural gap; retest any available actual loaded inputs, not empty source shells.

Transport-pending readers (25): alio, allegro, andele-mandele, annonce, aukcije-hr, aukro-cz, aukro-sk, bakeca, bazar-lu, bazaraki, ebay, insomnia, jofogas, luxmaart, maltapark, okidoki, osta-ee, publi24, quoka, salomon, sbazar, vatera, wallapop-es, wallapop-it, wallapop-pt.

Registered diagnostic test candidates (32): 2dehands, 2ememain, allegro-lokalnie, bazar-bg, bazar-sk, bazos-cz, bazos-sk, blocket, custojusto, dba, donedeal, guloggratis, hardwarehalle, hood, huuto, hyperinzerce, lajumate, lento, marktplaats, oglasnik, okazii, olux, olx-bg, olx-pl, olx-pt, olx-ro, paruvendu, sprzedajemy, ss-com, tori, vavato, vendora.

All access-method-pending sources (18): adverts-ie, bolha, car-gr, facebook-marketplace, hardverapro, index-oglasi, kleinanzeigen, leboncoin, markt-de, milanuncios, njuskalo, shpock, skelbiu, soov, subito, tweakers, vinted, willhaben.

Existing method restrictions, including Car.gr and Markt.de, remain intact. Permitted public routes, native feeds/notifications or optional supported APIs must be established before polling. No bypass or speculative retries. eBay API remains optional, not default.

## P4 — coordinated Windows live qualification

After assembling the remaining available readers, rerun offline fixtures and full regression; run the existing combined Windows dry plan, then one bounded two-cycle qualification on eligible routes. Record source-level positive/failed/paused counts. Missing inputs or denied routes do not block independently eligible sources. Full end-to-end hourly coverage is not yet demonstrated.

Latest owner Windows output confirms `parsel 1.10.0` is installed in project .venv; no owner installation is required. Previous cloud full suite reported one import error (cloud-only missing parsel, Bug.hr historical adapter), three skips; focused scope/reader/qualification/city suite passed 18 tests. Do not treat this cloud dependency issue as a marketplace defect.

## P5 — recurring operation

Only after supported routes have successful repeated qualification: schedule the combined scanner hourly, compare observed listings with existing measurements read-only, and deliver actionable owner review alerts. Retain boosted/repeat listings and uncertain publication times; no historical crawling or new valuation work. Reconcile each new reader, transport and verification receipt with this tracker, work-package JSON and CURRENT-TASK.md; update counts from actual runtime output.
