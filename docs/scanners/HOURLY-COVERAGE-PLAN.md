# European hourly marketplace coverage — execution plan

Snapshot: 2026-12-16. Audited staging baseline `9e91e041a8faa7aef09e9c9151e96ae17546f785`. This is a staged agent assignment plan, not an activation receipt. Read [hourly discovery contract](HOURLY-DISCOVERY.md), AGENTS.md and CURRENT-TASK.md first. The exact source-to-agent mapping and tasks are also in [the machine-readable work packages](../../data/hourly_coverage_work_packages.json).

## 1. Coverage baseline

| State | Marketplace storefront IDs | Meaning |
|---|---:|---|
| Registered head reader | 32 | Can enter the existing diagnostic transport and hourly worker, subject to route gates; recorded partial live/fixture evidence, not hourly operation. |
| Saved-page reader only | 29 | Field extraction implemented, but no qualified recurring input connection. Includes eBay optional API reader, owner does not want setup now. |
| No reader integrated into staging | 15 | Bolha has a separate prepared branch; 14 others lack a staging reader. |
| **Target** | **76** | Five priority platform families represent seven storefront IDs. |
| Verified recurring hourly operation | **0** | No completed two-cycle receipt on the new hourly worker has been established. |
| General forum streams skipped | 12 | Retain history; outside this milestone. |
| Owner-deferred | 3 | Retain history; do not activate. |
| Frozen research roster | 91 | 76 + 12 + 3. |

61/76 target IDs have staging readers, not 61 live connections. Bolha's existing isolated staging branch is additional prepared work, not a counted integration. The target is 76/76 functional hourly connections where available; if a platform has no supported working route, report that constraint and keep it outstanding. No falsely equivalent substitute and no invented coverage percentage for listings.

Current implementation to reuse:
- `acquisition_hourly_scan.py`: explicit Windows current-head worker, 3600-second repeat, emits repeated observations.
- `acquisition_dispatch.py`: pinned registered direct-head routes, route and data-integrity gates.
- `acquisition_hourly_scope.py`: target universe; forum and owner exclusions.
- Browser catalog/recovery/rendered/remaining/head readers: tested against saved representations; no recurring fetch implication.
- Existing independent measurements/valuation references: read-only comparison only after successful feeds. Do not revise measurements, price thresholds, selection logic or downstream architecture.
- Separate `staging/bolha-acquisition` at `a7bc0dbcad8f8560f9d3cc9488ec86cc2615a422`: reuse source-specific code and already verified 24-card owner sample, not the legacy full baseline crawler.
- `acquisition_ebay_browse.py`: optional documented API path; do not prioritize API credentials or require registration.

## 2. Phase execution order

| Phase | Objective | Source work units | Gate to proceed |
|---|---|---:|---|
| 0 | Coordinator freezes baseline and prepares shared worker for local testing | — | Reproducible dry plan, targeted tests, explicit active source selection; no forced API setup. |
| 1 | Five priority platforms + prove the simple worker on SS.com and Bazoš CZ/SK | 10 | Inspect all five families; verify pilot with two live hourly outputs; report any unresolved priority channel and continue independent work. |
| 2 | Finish already registered current-head connections | 29 | Each eligible route has a two-poll receipt or precise unresolved blocker. No chronology gate. |
| 3 | Recover already implemented saved-page readers | 24 | Each has supported working delivery + two hourly outputs, or named remaining access/technical blocker. |
| 4 | Close remaining staged reader gaps | 13 | Each has real listing-bearing evidence, implementation/test and repeat receipt, or explicit blocked result. |
| 5 | Controlled release and existing measurements comparison | — | Coordinator verifies eligible sources together, records actual recurring success, schedules only qualified sources on Windows, checks unchanged measurement consumer. |

Phases 1–4 cover all 76 targets exactly once. Priorities can run in parallel with worker qualification; do not let an isolated blocked source stall unrelated eligible sources. Do not restart research for readers that already exist.

## 3. Agent and integration contract

