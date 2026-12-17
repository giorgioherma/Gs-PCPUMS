# European hourly marketplace coverage — parser-first execution plan

## Active remaining-work audit — 2026-12-16

See [current remaining-work inventory](HOURLY-REMAINING-WORK.md) for the authoritative counts and source-by-source next steps. Dry preflight reconfirmed 75 targets, 62 assembled readers, 13 missing, 32 registered candidates, 25 transport-pending and 18 method-held. Round 5 archive inspected: ten promising category captures awaiting parser implementation, Tweakers captured retail Pricewatch instead of classifieds. Owner evidence still needed for Tweakers, Skelbiu, Facebook (Prague pilot), and a real Bolha replay. Owner Windows already has parsel; cloud-only dependency error does not require owner installation. Earlier 76-source counts and capture requests below are historical. No live test or schedule performed.


## Owner scope update — 2026-12-16

Zoll-Auktion is owner-deferred for hourly acquisition (no capture, parser, transport or test work); preserve its historical research. Active roster: 75 marketplace IDs, 62 assembled readers (32 registered, 30 saved-page), 13 missing readers, 18 method-held (including missing readers), 25 transport-pending, zero verified recurring jobs. The earlier 76-source snapshots below are historical. The owner supplied Round 5.zip: 11 category captures, all matching remaining missing-reader source IDs; received, not yet validated for extraction. Keep the archive private. Facebook is one source with 109 candidate city scopes across the 27 EU states, Prague pilot first; [city coverage plan](FACEBOOK-CITY-COVERAGE.md). No live city transport, scheduling, or new qualification is claimed.


## Combined qualification preparation — 2026-12-16

P4 coordinator tooling prepared: [combined Windows qualification](HOURLY-QUALIFICATION.md). All 76 source statuses are reported; 32 registered candidates reconstruct successfully. Run the bounded two-cycle test on Windows; unresolved capture and transport inputs remain pending. No new live evidence yet.


## Current parser integration checkpoint — 2026-12-16

Implementation checkpoint: [HOURLY-INTEGRATION-STATUS.md](HOURLY-INTEGRATION-STATUS.md). The baseline table below is historical; current assembly is 62/76 (32 registered, 30 offline, 14 missing), with 0 verified recurring jobs. Use the checkpoint for outstanding reader evidence and continue the parser-first sequence.


## Supersession rule — current parser-first operation (owner direction, 2026-12-16)

The project has materially shifted to marketplace-only hourly acquisition. Earlier directions, assignments, unfinished work, branch handoffs and baseline/valuation/lifecycle plans are historical reference, not outstanding obligations. The current governing task is the parser-first coverage plan and its v2 source packages: reuse useful existing readers/evidence, implement missing source-local readers, and defer all combined live testing until assembly. Do not finish legacy tasks merely because their checklists or old instructions remain incomplete. No historical crawling, original-post age gates, inter-hour deduplication, new valuation research, inventory/ranking/alert redesign, mandatory API registration, or production scheduling in the parser construction stage. Preserve permanent safety, access, data-integrity and evidence rules; reuse only compatible old work. In case of conflict, follow this owner clarification and the current coverage plan, not old execution sections. Stop and report a genuine current-task dependency only if necessary; do not expand work to close old milestones.


Owner update 2026-12-16: **implement the marketplace readers first, then test all assembled connections together.** This supersedes the earlier sequence that required two individual live hourly cycles before the other parsers were built.

Audited engine baseline: `9e91e041a8faa7aef09e9c9151e96ae17546f785`. Source-to-agent assignments and deferred transport actions are in [hourly_coverage_work_packages.json](../../data/hourly_coverage_work_packages.json). Read AGENTS.md, CURRENT-TASK.md and [HOURLY-DISCOVERY.md](HOURLY-DISCOVERY.md) first.

## 1. Coverage baseline

