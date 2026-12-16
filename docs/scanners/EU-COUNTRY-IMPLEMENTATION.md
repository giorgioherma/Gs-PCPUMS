# Country implementation work packages — 2026-12-16

## Current execution contract (supersedes prior research-only assignments for these packages)

Agent 1 is the integration lead. C01–C09 are isolated implementation packages, not duplicate research assignments. Start with C01, C02, C03, C04, C05 and C08 if six sessions are available; the other packages can run in parallel when capacity permits. Deployment is owner-controlled. No agent is started by this document.

Immutable engine code base: `bc445294dd4278e8f9980d56009eb2261dcce339` (296/296 regression tests).
Immutable private data base: `7f88050e18ba3933f753d0764bbca9dc6d9bbbe9` on `dev/eu-newest-integration`.
Read current `AGENTS.md`, `CURRENT-TASK.md`, `docs/ARCHITECTURE.md`, `docs/MARKET-RESEARCH.md`, `docs/MILESTONE-RECAP.md`, this contract and `data/eu_country_work_packages.json` on `staging/hwindex-valuation-alarm` before work. The manifest is the frozen allocation of all 91 storefronts, with 21 live-tested partial adapters at the split, not current production status.

| Package | Country scope | Assigned sources | Live-tested at split | First implementation queue |
|---|---|---:|---:|---|
| C01 | Slovenia, Croatia, Malta | 9 | 2 | slo-tech, aukcije-hr, maltapark |
| C02 | Germany, Austria | 10 | 0 | quoka, hood, hardwarehalle |
| C03 | Italy | 5 | 0 | hardware-upgrade, toms-hardware-it |
| C04 | France, Benelux, Luxembourg | 12 | 3 | hardware-fr, paruvendu, vavato, bazar-lu, luxmaart, olux |
| C05 | Poland, Czechia, Slovakia | 13 | 6 | lento, annonce, aukro-cz |
| C06 | Spain, Portugal, Ireland | 9 | 3 | none; authorized alert route review |
| C07 | Sweden, Denmark, Finland | 8 | 4 | sweclockers, guloggratis, huuto |
| C08 | Estonia, Latvia, Lithuania | 8 | 0 | osta-ee, hinnavaatlus, ss-com, andele-mandele, alio |
| C09 | Romania, Bulgaria, Hungary, Greece, Cyprus | 14 | 3 | lajumate, okazii, insomnia, vendora, bazaraki |
| A1 | Cross-border platforms and integration | 3 | 0 | Shared integration and supported platform research |

## Exact ownership and disposition

### C01 — Slovenia, Croatia, Malta

Engine branch: `dev/eu-country-c01`; private branch: `dev/eu-country-c01`.

- `aukcije-hr` — pending_implementation
- `bolha` — method_hold: Existing roster restriction: restricted_method
- `bug-hr` — live_tested_partial
- `index-oglasi` — method_hold: Existing roster restriction: restricted_method
- `maltapark` — pending_implementation
- `njuskalo` — method_hold: Existing roster restriction: restricted_method
- `oglasnik` — live_tested_partial
- `salomon` — route_review
- `slo-tech` — pending_implementation

Oglasnik hidden server-rendered visibility; Bug.hr repeat/ordering. Bolha, Njuškalo and Index Oglasi have existing method holds.

### C02 — Germany, Austria

Engine branch: `dev/eu-country-c02`; private branch: `dev/eu-country-c02`.

- `computerbase` — route_review
- `hardwarehalle` — pending_implementation
- `hardwareluxx` — route_review
- `hood` — pending_implementation
- `kleinanzeigen` — method_hold: Existing roster restriction: restricted_method
- `markt-de` — method_hold: Published terms explicitly prohibit automated reading/collection without written permission.
- `quoka` — pending_implementation
- `shpock` — method_hold: Official Austrian terms prohibit automated extraction and commercial use absent authorization; browser parser remains offline-only.
- `willhaben` — method_hold: Existing roster restriction: restricted_method
- `zoll-auktion` — method_hold: Existing roster restriction: restricted_method

Review existing source research for Hardwareluxx, ComputerBase and Shpock before any new request. Kleinanzeigen, Markt.de, Zoll-Auktion and Willhaben remain restricted.

### C03 — Italy

Engine branch: `dev/eu-country-c03`; private branch: `dev/eu-country-c03`.

- `bakeca` — deferred_route: HTTP 403 at category
- `hardware-upgrade` — pending_implementation
- `subito` — method_hold: Existing roster restriction: restricted_method
- `toms-hardware-it` — pending_implementation
- `wallapop-it` — deferred_route: HTTP 403 at robots retrieval

Bakeca and Wallapop IT deferred; Subito method hold. Focus on forum original-thread timestamps and sale/wanted prefixes.

### C04 — France, Benelux, Luxembourg