- Coordinator (Agent 1): sole owner of shared registry, dispatcher, hourly worker, scheduling, integration and coverage table. At phase start pin the verified staging commit; create unique work branches from that exact commit, not old agent branch tips. The snapshot above is the initial planning baseline. Integrate small source-local patches after evidence review. Do not merge unrelated old branches wholesale.
- H01–H05 own their named source assignments for the active phase. H06 owns the pilot and tests/observability support, with coordinator review for shared-file changes. These are assignments to launch, not spawned agents. Existing work package identifiers C01–C09/A1–A10 are historical; consult them for evidence, do not repeat already verified work.
- Each agent reads mandatory project docs, this plan, its JSON package, and the relevant prior code/receipts. Use only its assigned branch (`dev/hourly-pN-hNN`) and private evidence/handoff path. Keep GitHub code/fixtures separate from actual local observations.
- Source-local new modules and regression tests may be developed independently; propose shared integration changes in HANDOFF.md rather than editing common files concurrently.
- Owner's Windows runner is the only target for live recurring tests. Agents without that runtime prepare code/tests and provide one batched command/setup request to the coordinator. Do not invent local access or count mocked tests as live. The coordinator/owner consolidates live passes, with one request sequence per origin and no competing parallel jobs.
- No active marketplace crawling in CI; use saved or synthetic fixtures. Do not bypass login, denial, robots, CAPTCHA or anti-bot controls. Prefer direct current-head reads where supported; if blocked, investigate native alert/RSS or other supported routes rather than retrying blocked access. API optional, no paid services or API setup without owner decision. No seller messages, bids, purchases, valuation research, historical crawl, new dedup or ranking.
- H06/coordinator verifies runner operational behavior before scheduling: make eBay's API an explicitly opted-in alternative instead of the current implicit credential attempt when eBay is included in the default priority list, repeat-head output includes old/boosted/repeated listings, hourly cadence, per-source failure isolation, no overlapping runs, no repeated access-denial retries across process restarts, stop cleanly, exact current timestamps. Record partial or no parsed results honestly. Existing within-head identity integrity protection remains. The current worker's in-memory pause must be made durable or scheduled as a single gated process before unattended restart scheduling; no unnecessary history of listing IDs.
- Head breadth: use relevant desktop/parts scopes, avoid arbitrary brand-only filtering and ensure useful category URLs. Start with one bounded head per scope; if a sample demonstrates one head misses busy-hour volume, report coverage gap for later refinement rather than launching a historical crawl.

## 4. Per-source assignments and next actions

State labels: Registered = existing dispatch candidate; Offline = established saved-page reader; Missing = absent from staging (Bolha separate branch). Historic route evidence is not a new live check. Direct raw access is not assumed to be possible just because a page can be captured.

### Phase 1 — Priority five platforms + live pilot

#### P1-H01 — 1 sources — `dev/hourly-p1-h01`

| Marketplace ID | Current implementation / evidence | Outstanding next action |
|---|---|---|
| bolha (SI) | **missing** — Isolated branch has 24-card AMD sample reader and disabled runner; not in staging dispatch. | Reuse staging/bolha-acquisition (a7bc0dbc): actual AMD sample 24 cards, prepared runner and detail reader, live disabled. Salvage selectors and native URLs into the single hourly worker; assess native saved-search intake or another supported direct route; do not merge legacy baseline crawler. |

#### P1-H02 — 1 sources — `dev/hourly-p1-h02`

| Marketplace ID | Current implementation / evidence | Outstanding next action |
|---|---|---|
| ebay (EU) | **offline** — Offline 33 identities / unverified fixed purchase mode; optional Browse API implemented but owner does not want setup. | Reuse offline DE browser reader (33 IDs, price withheld for unverified purchase mode); check supported direct newest route or eBay saved-search delivery. Keep optional existing Browse API code inactive unless owner later chooses it. Do not request credentials now. |

#### P1-H03 — 1 sources — `dev/hourly-p1-h03`