| State | Count | Meaning |
|---|---:|---|
| Registered head reader | 32 | Reader exists in dispatcher; skip reimplementation. Not verified recurring. |
| Saved-page reader only | 29 | Field extraction implemented offline, may need normalizer alignment. |
| No reader integrated into staging | 15 | Bolha has separate prepared branch; 14 other staging gaps. |
| Total target | 76 | 61 existing staging readers, 15 staging gaps. |
| Verified recurring | 0 | Separate from parser construction status. |
| Forums excluded | 12 | Historical records retained. |
| Owner-deferred | 3 | No work assigned. |

## 2. Revised phases

| Phase | Work | Source units |
|---|---|---:|
| 1 — Build priority and missing readers | All 15 staging gaps, plus eBay, Vinted and three Wallapop locales with existing readers. Reuse Bolha branch. | 20 |
| 2 — Finish offline readers | Review and align remaining saved-page readers; no redundant implementation. | 24 |
| 3 — Assemble existing registered readers | Reuse existing code, verify fixture compatibility and consolidate all reader outputs in the shared dispatcher/worker. | 32 |
| 4 — Combined live test | Coordinator runs the integrated connection set from Windows and collects actual first and later hourly results; fix only observed problems and retest. | 76 target IDs |
| 5 — Schedule | Run the eligible combined scanner hourly; use existing measurement comparison read-only. Track outstanding connections separately. | Eligible targets |

Phases 1–3 are **construction only**. Build/verify against existing saved HTML or minimal synthetic fixtures. Do not start individual live marketplace scans, wait a separate hour per marketplace, install schedules, request API credentials, or do unrelated market work. Offline parser regression is not the live system test. If a necessary real capture is missing, batch all exact category capture requests through Agent 1; owner may provide a normal loaded page. No bypass or automated live retries. Missing evidence is a blocker for that reader, not a reason to block unrelated readers. Integrate the available set and explicitly list still-blocked inputs for Phase 4.

Prioritize five platform families (seven IDs: Bolha, eBay, Vinted, Wallapop ES/IT/PT, Facebook Marketplace) in P1. H01–H05 own source-local modules; H06 assists offline fixture and normalized schema verification and does not conduct live pilots. Agent 1 is integration coordinator and owns shared dispatcher, runner, registry, and combined test. Branches `dev/hourly-pN-hNN` are planned assignments from coordinator-pinned staging base, not yet created/activated. Reuse older researched branches/source fixtures, avoid full legacy baseline crawlers.

## 3. Reader handoff and completion

A reader is ready for assembly when:
- Its scoped native listing card/item link is extracted from a genuine saved page or notification sample.
- Title or explicit title hint, URL/ID, displayed ask/currency if available, retrieval time supplied by the worker, and unknown fields follow the common contract. Auction bids remain distinct from fixed asking prices.
- Existing reader is reused with source-local regression tests; preserve within-head identity integrity. No requirement to prove original publication date, filter out boosted ads or eliminate repeats across hours.
- Fixture observations and identity evidence remain separate from any live availability claim. No raw HTML, personal data or credentials in public Git.
- HANDOFF.md includes source, exact base/commit, extraction fields and fixture counts, tests, current reader readiness, missing captures if any, and proposed connection route to validate later. Do not count test fixtures as live connection proof.

When all available parser handoffs are integrated, run one combined Windows test (sequential, paced per origin) using the existing worker. Treat direct access blocks, empty shells, native alert/feed alternatives and parser errors separately. Pause challenged or denied routes; no circumvention. Preserve successful results if an unrelated source fails. Keep eBay API as **explicit optional fallback** only, not a dependency or required credentials setup. Check real normalized observations, repeat after an hour, then schedule verified connections. Existing measurements stay unchanged. No historical crawling, new valuation inputs, downstream deduplication, purchasing, or ranking.

## 4. Source-specific parser tasks

Later transport procedures are retained in the JSON file as `later_transport_action` for combined validation. Historical route limitations remain unchanged. Current source evidence is not a new scan.

### Phase 1 — Missing readers and priority marketplaces

