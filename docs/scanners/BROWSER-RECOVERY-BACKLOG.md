# Browser recovery backlog — 2026-12-16

Owner requests completion of marketplace coverage using supplied rounds 1–4.5 and replacement snapshots. Skip general discussion forums; dedicated sales sections remain eligible. Preserve source-specific access holds and keep unrelated scanners running. No production activation authorized.

## Owner-approved disposition — 2026-12-17

This supersedes earlier recovery actions for the seven sources below. Owner Windows Crawlee 1.11.7 Playwright pilot: `crawlee_browser_acquire.py --source allegro,bakeca,okidoki,osta-ee,publi24,bazaraki,milanuncios`. Seven attempted, three rendered responses saved, four HTTP 403 denials.

| Source | HTTP pilot | Browser pilot | Disposition |
|---|---|---|---|
| Milanuncios | 405 | Passed, 25.89 s | Phase 1 browser acquisition; qualify newest-first (captured orden=relevance) |
| Osta.ee | 403 | Passed, 184.1 s | Phase 1 browser acquisition; distinguish auction bids from fixed asks |
| Publi24 | 403 | Passed, 22.42 s | Phase 1 browser acquisition |
| Allegro | 403 | 403 | Phase 2 only; investigate authorized official API |
| Bakeca | 403 | 403 | Dropped from active acquisition scope |
| Bazaraki | 403 | 403 | Dropped from active acquisition scope |
| Okidoki | 403 | 403 | Dropped from active acquisition scope |

Phase 2 now includes Allegro alongside existing deferred sources (including Facebook, eBay, Vinted and Zoll-Auktion). Preserve historical research and readers for dropped sources; no further Phase 1 acquisition attempts. All three passes were operator-confirmed; parser replay, ordering, unattended delivery and access qualification remain outstanding. Evidence: owner-supplied console log, local browser_snapshots/latest-run.json (not independently inspected). Concurrency one, one request per source, no observed retries on denials. Increasing reported queue sizes warrant isolation review. No bypass, runtime activation, schedule or valuation changes in this documentation update.

## Verified baseline

CURRENT-TASK.md records engine 8399fa1f4de88995635606943d810f8b16c9398d, 448/448 offline tests, 36 disabled diagnostics and 28 offline-only parsers (64/91 total). Remaining 27 require reconciliation; this is not live coverage.

## Replacement snapshots — pending implementation

| Source | Evidence / next action |
|---|---|
| Salomon / Svet24 | Computer category HTML; bind native advertisement identity and price. |
| Vatera | Computer category HTML; distinguish auction and fixed purchase fields. |
| Bakeca | Historical replacement capture; dropped per 2026-12-17 owner decision. |
| Andele Mandele | Electronics route with client-side PC filter; prior spotlight cards are not verified category inventory. |
| LuxMaart | Electronics application shell; rendered listing evidence required. |
| ZWAME | Supplied Desktops discussion forum; skip this route per owner. Do not treat discussion threads as offers. |
| ComputerBase / Hardwareluxx / Tom's Hardware Italy | Prior restricted/index/error evidence; only dedicated accessible sales sections eligible. |

## Execution and evidence

Inventory all owner ZIP rounds against the 91-source registry; avoid duplicate adapters. For each missing marketplace record exact route, native identity, purchase mode, price evidence, access state, parser/test commit and CI outcome. Keep raw snapshots private. Do not advance coverage until actual parser verification. Reconcile all 18 remaining method holds/exclusions individually; retain Rakuten France and ALO.bg owner exclusions. Use permitted native methods where applicable. No retries on explicit denials. Do not stop unrelated sources.

This entry records backlog and scope only. No new adapter, test result or live qualification is claimed.