| Marketplace ID | Current implementation / evidence | Outstanding next action |
|---|---|---|
| vinted (EU) | **offline** — 96 saved catalog IDs/prices; no recurring intake. | Existing browser reader verified 96 IDs/asks. Confirm electronics/desktop scope without AMD-only filtering, and native saved-search notification transport; verify actual delivery with one sample and two hourly polls. Prior restriction remains. |

#### P1-H04 — 3 sources — `dev/hourly-p1-h04`

| Marketplace ID | Current implementation / evidence | Outstanding next action |
|---|---|---|
| wallapop-es (ES) | **offline** — 80 saved IDs/asks; new closest-sort raw shell has 20 placeholders; previous robots 403. | Existing reader 80 IDs/asks; latest closest-sort capture has 20 skeleton cards, zero listing links. Verify loaded newest-search head or native alerts; retain locale and verify actual item URL. Prior robots 403, no retry without new supported route. |
| wallapop-it (IT) | **offline** — 80 saved IDs/asks; previous robots 403. | Existing reader 80 IDs/asks; reuse ES family mapping, verify newest UI and native alerts for IT scope; previous robots 403. |
| wallapop-pt (PT) | **offline** — 80 saved IDs/77 asks; previous robots 403. | Existing reader 80 IDs/77 prices; reuse ES family mapping, verify PT newest UI and alert delivery; prior robots 403. |

#### P1-H05 — 1 sources — `dev/hourly-p1-h05`

| Marketplace ID | Current implementation / evidence | Outstanding next action |
|---|---|---|
| facebook-marketplace (EU) | **missing** — Existing roster restriction: access_denied | No staging reader; prior access denial. Verify account-native saved-search/marketplace notifications or official supported channel, then map actual delivered item URLs/title/price and test hourly intake. No login/challenge bypass. |

#### P1-H06 — 3 sources — `dev/hourly-p1-h06`

| Marketplace ID | Current implementation / evidence | Outstanding next action |
|---|---|---|
| ss-com (LV) | **registered** — Owner Windows 32→38 head check; simplified recurring worker unverified. | Owner Windows two-head delta already verified, 32→38 with six unseen. Run simplified worker twice hourly; keep URL identity and include repeats; no need to prove publication chronology. |
| bazos-cz (CZ) | **registered** — Pinned baseline partial evidence; not newly verified | Reuse RSS reader; run current feed and repeat hourly; check missing prices/description extraction from feed without bulk detail traversal. |
| bazos-sk (SK) | **registered** — Pinned baseline partial evidence; not newly verified | Reuse RSS reader; verify one local hourly feed read and repeat; respect previous intermittent connection errors. |

### Phase 2 — Verify and connect existing registered head readers

#### P2-H01 — 6 sources — `dev/hourly-p2-h01`

| Marketplace ID | Current implementation / evidence | Outstanding next action |
|---|---|---|
| 2dehands (BE) | **registered** — Pinned baseline partial evidence; not newly verified | Test existing fixed-price extraction and shared Belgian namespace; don't change cross-hour comparison/dedup. |
| 2ememain (BE) | **registered** — Pinned baseline partial evidence; not newly verified | Same shared Belgian parser; verify French storefront separately, preserve native ID/price gate. |
| marktplaats (NL) | **registered** — Pinned baseline partial evidence; not newly verified | Benelux parser; verify fixed asks (not bid amounts) on Dutch scope. |
| vavato (BE) | **registered** — 24 lot IDs; bids excluded | 24 lot IDs observed; retain auction leads without treating bids as fixed asking prices. |
| olux (LU) | **registered** — 19 IDs/prices, responsive duplicates; visibility unresolved | Check actual visible pricing in responsive catalog; one current head only. |
| paruvendu (FR) | **registered** — 27/30 cards, 26 priced | Run existing current-head adapter once on Windows then repeat at the next hour; check retained URL/title/price and receipt; isolate any verified defect. |

#### P2-H02 — 6 sources — `dev/hourly-p2-h02`