#### P1-H01 — 4 sources — `dev/hourly-p1-h01`

| Marketplace ID | Existing implementation / evidence | Reader work now |
|---|---|---|
| bolha (SI) | **missing** — Isolated branch has 24-card AMD sample reader and disabled runner; not in staging dispatch. | Port and verify the source-specific parser from staging/bolha-acquisition and its already reviewed 24-card AMD category sample; reuse known exact selectors, adapt the head-only normalized output. Do not copy the baseline crawler. |
| njuskalo (HR) | **missing** — Existing roster restriction: restricted_method | Inspect prior research/branches for njuskalo. Reuse any available reader or real saved listing sample; if none exists, identify exact category and request one normal listing-bearing capture through coordinator. Implement source-local parser offline, test exact title/link/ask and missing/ambiguous fields. No source requests or scheduling in this stage. |
| index-oglasi (HR) | **missing** — Existing roster restriction: restricted_method | Inspect prior research/branches for index-oglasi. Reuse any available reader or real saved listing sample; if none exists, identify exact category and request one normal listing-bearing capture through coordinator. Implement source-local parser offline, test exact title/link/ask and missing/ambiguous fields. No source requests or scheduling in this stage. |
| hardverapro (HU) | **missing** — Existing roster restriction: restricted_method | Inspect prior research/branches for hardverapro. Reuse any available reader or real saved listing sample; if none exists, identify exact category and request one normal listing-bearing capture through coordinator. Implement source-local parser offline, test exact title/link/ask and missing/ambiguous fields. No source requests or scheduling in this stage. |

#### P1-H02 — 5 sources — `dev/hourly-p1-h02`

| Marketplace ID | Existing implementation / evidence | Reader work now |
|---|---|---|
| ebay (EU) | **offline** — Offline 33 identities / unverified fixed purchase mode; optional Browse API implemented but owner does not want setup. | Reuse existing 33-ID eBay browser reader; verify native item link/title, observed price field and distinction from bids or unverified fixed mode. No API credentials, authentication or live fetch. |
| kleinanzeigen (DE) | **missing** — Existing roster restriction: restricted_method | Inspect prior research/branches for kleinanzeigen. Reuse any available reader or real saved listing sample; if none exists, identify exact category and request one normal listing-bearing capture through coordinator. Implement source-local parser offline, test exact title/link/ask and missing/ambiguous fields. No source requests or scheduling in this stage. |
| markt-de (DE) | **missing** — Published terms explicitly prohibit automated reading/collection without written permission. | Inspect prior research/branches for markt-de. Reuse any available reader or real saved listing sample; if none exists, identify exact category and request one normal listing-bearing capture through coordinator. Implement source-local parser offline, test exact title/link/ask and missing/ambiguous fields. No source requests or scheduling in this stage. |
| willhaben (AT) | **missing** — Existing roster restriction: restricted_method | Inspect prior research/branches for willhaben. Reuse any available reader or real saved listing sample; if none exists, identify exact category and request one normal listing-bearing capture through coordinator. Implement source-local parser offline, test exact title/link/ask and missing/ambiguous fields. No source requests or scheduling in this stage. |

#### P1-H03 — 4 sources — `dev/hourly-p1-h03`

| Marketplace ID | Existing implementation / evidence | Reader work now |
|---|---|---|
| vinted (EU) | **offline** — 96 saved catalog IDs/prices; no recurring intake. | Reuse the existing saved Vinted catalog reader (96 IDs/prices); check relevant desktop/parts scope and sample coverage, title/link/price binding, and missing fields. No live transport work. |
| adverts-ie (IE) | **missing** — Existing roster restriction: restricted_method | Inspect prior research/branches for adverts-ie. Reuse any available reader or real saved listing sample; if none exists, identify exact category and request one normal listing-bearing capture through coordinator. Implement source-local parser offline, test exact title/link/ask and missing/ambiguous fields. No source requests or scheduling in this stage. |
| tweakers (NL) | **missing** — Existing roster restriction: restricted_method | Inspect prior research/branches for tweakers. Reuse any available reader or real saved listing sample; if none exists, identify exact category and request one normal listing-bearing capture through coordinator. Implement source-local parser offline, test exact title/link/ask and missing/ambiguous fields. No source requests or scheduling in this stage. |
| leboncoin (FR) | **missing** — Existing roster restriction: restricted_method | Inspect prior research/branches for leboncoin. Reuse any available reader or real saved listing sample; if none exists, identify exact category and request one normal listing-bearing capture through coordinator. Implement source-local parser offline, test exact title/link/ask and missing/ambiguous fields. No source requests or scheduling in this stage. |

