# Current hourly scanner backlog — 2026-12-17

Supersedes earlier capture lists and counts. All 91 research sources are retained: 75 active marketplace targets, 12 excluded forums, four owner-deferred storefronts (Alo.bg, Rakuten FR, Tradera, Zoll-Auktion).

| Runtime state | Count |
|---|---:|
| Target marketplaces | 75 |
| Registered diagnostic readers | 32 |
| Saved-page readers | 41 |
| Missing readers | 2 |
| Verified actual recurring live jobs | 0 |

No-network preflight reproduced 32 registered candidates, 25 reader-present transport-pending and 18 method-held (16 with readers and two missing). Readers are not live connections.

## P1 — 11 new offline readers, two captures outstanding

Actual owner Round 5 ZIP and ordinary Facebook HTML response replayed through the common saved-page reader:

| Source | Cards | Distinct observations | Numeric asks |
|---|---:|---:|---:|
| Kleinanzeigen | 27 | 27 | 25 |
| Leboncoin | 35 | 35 | 34 |
| Markt.de | 20 | 20 | 20 |
| Njuškalo | 39 | 37 | 34 |
| Subito | 42 | 42 | 42 |
| Willhaben | 30 structured (5 visible) | 30 | 30 |
| HardverApró | 100 | 100 | 87 |
| Adverts.ie | 30 | 30 | 30 |
| Car.gr | 24 | 24 | 24 |
| Index Oglasi | 12 | 12 | 12 |
| Facebook Marketplace | 20 | 20 | 19 |
| **Total** | **379** | **377** | **357** |

All are offline only and retain the existing method holds. Njuškalo duplicate cards with missing versus numeric price preserve identity with unknown ask. Conflicting numeric prices/identities are rejected. Willhaben verifies embedded active category records against ItemList links and visible fields where present. Leboncoin validates visible identity/title against structured active offers and price cents. HardverApró reserved listings preserve identity with unknown price. Facebook cards are general Paris top picks, NOT a qualified hardware search. No seller data, raw captures or credentials committed. Tests: 13 new synthetic regressions plus 21 existing reader/scan/qualification checks = 34 passed; actual owner inputs replayed; no full CI claim.

Missing reader inputs:
- Tweakers: actual second-hand Vraag & Aanbod category, https://tweakers.net/basiscomponenten/aanbod/ (existing capture is retail Pricewatch).
- Skelbiu: loaded component category, https://www.skelbiu.lt/skelbimai/kompiuterija/kompiuteriu-komponentai/stacionariems-kompiuteriams/ (no matching project capture).

Separate eBay expansion: owner supplied 10 newest-category captures (DE/IT/FR/ES/PL, components and desktops) and two ending-soon auction captures (DE and PL components). Integration is still pending. Auctions must be separate from fixed asks and only eligible within 60 minutes; no valuation/shipping gate added to this scan stage.

Facebook: 27/27 native location IDs registered, one per EU country; no city radius or live hardware delivery verified. See [city coverage](FACEBOOK-CITY-COVERAGE.md).

## P2/P3 — existing readers and transport

Already assembled readers must be reused, not rewritten. Sixteen reader-present method holds: adverts-ie, bolha, car-gr, facebook-marketplace, hardverapro, index-oglasi, kleinanzeigen, leboncoin, markt-de, milanuncios, njuskalo, shpock, soov, subito, vinted and willhaben. Bolha's previously documented original AMD fixture is still absent here; request a fresh permitted loaded category sample for a real offline replay, not for new parser development. Earlier Luxmaart and Andele Mandele loaded DOM samples resolved the structural gap; retest any available actual loaded inputs, not empty source shells.

Transport-pending readers (25): alio, allegro, andele-mandele, annonce, aukcije-hr, aukro-cz, aukro-sk, bakeca, bazar-lu, bazaraki, ebay, insomnia, jofogas, luxmaart, maltapark, okidoki, osta-ee, publi24, quoka, salomon, sbazar, vatera, wallapop-es, wallapop-it, wallapop-pt.

Registered diagnostic test candidates (32): 2dehands, 2ememain, allegro-lokalnie, bazar-bg, bazar-sk, bazos-cz, bazos-sk, blocket, custojusto, dba, donedeal, guloggratis, hardwarehalle, hood, huuto, hyperinzerce, lajumate, lento, marktplaats, oglasnik, okazii, olux, olx-bg, olx-pl, olx-pt, olx-ro, paruvendu, sprzedajemy, ss-com, tori, vavato, vendora.

All access-method-pending sources (18): adverts-ie, bolha, car-gr, facebook-marketplace, hardverapro, index-oglasi, kleinanzeigen, leboncoin, markt-de, milanuncios, njuskalo, shpock, skelbiu, soov, subito, tweakers, vinted, willhaben.

Existing method restrictions, including Car.gr and Markt.de, remain intact. Permitted public routes, native feeds/notifications or optional supported APIs must be established before polling. No bypass or speculative retries. eBay API remains optional, not default.

## P4 — coordinated Windows live qualification

After assembling the remaining available readers, rerun offline fixtures and full regression; run the existing combined Windows dry plan, then coordinate a scan-only qualification with explicit per-source outcomes. The current two-cycle runner only attempts registered eligible routes; expand connection coverage before claiming a full-marketplace scan. Record source-level positive/failed/paused counts. Missing inputs or denied routes do not block independently eligible sources. Full end-to-end hourly coverage is not yet demonstrated.

Latest owner Windows output confirms `parsel 1.10.0` is installed in project .venv; no owner installation is required. Previous cloud full suite reported one import error (cloud-only missing parsel, Bug.hr historical adapter), three skips; focused scope/reader/qualification/city suite passed 18 tests. Do not treat this cloud dependency issue as a marketplace defect.

## P5 — recurring operation

Only after supported routes have successful repeated qualification: schedule the combined scanner hourly, compare observed listings with existing measurements read-only, and deliver actionable owner review alerts. Retain boosted/repeat listings and uncertain publication times; no historical crawling or new valuation work. Reconcile each new reader, transport and verification receipt with this tracker, work-package JSON and CURRENT-TASK.md; update counts from actual runtime output.