| Marketplace ID | Current implementation / evidence | Outstanding next action |
|---|---|---|
| allegro-lokalnie (PL) | **registered** — 60 URL-only IDs/47 asks; detail UUID persistence unknown | 60 URL-bound offers; check one head/repeat; retain URL-only IDs until actual native UUID binding. No price inference from bids. |
| hyperinzerce (CZ) | **registered** — 20 IDs/17 prices | Run existing current-head adapter once on Windows then repeat at the next hour; check retained URL/title/price and receipt; isolate any verified defect. |
| lento (PL) | **registered** — 35 IDs, 34 PLN prices; city namespace/desktop redirect unresolved | Verify existing host-local scopes and actual category page; no invented cross-city IDs. |
| olx-pl (PL) | **registered** — Pinned baseline partial evidence; not newly verified | Run existing current-head adapter once on Windows then repeat at the next hour; check retained URL/title/price and receipt; isolate any verified defect. |
| sprzedajemy (PL) | **registered** — 30/30 priced IDs | Run existing current-head adapter once on Windows then repeat at the next hour; check retained URL/title/price and receipt; isolate any verified defect. |
| bazar-sk (SK) | **registered** — Registered local diagnostic, 32 component + 32 desktop saved IDs; repeat local transport unverified. | Existing Bazar.sk parser has component/desktop scope and 32 each on saved pages. Windows only; verify one approved local scope per cycle, preserve prior transport reset history. |

#### P2-H03 — 5 sources — `dev/hourly-p2-h03`

| Marketplace ID | Current implementation / evidence | Outstanding next action |
|---|---|---|
| blocket (SE) | **registered** — 52 IDs/51 corroborated prices with unapplied patch | Current adapter has price-admission guard; verify visible/structured fields on local head. |
| dba (DK) | **registered** — 53/53 corroborated with unapplied patch | Current adapter has price-admission guard; verify visible/structured fields on local head. |
| guloggratis (DK) | **registered** — 59 IDs/30 prices | Run existing current-head adapter once on Windows then repeat at the next hour; check retained URL/title/price and receipt; isolate any verified defect. |
| huuto (FI) | **registered** — 24 IDs, no verified prices | Verify listing identities; withhold bids/unverified purchase prices. |
| tori (FI) | **registered** — 52/52 corroborated with unapplied patch | Current adapter has price-admission guard; verify visible/structured fields on local head. |

#### P2-H04 — 7 sources — `dev/hourly-p2-h04`

| Marketplace ID | Current implementation / evidence | Outstanding next action |
|---|---|---|
| oglasnik (HR) | **registered** — 100 hidden SSR prices suppressed; B01 hidden descendants fix, stale-price reconciliation pending | Existing SSR cards were hidden; verify current visible fields and price admission on one head, withhold uncorroborated prices. |
| bazar-bg (BG) | **registered** — Pinned baseline partial evidence; not newly verified | Run existing current-head adapter once on Windows then repeat at the next hour; check retained URL/title/price and receipt; isolate any verified defect. |
| olx-bg (BG) | **registered** — Pinned baseline partial evidence; not newly verified | Run existing current-head adapter once on Windows then repeat at the next hour; check retained URL/title/price and receipt; isolate any verified defect. |
| lajumate (RO) | **registered** — 32/32 IDs/prices; visible/hydrated agreement, 4 premium, actual chronological repeat unqualified | Run existing current-head adapter once on Windows then repeat at the next hour; check retained URL/title/price and receipt; isolate any verified defect. |
| okazii (RO) | **registered** — 36/37 ordinary cards, no fixed asks admitted; carousel excluded, fixed/auction mapping unresolved | Existing 36/37 ordinary cards; preserve auction-versus-fixed gate, exclude unrelated carousel. |
| olx-ro (RO) | **registered** — Pinned baseline partial evidence; not newly verified | Run existing current-head adapter once on Windows then repeat at the next hour; check retained URL/title/price and receipt; isolate any verified defect. |
| vendora (GR) | **registered** — 36 IDs/20 corroborated prices; 16 unpriced, boost and ordering unqualified | Run existing current-head adapter once on Windows then repeat at the next hour; check retained URL/title/price and receipt; isolate any verified defect. |