#### P1-H04 — 4 sources — `dev/hourly-p1-h04`

| Marketplace ID | Existing implementation / evidence | Reader work now |
|---|---|---|
| wallapop-es (ES) | **offline** — 80 saved IDs/asks; new closest-sort raw shell has 20 placeholders; previous robots 403. | Reuse 80-ID saved reader and new owner capture. New closest-sort HTML contains placeholders only: if necessary request the loaded newest-result DOM in the later consolidated capture batch. No need to rework existing reader merely for chronology. |
| wallapop-it (IT) | **offline** — 80 saved IDs/asks; previous robots 403. | Reuse the shared Wallapop reader and verified 80-ID saved Italian cards; test locale-specific title, link and price formatting. |
| wallapop-pt (PT) | **offline** — 80 saved IDs/77 asks; previous robots 403. | Reuse the shared Wallapop reader and saved 80-ID Portuguese cards, including 3 unknown prices; verify price formatting and missing values. |
| subito (IT) | **missing** — Existing roster restriction: restricted_method | Inspect prior research/branches for subito. Reuse any available reader or real saved listing sample; if none exists, identify exact category and request one normal listing-bearing capture through coordinator. Implement source-local parser offline, test exact title/link/ask and missing/ambiguous fields. No source requests or scheduling in this stage. |

#### P1-H05 — 3 sources — `dev/hourly-p1-h05`

| Marketplace ID | Existing implementation / evidence | Reader work now |
|---|---|---|
| facebook-marketplace (EU) | **missing** — Existing roster restriction: access_denied | No staging parser. Obtain a listing-bearing normal public Marketplace page or owner-provided rendered capture, or a genuine native notification sample if public input is not available. Implement exact listing card ID/link/title/visible ask extraction offline; do not infer missing data. |
| car-gr (GR) | **missing** — Published terms section 8 prohibit systematic/automated collection absent prior specific written permission. | Inspect prior research/branches for car-gr. Reuse any available reader or real saved listing sample; if none exists, identify exact category and request one normal listing-bearing capture through coordinator. Implement source-local parser offline, test exact title/link/ask and missing/ambiguous fields. No source requests or scheduling in this stage. |
| skelbiu (LT) | **missing** — Existing roster restriction: restricted_method | Inspect prior research/branches for skelbiu. Reuse any available reader or real saved listing sample; if none exists, identify exact category and request one normal listing-bearing capture through coordinator. Implement source-local parser offline, test exact title/link/ask and missing/ambiguous fields. No source requests or scheduling in this stage. |

### Phase 2 — Complete saved-page readers

#### P2-H01 — 4 sources — `dev/hourly-p2-h01`