Engine branch: `dev/eu-country-c04`; private branch: `dev/eu-country-c04`.

- `2dehands` — live_tested_partial
- `2ememain` — live_tested_partial
- `bazar-lu` — pending_implementation
- `hardware-fr` — pending_implementation
- `leboncoin` — method_hold: Existing roster restriction: restricted_method
- `luxmaart` — pending_implementation
- `marktplaats` — live_tested_partial
- `olux` — pending_implementation
- `paruvendu` — pending_implementation
- `rakuten-fr` — method_hold: owner-confirmed closure notice
- `tweakers` — method_hold: Existing roster restriction: restricted_method
- `vavato` — pending_implementation

Existing Marktplaats/2dehands/2ememain share adapter; keep BE locale dedup and sort/price gaps as one family. Leboncoin and Tweakers method holds; Rakuten FR unavailable in research.

### C05 — Poland, Czechia, Slovakia

Engine branch: `dev/eu-country-c05`; private branch: `dev/eu-country-c05`.

- `allegro` — deferred_route: Category transport timeout
- `allegro-lokalnie` — live_tested_partial
- `annonce` — pending_implementation
- `aukro-cz` — pending_implementation
- `aukro-sk` — deferred_route: HTTP 403; stage uncertain
- `bazar-sk` — deferred_route: Repeated connection reset; stage uncertain
- `bazos-cz` — live_tested_partial
- `bazos-sk` — live_tested_partial
- `hyperinzerce` — live_tested_partial
- `lento` — pending_implementation
- `olx-pl` — live_tested_partial
- `sbazar` — deferred_route: Previously denied route; no retry absent new permitted evidence
- `sprzedajemy` — live_tested_partial

Existing OLX PL, Lokalnie, Sprzedajemy, Bazos CZ/SK and Hyperinzerce; prioritize native ID binding on Lokalnie and real newest-boundary proof. Allegro, Bazar.sk, Aukro.sk and Sbazar routes deferred.

### C06 — Spain, Portugal, Ireland

Engine branch: `dev/eu-country-c06`; private branch: `dev/eu-country-c06`.

- `adverts-ie` — method_hold: Existing roster restriction: restricted_method
- `custojusto` — live_tested_partial
- `donedeal` — live_tested_partial
- `htcmania` — route_review
- `milanuncios` — method_hold: Official conditions prohibit automatic access for copying content without prior written consent; native saved-search alerts remain an alternative.
- `olx-pt` — live_tested_partial
- `wallapop-es` — deferred_route: HTTP 403 at robots retrieval
- `wallapop-pt` — deferred_route: HTTP 403 at robots retrieval
- `zwame` — route_review

Existing OLX PT, CustoJusto and DoneDeal. HTCMania and Zwame require access/route review, Wallapop ES/PT deferred, Adverts.ie method hold.

### C07 — Sweden, Denmark, Finland

Engine branch: `dev/eu-country-c07`; private branch: `dev/eu-country-c07`.

- `blocket` — live_tested_partial
- `dba` — live_tested_partial
- `guloggratis` — pending_implementation
- `huuto` — pending_implementation
- `sweclockers` — pending_implementation
- `techbbs` — live_tested_partial
- `tori` — live_tested_partial
- `tradera` — method_hold: Existing roster restriction: owner_deferred

Existing Blocket/DBA/Tori and TechBBS. Resolve Nordic structured/visible price disagreement and promotion semantics. Tradera owner-deferred.

### C08 — Estonia, Latvia, Lithuania

Engine branch: `dev/eu-country-c08`; private branch: `dev/eu-country-c08`.

- `alio` — pending_implementation
- `andele-mandele` — pending_implementation
- `hinnavaatlus` — pending_implementation
- `okidoki` — deferred_route: HTTP 403 at category
- `osta-ee` — pending_implementation
- `skelbiu` — method_hold: Existing roster restriction: restricted_method
- `soov` — method_hold: Official user terms prohibit automated access/systematic collection without prior written consent; browser parser remains offline-only.
- `ss-com` — pending_implementation

SOOV newest route research is promising. Okidoki deferred, Skelbiu method hold.

### C09 — Romania, Bulgaria, Hungary, Greece, Cyprus

Engine branch: `dev/eu-country-c09`; private branch: `dev/eu-country-c09`.

- `alo-bg` — method_hold: owner excluded after failed browser and automated access
- `bazar-bg` — live_tested_partial
- `bazaraki` — pending_implementation
- `car-gr` — method_hold: Published terms section 8 prohibit systematic/automated collection absent prior specific written permission.
- `hardverapro` — method_hold: Existing roster restriction: restricted_method
- `insomnia` — pending_implementation
- `jofogas` — deferred_route: HTTP 403 at category
- `lajumate` — pending_implementation
- `okazii` — pending_implementation
- `olx-bg` — live_tested_partial
- `olx-ro` — live_tested_partial
- `publi24` — deferred_route: HTTP 403 at category
- `vatera` — route_review
- `vendora` — pending_implementation