#### P2-H05 — 5 sources — `dev/hourly-p2-h05`

| Marketplace ID | Current implementation / evidence | Outstanding next action |
|---|---|---|
| custojusto (PT) | **registered** — 40/40 prices agree | Run existing current-head adapter once on Windows then repeat at the next hour; check retained URL/title/price and receipt; isolate any verified defect. |
| donedeal (IE) | **registered** — 32 unique IDs, 33/33 price comparisons | Run existing current-head adapter once on Windows then repeat at the next hour; check retained URL/title/price and receipt; isolate any verified defect. |
| hardwarehalle (AT) | **registered** — Registered local diagnostic; latest saved Firefox sample 60/60 price-bound; not live qualified. | Latest browser sample 60/60 priced; previous two binding failures superseded offline. Windows-only registered diagnostic; test one existing route then repeat if successful. |
| hood (DE) | **registered** — 40/47 IDs; sale type unverified, price withheld | Verify native offers; leave ambiguous sale modes unpriced. |
| olx-pt (PT) | **registered** — 52 IDs/51 prices; actual newest sort selected, repeat unqualified | Run existing current-head adapter once on Windows then repeat at the next hour; check retained URL/title/price and receipt; isolate any verified defect. |

### Phase 3 — Connect saved-page readers to functional delivery

#### P3-H01 — 4 sources — `dev/hourly-p3-h01`

| Marketplace ID | Current implementation / evidence | Outstanding next action |
|---|---|---|
| bakeca (IT) | **offline** — Saved 25 IDs/25 asks; native ID verified. | Latest 25 IDs/25 asks and native data-id/URL binding; prior direct 403. Alternative supported delivery required. |
| luxmaart (LU) | **offline** — Rendered 30 identities/30 asks; URL-only. | Latest rendered 30 URL-bound IDs/prices; previous raw shell empty. Find supported rendered delivery or alerts, preserve URL-only identity; don't infer ID token. |
| bazar-lu (LU) | **offline** — Saved-page reader in acquisition_browser_heads.py. Historical route audit: two strict UTF-8 decode failures, not denial. | Saved 20 IDs/11 fixed asks; historical two UTF-8 decode failures. Establish actual charset using headers/owner sample before one permitted local head; no guess-based retry. |
| maltapark (MT) | **offline** — Saved-page reader in acquisition_browser_heads.py. Historical route audit: robots validation ValueError, no content request. | Saved 52 IDs/50 asks; robots validation error. Investigate documented/native delivery before live request. |

#### P3-H02 — 5 sources — `dev/hourly-p3-h02`

| Marketplace ID | Current implementation / evidence | Outstanding next action |
|---|---|---|
| allegro (PL) | **offline** — Saved-page reader in acquisition_browser_remaining.py. Historical route audit: Category transport timeout. | Saved sample 71 representative offers, no fixed-price mode verified. Earlier content timeout; owner Windows 403. Retain offline mapping; investigate supported alert/feed, no alternate network retries. |
| annonce (CZ) | **offline** — Saved-page reader in acquisition_browser_catalogs.py. Historical route audit: robots HTTP 403. | Reuse saved-page reader; investigate supported native alerts/feed or explicitly documented direct route; do not retry previously denied route without new material evidence. |
| aukro-cz (CZ) | **offline** — Saved-page reader in acquisition_browser_remaining.py. Historical route audit: robots HTTP 403. | Reuse saved-page reader; investigate supported native alerts/feed or explicitly documented direct route; do not retry previously denied route without new material evidence. |
| aukro-sk (SK) | **offline** — Saved-page reader in acquisition_browser_remaining.py. Historical route audit: HTTP 403; stage uncertain. | Reuse saved-page reader; investigate supported native alerts/feed or explicitly documented direct route; do not retry previously denied route without new material evidence. |
| sbazar (CZ) | **offline** — Saved-page reader in acquisition_browser_remaining.py. Historical route audit: Previously denied route; no retry absent new permitted evidence. | Saved 46 IDs/46 prices; prior denied route; identify new supported delivery, no speculative retry. |