| Marketplace ID | Existing implementation / evidence | Reader work now |
|---|---|---|
| bakeca (IT) | **offline** — Saved 25 IDs/25 asks; native ID verified. | Reuse the existing bakeca saved-page reader; run fixture regression and available owner sample, verify bounded native card extraction, price/currency and unknown fields. Align output with the common reader contract only if necessary. No new transport or live test. |
| luxmaart (LU) | **offline** — Rendered 30 identities/30 asks; URL-only. | Reuse the existing luxmaart saved-page reader; run fixture regression and available owner sample, verify bounded native card extraction, price/currency and unknown fields. Align output with the common reader contract only if necessary. No new transport or live test. |
| bazar-lu (LU) | **offline** — Saved-page reader in acquisition_browser_heads.py. Historical route audit: two strict UTF-8 decode failures, not denial. | Reuse the existing bazar-lu saved-page reader; run fixture regression and available owner sample, verify bounded native card extraction, price/currency and unknown fields. Align output with the common reader contract only if necessary. No new transport or live test. |
| maltapark (MT) | **offline** — Saved-page reader in acquisition_browser_heads.py. Historical route audit: robots validation ValueError, no content request. | Reuse the existing maltapark saved-page reader; run fixture regression and available owner sample, verify bounded native card extraction, price/currency and unknown fields. Align output with the common reader contract only if necessary. No new transport or live test. |

#### P2-H02 — 5 sources — `dev/hourly-p2-h02`

| Marketplace ID | Existing implementation / evidence | Reader work now |
|---|---|---|
| allegro (PL) | **offline** — Saved-page reader in acquisition_browser_remaining.py. Historical route audit: Category transport timeout. | Reuse the existing allegro saved-page reader; run fixture regression and available owner sample, verify bounded native card extraction, price/currency and unknown fields. Align output with the common reader contract only if necessary. No new transport or live test. |
| annonce (CZ) | **offline** — Saved-page reader in acquisition_browser_catalogs.py. Historical route audit: robots HTTP 403. | Reuse the existing annonce saved-page reader; run fixture regression and available owner sample, verify bounded native card extraction, price/currency and unknown fields. Align output with the common reader contract only if necessary. No new transport or live test. |
| aukro-cz (CZ) | **offline** — Saved-page reader in acquisition_browser_remaining.py. Historical route audit: robots HTTP 403. | Reuse the existing aukro-cz saved-page reader; run fixture regression and available owner sample, verify bounded native card extraction, price/currency and unknown fields. Align output with the common reader contract only if necessary. No new transport or live test. |
| aukro-sk (SK) | **offline** — Saved-page reader in acquisition_browser_remaining.py. Historical route audit: HTTP 403; stage uncertain. | Reuse the existing aukro-sk saved-page reader; run fixture regression and available owner sample, verify bounded native card extraction, price/currency and unknown fields. Align output with the common reader contract only if necessary. No new transport or live test. |
| sbazar (CZ) | **offline** — Saved-page reader in acquisition_browser_remaining.py. Historical route audit: Previously denied route; no retry absent new permitted evidence. | Reuse the existing sbazar saved-page reader; run fixture regression and available owner sample, verify bounded native card extraction, price/currency and unknown fields. Align output with the common reader contract only if necessary. No new transport or live test. |

#### P2-H03 — 5 sources — `dev/hourly-p2-h03`

| Marketplace ID | Existing implementation / evidence | Reader work now |
|---|---|---|
| andele-mandele (LV) | **offline** — Rendered sample 44 active/price-bearing of 48 catalog cards; 37 featured excluded. | Reuse the existing andele-mandele saved-page reader; run fixture regression and available owner sample, verify bounded native card extraction, price/currency and unknown fields. Align output with the common reader contract only if necessary. No new transport or live test. |
| alio (LT) | **offline** — Saved-page reader in acquisition_browser_catalogs.py. Historical route audit: robots HTTP 403. | Reuse the existing alio saved-page reader; run fixture regression and available owner sample, verify bounded native card extraction, price/currency and unknown fields. Align output with the common reader contract only if necessary. No new transport or live test. |
| okidoki (EE) | **offline** — Saved-page reader in acquisition_browser_catalogs.py. Historical route audit: HTTP 403 at category. | Reuse the existing okidoki saved-page reader; run fixture regression and available owner sample, verify bounded native card extraction, price/currency and unknown fields. Align output with the common reader contract only if necessary. No new transport or live test. |
| osta-ee (EE) | **offline** — Saved-page reader in acquisition_browser_remaining.py. Historical route audit: robots HTTP 403. | Reuse the existing osta-ee saved-page reader; run fixture regression and available owner sample, verify bounded native card extraction, price/currency and unknown fields. Align output with the common reader contract only if necessary. No new transport or live test. |
| soov (EE) | **offline** — Saved-page reader in acquisition_browser_heads.py. Historical route audit: Official user terms prohibit automated access/systematic collection without prior written consent; browser parser remains offline-only.. | Reuse the existing soov saved-page reader; run fixture regression and available owner sample, verify bounded native card extraction, price/currency and unknown fields. Align output with the common reader contract only if necessary. No new transport or live test. |