Existing OLX RO/BG and Bazar.bg. Publi24/Jofogas deferred; Hardverapro and Car.gr method holds, Vatera requires a supported public route.

### A1 — Cross-border platforms and integration

Engine branch: `staging/hwindex-valuation-alarm`; private branch: `dev/eu-newest-integration`.

- `ebay` — pending_implementation
- `facebook-marketplace` — method_hold: Existing roster restriction: access_denied
- `vinted` — method_hold: No authorized automated acquisition route established; prior EU terms review reports external-tool restriction, applicable SI terms content not retrieved. Offline fixtures only pending authorization.

Coordinator owns eBay/Vinted/Facebook family scope, authorized interfaces, common runtime/registry/CI, final merge and qualification. Facebook existing access hold.

## Implementation contract

1. Read the already published A1–A10 profiles via the exact `profile_ref` in `data/eu_source_config.json`. Do not redo accepted page-structure research. Before requesting a page, check the frozen disposition, current documented evidence, native route and marketplace access restrictions; stop on explicit denial/challenges. Do not retry deferred routes absent a new supported/permitted route or integration-lead decision grounded in new evidence. No proxy rotation, identity disguise, bypass or account creation.
2. Start both branches from the pinned immutable bases if absent. Verify private repository visibility first. Work only on assigned source IDs. Implement new source-specific parser files and tests on your engine branch (use unique names such as `acquisition_c01_<source>.py`, `test_acquisition_c01_<source>.py`). Reuse existing normalization, recognition, FX, identity, screening and checkpoint interfaces. For improvements to existing shared files, record a separate patch and exact rationale; coordinator owns modifications to common runtime, source config/registry, shared family adapters, schema and project-wide documentation. Do not create a second valuation or discovery engine.
3. Reuse existing bounded private verification runner and source profile entry points. One current head per targeted scope, at most one selective detail when necessary, one request at a time per origin, cache access metadata within its valid lifetime, respect provider pacing/Retry-After. Do not conduct a historical crawl or store raw page/PII. Do not issue speculative requests to held sources. Native APIs/feeds/alerts are preferred. No seller messages, bids, purchases or financial commitments.
4. Adapters return the existing page/scope/observation contract (see `acquisition_olx.py`, `acquisition_regional.py`, `acquisition_regional_more.py`): source-native URL/ID or explicit URL-only identity, proof, retrieved and observed times separate, title, explicit native ask/currency only when supported, unknowns retained, promotion markers where verified. Keep mixed laptop/desktop scopes neutral. Preserve opaque IDs as strings. Separate bids, swaps, negotiation/unknowns and shipping from fixed asks. No inferred original posting date, availability, condition or profit. Include exact tests for price, identity, deduplication, malformed HTML and source failures.
5. Qualification: bounded live proof plus fixtures, complete engine regression and replay/idempotence where feasible. Report card count, parsed unique IDs, prices, duplicates, rejects/conflicts, screen failures, provisional candidates (not net profit), actual selected sort, date semantics, access failure stage and exact HTTP status. Newest-order qualification is separate from extracting cards; do not activate any source merely because a parser passes.
6. Each agent writes aggregate evidence and `HANDOFF.md` under `research/eu-newest/2026-12-16/country/<ID>/` on its own private branch. If using CI, use a unique workflow file `.github/workflows/eu-country-<id>.yml`, limited to your private branch, pinned engine commit, no production secrets, aggregate receipts only. Preserve distinct source outcomes; do not turn access failures into a green integration claim. No other branches or main modified.
7. Fix verified source-local defects autonomously and rerun regression. After two materially different failed implementation attempts, record decisive next experiment and move to another permitted source. Return exact engine/private commit SHAs, CI URL and results, evidence path, changes, known gaps, proposed shared changes and source-by-source state. No blanket claims of production readiness. Agent 1 reconciles conflicts, validates the handoff, integrates accepted code, runs combined regression, and owns any later production proposal; no production/schedule/financial-policy changes without owner authorization.

## Launch prompt (replace CXX)

You are country implementation agent CXX for Gs-PCPUMS. Read the latest mandatory project documents, `docs/scanners/EU-COUNTRY-IMPLEMENTATION.md` and `data/eu_country_work_packages.json` on `giorgioherma/Gs-PCPUMS` branch `staging/hwindex-valuation-alarm`. Use the immutable bases and only your assigned source IDs. Execute the implementation contract now: reuse prior research and shared engine, implement and test accessible source adapters, fix confirmed issues autonomously, and hand off exact commits and live aggregate receipts. Preserve deferred/held sources without speculative retries. Do not alter production, main, shared files, other agent branches or schedules. Report verified results in chat and your private HANDOFF.md.