#### P3-H03 — 5 sources — `dev/hourly-p3-h03`

| Marketplace ID | Current implementation / evidence | Outstanding next action |
|---|---|---|
| andele-mandele (LV) | **offline** — Rendered sample 44 active/price-bearing of 48 catalog cards; 37 featured excluded. | Latest rendered 48 catalog cards, 44 active priced; 4 inactive excluded; 37 featured excluded. Confirm live supported rendered delivery or native alerts; slug hint is not exact title. |
| alio (LT) | **offline** — Saved-page reader in acquisition_browser_catalogs.py. Historical route audit: robots HTTP 403. | Reuse saved-page reader; investigate supported native alerts/feed or explicitly documented direct route; do not retry previously denied route without new material evidence. |
| okidoki (EE) | **offline** — Saved-page reader in acquisition_browser_catalogs.py. Historical route audit: HTTP 403 at category. | Saved reader 50 IDs/49 asks; new saved category capture supplied. Prior content 403; reuse reader and qualify supported delivery. |
| osta-ee (EE) | **offline** — Saved-page reader in acquisition_browser_remaining.py. Historical route audit: robots HTTP 403. | Reuse saved-page reader; investigate supported native alerts/feed or explicitly documented direct route; do not retry previously denied route without new material evidence. |
| soov (EE) | **offline** — Saved-page reader in acquisition_browser_heads.py. Historical route audit: Official user terms prohibit automated access/systematic collection without prior written consent; browser parser remains offline-only.. | Saved reader 48 sale IDs/46 asks; prior official terms restriction; keep offline and assess supported notification delivery. |

#### P3-H04 — 7 sources — `dev/hourly-p3-h04`

| Marketplace ID | Current implementation / evidence | Outstanding next action |
|---|---|---|
| salomon (SI) | **offline** — Saved successor sample 25 IDs/24 asks. | Latest saved 25 IDs/24 asks on Svet24 successor. Verify actual supported successor route, native labels, and repeated delivery. |
| aukcije-hr (HR) | **offline** — Saved-page reader in acquisition_browser_remaining.py. Historical route audit: content HTTP 403. | Reuse saved-page reader; investigate supported native alerts/feed or explicitly documented direct route; do not retry previously denied route without new material evidence. |
| insomnia (GR) | **offline** — Saved-page reader in acquisition_browser_remaining.py. Historical route audit: HTTP 403 content; no retry. | Reuse saved-page reader; investigate supported native alerts/feed or explicitly documented direct route; do not retry previously denied route without new material evidence. |
| bazaraki (CY) | **offline** — Saved-page reader in acquisition_browser_remaining.py. Historical route audit: HTTP 403 robots; no content request. | Reuse saved-page reader; investigate supported native alerts/feed or explicitly documented direct route; do not retry previously denied route without new material evidence. |
| jofogas (HU) | **offline** — Saved-page reader in acquisition_browser_remaining.py. Historical route audit: HTTP 403 at category. | Reuse saved-page reader; investigate supported native alerts/feed or explicitly documented direct route; do not retry previously denied route without new material evidence. |
| vatera (HU) | **offline** — Saved 50 IDs/10 fixed asks. | Latest 50 IDs/10 fixed asks; separate auctions, use verified saved route; investigate actual access approach. |
| publi24 (RO) | **offline** — Saved-page reader in acquisition_browser_catalogs.py. Historical route audit: HTTP 403 at category. | Reuse saved-page reader; investigate supported native alerts/feed or explicitly documented direct route; do not retry previously denied route without new material evidence. |

#### P3-H05 — 3 sources — `dev/hourly-p3-h05`