#### P2-H04 — 7 sources — `dev/hourly-p2-h04`

| Marketplace ID | Existing implementation / evidence | Reader work now |
|---|---|---|
| salomon (SI) | **offline** — Saved successor sample 25 IDs/24 asks. | Reuse the existing salomon saved-page reader; run fixture regression and available owner sample, verify bounded native card extraction, price/currency and unknown fields. Align output with the common reader contract only if necessary. No new transport or live test. |
| aukcije-hr (HR) | **offline** — Saved-page reader in acquisition_browser_remaining.py. Historical route audit: content HTTP 403. | Reuse the existing aukcije-hr saved-page reader; run fixture regression and available owner sample, verify bounded native card extraction, price/currency and unknown fields. Align output with the common reader contract only if necessary. No new transport or live test. |
| insomnia (GR) | **offline** — Saved-page reader in acquisition_browser_remaining.py. Historical route audit: HTTP 403 content; no retry. | Reuse the existing insomnia saved-page reader; run fixture regression and available owner sample, verify bounded native card extraction, price/currency and unknown fields. Align output with the common reader contract only if necessary. No new transport or live test. |
| bazaraki (CY) | **offline** — Saved-page reader in acquisition_browser_remaining.py. Historical route audit: HTTP 403 robots; no content request. | Reuse the existing bazaraki saved-page reader; run fixture regression and available owner sample, verify bounded native card extraction, price/currency and unknown fields. Align output with the common reader contract only if necessary. No new transport or live test. |
| jofogas (HU) | **offline** — Saved-page reader in acquisition_browser_remaining.py. Historical route audit: HTTP 403 at category. | Reuse the existing jofogas saved-page reader; run fixture regression and available owner sample, verify bounded native card extraction, price/currency and unknown fields. Align output with the common reader contract only if necessary. No new transport or live test. |
| vatera (HU) | **offline** — Saved 50 IDs/10 fixed asks. | Reuse the existing vatera saved-page reader; run fixture regression and available owner sample, verify bounded native card extraction, price/currency and unknown fields. Align output with the common reader contract only if necessary. No new transport or live test. |
| publi24 (RO) | **offline** — Saved-page reader in acquisition_browser_catalogs.py. Historical route audit: HTTP 403 at category. | Reuse the existing publi24 saved-page reader; run fixture regression and available owner sample, verify bounded native card extraction, price/currency and unknown fields. Align output with the common reader contract only if necessary. No new transport or live test. |

#### P2-H05 — 3 sources — `dev/hourly-p2-h05`

| Marketplace ID | Existing implementation / evidence | Reader work now |
|---|---|---|
| quoka (DE) | **offline** — Saved-page reader in acquisition_browser_catalogs.py. Historical route audit: content HTTP 403. | Reuse the existing quoka saved-page reader; run fixture regression and available owner sample, verify bounded native card extraction, price/currency and unknown fields. Align output with the common reader contract only if necessary. No new transport or live test. |
| shpock (AT) | **offline** — Saved-page reader in acquisition_browser_catalogs.py. Historical route audit: Official Austrian terms prohibit automated extraction and commercial use absent authorization; browser parser remains offline-only.. | Reuse the existing shpock saved-page reader; run fixture regression and available owner sample, verify bounded native card extraction, price/currency and unknown fields. Align output with the common reader contract only if necessary. No new transport or live test. |
| milanuncios (ES) | **offline** — Saved-page reader in acquisition_browser_catalogs.py. Historical route audit: Official conditions prohibit automatic access for copying content without prior written consent; native saved-search alerts remain an alternative.. | Reuse the existing milanuncios saved-page reader; run fixture regression and available owner sample, verify bounded native card extraction, price/currency and unknown fields. Align output with the common reader contract only if necessary. No new transport or live test. |

