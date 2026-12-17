# Hourly parser integration — execution checkpoint (2026-12-16)

## Round 5 and Facebook offline reader integration — 2026-12-17

Implemented 11 additional saved-page readers in `acquisition_browser_round5.py`, integrated into `acquisition_hourly_readers.py`. Actual owner captures reproduced 377 distinct per-source listing identities, 357 numeric asks; 34 focused tests passed using fetched real dependencies, not mocked imports. Full dry preflight: 91 research IDs, 75 active targets, 32 registered heads, 41 saved-page readers, two missing (Tweakers and Skelbiu). 32 test candidates, 25 transport-pending, 18 method-held (16 reader-present + two missing), zero verified recurring jobs. No marketplace requests, access-gate changes, raw capture publication, valuation changes or schedule. See the [remaining work inventory](HOURLY-REMAINING-WORK.md) for exact evidence and next actions. Earlier numbers below are historical.


## Active remaining-work audit — 2026-12-16

See [current remaining-work inventory](HOURLY-REMAINING-WORK.md) for the authoritative counts and source-by-source next steps. Dry preflight reconfirmed 75 targets, 62 assembled readers, 13 missing, 32 registered candidates, 25 transport-pending and 18 method-held. Round 5 archive inspected: ten promising category captures awaiting parser implementation, Tweakers captured retail Pricewatch instead of classifieds. Owner evidence still needed for Tweakers, Skelbiu, Facebook (Prague pilot), and a real Bolha replay. Owner Windows already has parsel; cloud-only dependency error does not require owner installation. Earlier 76-source counts and capture requests below are historical. No live test or schedule performed.


## Owner scope update — 2026-12-16

Zoll-Auktion is owner-deferred for hourly acquisition (no capture, parser, transport or test work); preserve its historical research. Active roster: 75 marketplace IDs, 62 assembled readers (32 registered, 30 saved-page), 13 missing readers, 18 method-held (including missing readers), 25 transport-pending, zero verified recurring jobs. The earlier 76-source snapshots below are historical. The owner supplied Round 5.zip: 11 category captures, all matching remaining missing-reader source IDs; received, not yet validated for extraction. Keep the archive private. Facebook is one source with 109 candidate city scopes across the 27 EU states, Prague pilot first; [city coverage plan](FACEBOOK-CITY-COVERAGE.md). No live city transport, scheduling, or new qualification is claimed.


## Combined qualification preparation — 2026-12-16

Follow-up: [combined qualification](HOURLY-QUALIFICATION.md) prepares the two-cycle Windows test for the existing eligible set. The 14 missing-reader evidence requests below remain open. No new readers or live receipts were counted.


Scope: parser-first P1–P3, not live qualification. Parent staging commit
`0451e8433cafcfd7a5897ea07f17f12b9bd9fc42`. The v2 work-package roster is the pinned
planning baseline; the runtime assembly is the current parser inventory.

## Completed

| State | Baseline | Now |
|---|---:|---:|
| Registered diagnostic head readers | 32 | 32 |
| Saved-page readers | 29 | 30 |
| Missing reader | 15 | 14 |
| Target marketplace IDs | 76 | 76 |
| Verified recurring executions | 0 | 0 |

- Added `acquisition_hourly_readers.py`: a single offline assembly for the
  62 existing/ported readers with a common flat URL, native ID, title, nullable
  ask/currency and evidence caveats output. No live route registration. It
  accepts bounded explicit saved captures, including Firefox View Source
  exports, with a separate offline receipt. It reuses existing source-local
  extractors and the registered dispatcher; it does not invent a generic card
  parser. The worker shares the same flat observation normalization.
- Ported Bolha from existing reviewed selector configuration on
  `staging/bolha-acquisition` commit `a7bc0dbcad8f8560f9d3cc9488ec86cc2615a422`.
  Earlier AMD-category sample SHA-256
  `51b83fd6ba9f780ba2800f42b48e2dafcde4fbd7f37cc810d0a5327a68d5596c`
  documented 24 native cards; that original capture is not present in the
  current workspace, so this port was verified against synthetic structure
  regressions, not a fresh Bolha page. Sidebar cards, non-native links,
  ambiguous/zero prices and conflicting identities are excluded or withheld.
  No original baseline crawler, live registration or route authorization
  carried forward.
- eBay Browse API is now an explicit optional `--ebay-api` fallback; the
  default path reports transport pending without asking for credentials.
  The owner-saved eBay HTML reader returns identity/title; buy mode is
  insufficiently established to treat its display price as a purchase ask.
- Baseline full local regression: 463 passed; post-change full local regression:
  **471 passed** (8 additional tests). Tests include roster partition,
  offline/live separation, common schema, Bolha field and identity checks,
  Firefox Unicode source export, unknown price and no-network dry status.
  This is local verification, not hosted CI or marketplace live proof.

## Owner-supplied saved-page verification

All 33 supplied relevant marketplace captures were exercised offline against the
same assembly: 28 yielded observations, five yielded no cards. 30 unique source
IDs, 28 with positive results. Across the 28 positive captures: 1,326 parsed
observations, 952 with native usable numeric ask fields. Counts describe
captured cards, not current live inventory, sold information, valuation or
newest-first completeness. Raw captures, titles, IDs and listing rows were
not committed. Forum-only Zwame is deliberately outside this operation.