| Marketplace ID | Current implementation / evidence | Outstanding next action |
|---|---|---|
| quoka (DE) | **offline** — Saved-page reader in acquisition_browser_catalogs.py. Historical route audit: content HTTP 403. | Saved reader 20 IDs/19 asks; current broad electronics capture also supplied. Prior direct content 403; supported delivery and correct computer scope required. |
| shpock (AT) | **offline** — Saved-page reader in acquisition_browser_catalogs.py. Historical route audit: Official Austrian terms prohibit automated extraction and commercial use absent authorization; browser parser remains offline-only.. | Saved reader 3 IDs/2 asks; explicit terms restriction. Verify supported notifications or documented route. |
| milanuncios (ES) | **offline** — Saved-page reader in acquisition_browser_catalogs.py. Historical route audit: Official conditions prohibit automatic access for copying content without prior written consent; native saved-search alerts remain an alternative.. | Saved reader 4 IDs/3 asks; terms restrict automated copying. Native saved-search alert format/delivery qualification. |

### Phase 4 — Implement remaining staging gaps

#### P4-H01 — 3 sources — `dev/hourly-p4-h01`

| Marketplace ID | Current implementation / evidence | Outstanding next action |
|---|---|---|
| leboncoin (FR) | **missing** — Existing roster restriction: restricted_method | Find supported native listing notification/feed or direct route. Obtain one actual listing-bearing sample, map exact card fields and implement reader, then verify repeated hourly delivery; do not bypass historical restriction. |
| tweakers (NL) | **missing** — Existing roster restriction: restricted_method | Find supported native listing notification/feed or direct route. Obtain one actual listing-bearing sample, map exact card fields and implement reader, then verify repeated hourly delivery; do not bypass historical restriction. |
| adverts-ie (IE) | **missing** — Existing roster restriction: restricted_method | Find supported native listing notification/feed or direct route. Obtain one actual listing-bearing sample, map exact card fields and implement reader, then verify repeated hourly delivery; do not bypass historical restriction. |

#### P4-H02 — 4 sources — `dev/hourly-p4-h02`

| Marketplace ID | Current implementation / evidence | Outstanding next action |
|---|---|---|
| kleinanzeigen (DE) | **missing** — Existing roster restriction: restricted_method | Find supported native listing notification/feed or direct route. Obtain one actual listing-bearing sample, map exact card fields and implement reader, then verify repeated hourly delivery; do not bypass historical restriction. |
| markt-de (DE) | **missing** — Published terms explicitly prohibit automated reading/collection without written permission. | Prior explicit automated-access restriction. Find native alerts or supported route; do not retry raw. |
| zoll-auktion (DE) | **missing** — Existing roster restriction: restricted_method | Find official sale/auction alert or supported route, verify actual listing fields; never treat bid as fixed ask. |
| willhaben (AT) | **missing** — Existing roster restriction: restricted_method | Find supported native listing notification/feed or direct route. Obtain one actual listing-bearing sample, map exact card fields and implement reader, then verify repeated hourly delivery; do not bypass historical restriction. |

#### P4-H03 — 2 sources — `dev/hourly-p4-h03`

| Marketplace ID | Current implementation / evidence | Outstanding next action |
|---|---|---|
| skelbiu (LT) | **missing** — Existing roster restriction: restricted_method | Find supported native listing notification/feed or direct route. Obtain one actual listing-bearing sample, map exact card fields and implement reader, then verify repeated hourly delivery; do not bypass historical restriction. |
| hardverapro (HU) | **missing** — Existing roster restriction: restricted_method | Find supported native listing notification/feed or direct route. Obtain one actual listing-bearing sample, map exact card fields and implement reader, then verify repeated hourly delivery; do not bypass historical restriction. |

#### P4-H04 — 3 sources — `dev/hourly-p4-h04`