### Phase 3 — Reuse registered readers

#### P3-H01 — 6 sources — `dev/hourly-p3-h01`

| Marketplace ID | Existing implementation / evidence | Reader work now |
|---|---|---|
| 2dehands (BE) | **registered** — Pinned baseline partial evidence; not newly verified | Reuse registered 2dehands head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |
| 2ememain (BE) | **registered** — Pinned baseline partial evidence; not newly verified | Reuse registered 2ememain head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |
| marktplaats (NL) | **registered** — Pinned baseline partial evidence; not newly verified | Reuse registered marktplaats head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |
| vavato (BE) | **registered** — 24 lot IDs; bids excluded | Reuse registered vavato head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |
| olux (LU) | **registered** — 19 IDs/prices, responsive duplicates; visibility unresolved | Reuse registered olux head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |
| paruvendu (FR) | **registered** — 27/30 cards, 26 priced | Reuse registered paruvendu head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |

#### P3-H02 — 6 sources — `dev/hourly-p3-h02`

| Marketplace ID | Existing implementation / evidence | Reader work now |
|---|---|---|
| allegro-lokalnie (PL) | **registered** — 60 URL-only IDs/47 asks; detail UUID persistence unknown | Reuse registered allegro-lokalnie head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |
| hyperinzerce (CZ) | **registered** — 20 IDs/17 prices | Reuse registered hyperinzerce head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |
| lento (PL) | **registered** — 35 IDs, 34 PLN prices; city namespace/desktop redirect unresolved | Reuse registered lento head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |
| olx-pl (PL) | **registered** — Pinned baseline partial evidence; not newly verified | Reuse registered olx-pl head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |
| sprzedajemy (PL) | **registered** — 30/30 priced IDs | Reuse registered sprzedajemy head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |
| bazar-sk (SK) | **registered** — Registered local diagnostic, 32 component + 32 desktop saved IDs; repeat local transport unverified. | Reuse registered bazar-sk head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |

#### P3-H03 — 5 sources — `dev/hourly-p3-h03`

| Marketplace ID | Existing implementation / evidence | Reader work now |
|---|---|---|
| blocket (SE) | **registered** — 52 IDs/51 corroborated prices with unapplied patch | Reuse registered blocket head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |
| dba (DK) | **registered** — 53/53 corroborated with unapplied patch | Reuse registered dba head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |
| guloggratis (DK) | **registered** — 59 IDs/30 prices | Reuse registered guloggratis head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |
| huuto (FI) | **registered** — 24 IDs, no verified prices | Reuse registered huuto head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |
| tori (FI) | **registered** — 52/52 corroborated with unapplied patch | Reuse registered tori head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |

#### P3-H04 — 7 sources — `dev/hourly-p3-h04`

| Marketplace ID | Existing implementation / evidence | Reader work now |
|---|---|---|
| oglasnik (HR) | **registered** — 100 hidden SSR prices suppressed; B01 hidden descendants fix, stale-price reconciliation pending | Reuse registered oglasnik head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |
| bazar-bg (BG) | **registered** — Pinned baseline partial evidence; not newly verified | Reuse registered bazar-bg head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |
| olx-bg (BG) | **registered** — Pinned baseline partial evidence; not newly verified | Reuse registered olx-bg head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |
| lajumate (RO) | **registered** — 32/32 IDs/prices; visible/hydrated agreement, 4 premium, actual chronological repeat unqualified | Reuse registered lajumate head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |
| okazii (RO) | **registered** — 36/37 ordinary cards, no fixed asks admitted; carousel excluded, fixed/auction mapping unresolved | Reuse registered okazii head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |
| olx-ro (RO) | **registered** — Pinned baseline partial evidence; not newly verified | Reuse registered olx-ro head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |
| vendora (GR) | **registered** — 36 IDs/20 corroborated prices; 16 unpriced, boost and ordering unqualified | Reuse registered vendora head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |

#### P3-H05 — 5 sources — `dev/hourly-p3-h05`

| Marketplace ID | Existing implementation / evidence | Reader work now |
|---|---|---|
| custojusto (PT) | **registered** — 40/40 prices agree | Reuse registered custojusto head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |
| donedeal (IE) | **registered** — 32 unique IDs, 33/33 price comparisons | Reuse registered donedeal head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |
| hardwarehalle (AT) | **registered** — Registered local diagnostic; latest saved Firefox sample 60/60 price-bound; not live qualified. | Reuse registered hardwarehalle head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |
| hood (DE) | **registered** — 40/47 IDs; sale type unverified, price withheld | Reuse registered hood head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |
| olx-pt (PT) | **registered** — 52 IDs/51 prices; actual newest sort selected, repeat unqualified | Reuse registered olx-pt head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |

#### P3-H06 — 3 sources — `dev/hourly-p3-h06`

| Marketplace ID | Existing implementation / evidence | Reader work now |
|---|---|---|
| ss-com (LV) | **registered** — Owner Windows 32→38 head check; simplified recurring worker unverified. | Reuse registered ss-com head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |
| bazos-cz (CZ) | **registered** — Pinned baseline partial evidence; not newly verified | Reuse registered bazos-cz head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |
| bazos-sk (SK) | **registered** — Pinned baseline partial evidence; not newly verified | Reuse registered bazos-sk head reader. Confirm existing extraction fixtures and common output; fix only demonstrated reader defects, not transport, chronological classification or downstream logic. No live request or hourly test. |

## 5. Exclusions

Forums skipped (12): bug-hr, computerbase, hardware-fr, hardware-upgrade, hardwareluxx, hinnavaatlus, htcmania, slo-tech, sweclockers, techbbs, toms-hardware-it, zwame.

Previously owner-deferred (3): alo-bg, rakuten-fr, tradera.

## 6. Agent launch instruction

> You are hourly marketplace reader agent H0N for Gs-PCPUMS, package P1-H0N. Read AGENTS.md, CURRENT-TASK.md, docs/scanners/HOURLY-DISCOVERY.md, docs/scanners/HOURLY-COVERAGE-PLAN.md and data/hourly_coverage_work_packages.json. Use the pinned isolated branch and assigned sources. Reuse prior parsers and saved evidence, implement missing source-local readers and verify offline fixtures. Return exact commits, tests, reader status, and a concise list of missing owner captures if needed. No live marketplace scans, hourly-run tests, scheduling, credentials setup, or new valuation work now. The coordinator will integrate and test all assembled connectors together on Windows later.

Phase 2 and 3 agent work may run in parallel with missing-reader construction when dependencies permit. Phase 4 is the single coordinated live validation stage. Do not wait between readers to test network behavior during construction.

## Single-pass update 2026-12-17
All 75 readers have a common input path, including the 43 owner-snapshot readers. This is separate from network access: 32 existing registered head candidates, one strict one-shot Bazar.lu candidate, 42 remaining unavailable for automatic scanning. Use `run_scan_test.py` for the full 91-ID test receipt; supply a local capture manifest if available. A capture receipt is never a successful live connection. No denied route is retried, no schedule is enabled.

## Expanded route inventory
75/75 active sources have configured routes; 56 default one-shot diagnostic candidates, 19 method/access gated. The unattempted sources' route URLs and reasons appear in the full 91-source report. Neither a route mapping nor a mocked read is live qualification. The 24 strict candidates pause after one attempt and are not enabled for unattended recurring use.