| Source | Capture result | Parsed | Numeric ask |
|---|---|---:|---:|
| bakeca | parsed | 25 | 25 |
| luxmaart | no cards | 0 | 0 |
| vatera | parsed | 50 | 10 |
| salomon | parsed | 25 | 24 |
| andele-mandele | no cards | 0 | 0 |
| milanuncios | parsed | 4 | 3 |
| vinted | parsed | 96 | 96 |
| wallapop-es | parsed | 80 | 80 |
| wallapop-it | parsed | 80 | 80 |
| wallapop-pt | parsed | 80 | 77 |
| bazaraki | parsed | 60 | 60 |
| ebay | parsed | 33 | 0 |
| insomnia | parsed | 24 | 24 |
| quoka | parsed | 20 | 19 |
| shpock | parsed | 3 | 2 |
| annonce | parsed | 20 | 16 |
| bakeca | no cards | 0 | 0 |
| jofogas | parsed | 36 | 36 |
| okidoki | parsed | 50 | 49 |
| aukro-cz | parsed | 60 | 9 |
| aukro-sk | parsed | 60 | 11 |
| publi24 | parsed | 20 | 20 |
| sbazar | parsed | 46 | 46 |
| aukcije-hr | parsed | 60 | 19 |
| hardwarehalle | parsed | 60 | 60 |
| luxmaart | no cards | 0 | 0 |
| alio | parsed | 23 | 22 |
| andele-mandele | no cards | 0 | 0 |
| osta-ee | parsed | 120 | 57 |
| allegro | parsed | 71 | 0 |
| maltapark | parsed | 52 | 50 |
| soov | parsed | 48 | 46 |
| bazar-lu | parsed | 20 | 11 |

The two Luxmaart captures have no usable cards (application shell); both
Andele Mandele captures have no supported category cards (spotlight/other
representation). These results are not evidence of empty marketplaces; prior
separate rendered-capture evidence remains historical. Older Bakeca capture
was access-denial content; its other capture parsed successfully. eBay and
Allegro keep prices unknown where purchase mode or representative offer price
cannot be established; auction-only offers and ambiguous asks are not treated
as fixed buy prices. Unknown price is retained as unknown, not zero.

## Remaining P1 parser evidence (14 missing readers)

Prior source research was reviewed. It generally documents rendered text,
links or access outcomes, not a reproducible card container + bound field
representation. No matching source-specific parser branch was found for
these 14. For each, the decisive evidence is a permitted owner-supplied
ordinary loaded category snapshot (HTML, or an expressly permitted native
notification/feed sample), with multiple listings showing the native
identity/link, title and dedicated ask. Facebook and HardverApró additionally
lack verified listing identity evidence. All 14 have existing method holds;
offline samples do not lift them. Do not fetch these programmatically until
permitted transport is established.

| Source | Existing research entry for a manual permitted sample |
|---|---|
| adverts-ie | https://www.adverts.ie/results/pc%2Bcomponents |
| car-gr | https://www.car.gr/xyma/7633/hardware-kartes.html?category=7633&lang=el&pg=1&sort=created |
| facebook-marketplace | Native Marketplace saved-search/notification, if the owner can legitimately access and provide it; no session token or credentials |
| hardverapro | https://hardverapro.hu/ — ordinary relevant hardware/desktop category |
| index-oglasi | https://www.index.hr/oglasi/informatika/pc-racunala |
| kleinanzeigen | https://www.kleinanzeigen.de/s-pc-zubehoer-software/c225 |
| leboncoin | https://www.leboncoin.fr/ck/ordinateurs/composant-informatique |
| markt-de | https://www.markt.de/elektronik-technik/computer/pcs-hardware/ |
| njuskalo | https://www.njuskalo.hr/pc-komponente |
| skelbiu | https://www.skelbiu.lt/skelbimai/kompiuterija/kompiuteriu-komponentai/stacionariems-kompiuteriams/ |
| subito | https://www.subito.it/annunci-italia/vendita/informatica |
| tweakers | https://tweakers.net/basiscomponenten/aanbod/ |
| willhaben | https://www.willhaben.at/iad/kaufen-und-verkaufen/marktplatz/pc-komponenten-5878 |

The URLs are research references, not verified live scanner routes. In
particular, recorded Car.gr and Markt.de terms prohibit automated collection
without permission; preserve the holds. For existing missing rendered
Luxmaart/Andele samples, request an ordinary full category save with cards;
for Bolha, request the AMD capture or a new permitted category capture to
repeat the source-specific test. Do not ask for account credentials.

## Reproduce locally (offline)

```powershell
python acquisition_hourly_readers.py --coverage
python acquisition_hourly_readers.py --source bolha --file "saved-bolha.htm"
python -m unittest -q
python acquisition_hourly_scan.py --sources ebay,bolha,vinted,ss-com
```

The saved reader prints aggregate diagnostics by default; `--show-listings`
explicitly prints local normalized rows. An empty capture exits nonzero; an
unavailable reader fails closed. None of these commands performs a live
marketplace request. The eBay credential path is opt-in only.

## Next

Finish the remaining source-local parsers from verified evidence; preserve
all access holds including existing offline readers. Then P4: assemble
approved transports and perform the combined Windows-local test (newest
visible bounded heads; repeats accepted), documenting individual failures
without blocking others. P5: schedule only verified eligible connections and
compare with unchanged existing measurements. No live marketplace requests,
scheduler changes, production changes, valuation changes or access gate
changes in this checkpoint.