| Marketplace ID | Current implementation / evidence | Outstanding next action |
|---|---|---|
| car-gr (GR) | **missing** — Published terms section 8 prohibit systematic/automated collection absent prior specific written permission. | Prior explicit section 8 restriction. Find official native alert/approved route and only then map delivered item data. |
| index-oglasi (HR) | **missing** — Existing roster restriction: restricted_method | Find supported native listing notification/feed or direct route. Obtain one actual listing-bearing sample, map exact card fields and implement reader, then verify repeated hourly delivery; do not bypass historical restriction. |
| njuskalo (HR) | **missing** — Existing roster restriction: restricted_method | Find supported native listing notification/feed or direct route. Obtain one actual listing-bearing sample, map exact card fields and implement reader, then verify repeated hourly delivery; do not bypass historical restriction. |

#### P4-H05 — 1 sources — `dev/hourly-p4-h05`

| Marketplace ID | Current implementation / evidence | Outstanding next action |
|---|---|---|
| subito (IT) | **missing** — Existing roster restriction: restricted_method | Find supported native listing notification/feed or direct route. Obtain one actual listing-bearing sample, map exact card fields and implement reader, then verify repeated hourly delivery; do not bypass historical restriction. |

## 5. Agent handoff and acceptance

Each agent returns source-local changes + a HANDOFF.md containing:
1. Package ID, pinned base and exact engine/test commit, affected files and how to reproduce.
2. Actual source status before/after, selected route/channel, category scope, exact input type, observed availability/access failure stage (if any), whether raw head or notification. A notification feed may be delayed or incomplete: qualify it as such.
3. Fixture verification counts and real live receipts separately (UTC timestamp, extracted count, priced count, duration and normalized field checks; no raw HTML or seller personal data in public history).
4. First genuine hourly output and second genuine output about one hour later; repeated and boosted ads are OK, no requirement for newly appearing ID. If source returns zero rows, distinguish verified empty catalog vs shell, challenge, or parser error.
5. Result: `hourly_verified`, `one_head_only`, `offline_reader_only`, `blocked_transport`, or `owner_action_needed`. State exactly what is needed next and who can do it. Source missing from a head is not a sale.
6. Evidence to reproduce any defect and regression tests; no full CI claim without the exact CI run. A source may be declared verified only from real two-poll output, not merely a successful parser.
7. For read-only valuation comparison later, pass normalized observations to the existing measurements contract; unknown price remains unknown and asks do not become valuation inputs.

Coordinator maintains counts by state and source IDs, not inflated platform-family totals. No branch work should change approved economic thresholds or the canonical measurements.

## 6. Excluded and deferred (not work packages)

Forum-based streams skipped (12): bug-hr, computerbase, hardware-fr, hardware-upgrade, hardwareluxx, hinnavaatlus, htcmania, slo-tech, sweclockers, techbbs, toms-hardware-it, zwame.

Previously owner-deferred (3): alo-bg, rakuten-fr, tradera.

Keep these source records historically but do not allocate live work to them. Owner may revisit explicitly.

## 7. Immediate launch instructions

Coordinator first: pin current staging SHA and create only active Phase 1 branches. Send each H01–H06 this plan, package ID and exact base; existing candidate/source-specific research must be reused. Agent launch message:

> You are hourly coverage agent H0N for Gs-PCPUMS, package P1-H0N. Read AGENTS.md, CURRENT-TASK.md, docs/scanners/HOURLY-DISCOVERY.md, docs/scanners/HOURLY-COVERAGE-PLAN.md and data/hourly_coverage_work_packages.json. Use your isolated branch and pinned base. Execute the assigned sources only. Focus exclusively on functional hourly acquisition. Return actual code, fixture verification and honest live-receipt status. If Windows-local action is needed, prepare a concise executable command for the coordinator; do not claim a live result. No historical crawling, new valuation data, new dedup, paid service or mandatory API setup. Preserve existing source/access/integrity restrictions. Coordinator handles shared integration.

Only after the pilot and source-specific evidence, proceed with P2, then P3 and P4 in controlled batches, preserving unresolved priorities. At P5, use Windows Task Scheduler or a single long-running worker only after overlap/access-failure handling and two successful hourly cycles have been verified.
