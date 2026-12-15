# EU newest-first qualification — parallel work packages

Owner deployment 2026-12-15. Frozen roster at engine commit `4ce86910426cb7387b3b8e476df24885d7889be8`, `data/eu_source_roster.json`. A1–A9 independently research assigned sources; A10 is reserved for the coordinating agent, who alone integrates the shared registry and CI. This supersedes historical bulk-baseline work for this assignment. No historical census. No production enablement, purchasing, schedule edits or changes to shared engine files by research agents.

## Final lean research contract — owner simplification (2026-12-15)

This replaces the previous expanded A–E research checklist. We need page structure, not inventory data. For each assigned source, inspect the smallest useful set of permitted public pages and return a reusable scanner configuration. Prefer broad components and desktop scopes rather than a query per model. Keep existing source-specific restrictions and deferrals; no bypass of authentication, CAPTCHA or anti-bot controls.

| Required | Return |
|---|---|
| Search | Actual hardware category/search URLs, query/category parameters, broad scope coverage and any gaps |
| Newest | Working sort setting or feed, whether it means publication, renewal/activity or mixed; promoted/pinned behavior if visible |
| Identity | Listing card/container selector, stable listing ID and canonical URL extraction |
| Card fields | Exact selectors or structured field paths for original title, native price/currency, timestamp and category/condition/location if visible |
| Pagination | Next-page link/parameter/cursor, end marker if exposed; use recent IDs with overlap, not numeric ID chronology |
| Local normalization | Language, useful generic hardware/desktop and condition keywords, currency and decimal/thousands format; note ambiguous or non-fixed prices |
| Detail | URL pattern and available description/specification, condition, availability, shipping, photo-link and basic seller/payment-risk field mappings |
| Access | Actual public representation (HTML, permitted structured data/feed/API), observed restrictions or block, legitimate empty-result marker if visible |
| Proof | Evidence URL, observation UTC, channel, small parser check if possible, unresolved fields and next smallest decisive test |

One source profile per assigned ID, including blocked or unavailable sources. Suggested JSON keys: `source_id`, `status`, `tested_utc`, `evidence_urls`, `search_scopes`, `newest_method`, `listing_identity`, `card_mapping`, `publication_time`, `promoted_behavior`, `pagination`, `language`, `currency`, `keywords`, `price_format`, `detail_mapping`, `representation`, `access_constraints`, `limitations`, `suggested_adapter_family`. Null means unknown. Status: verified_search_sort / partial / blocked / deferred / unavailable. Distinguish observed mappings from proposed settings and direct responses from indexed evidence. A public sort control alone does not establish operational polling.

### Practical scope

Inspect one useful category or search head and one representative detail page if accessible; add another search or page only when needed to establish coverage or pagination. A few rows suffice to test extraction. No requirement to wait an hour or run actual recurring scans. A small permitted redacted/synthetic fixture is useful but not mandatory. Preserve original text and native price; shared engine handles recognition, FX, deduplication, checkpointing, fraud scoring and alerts. No separate source-specific valuation or fraud engine.

If an obvious supported RSS/API/native alert or public price-change signal appears, note it briefly in the same profile. No dedicated investigation of caching headers, cache variants, alert latency, seller histories, cross-platform identity matching, lifecycle tracking, detailed rate-limit benchmarks, exhaustive failure-state matrices, schema versioning, or individual hardware keywords. No historical census, bulk data collection, photo downloads, account creation, credentials or personal data. No generic permission audit; respect actual restrictions and record blocked routes. Stop when enough structure is known, or when the access limitation is established. Coordinator performs common integration, tests and actual repeat-poll verification later.

## Handoff

Read AGENTS.md, CURRENT-TASK.md, docs/ARCHITECTURE.md, docs/MARKET-RESEARCH.md, docs/MILESTONE-RECAP.md and the latest work-package instructions on the staging branch (use the frozen roster for assignments). Work independently on assigned IDs only. Verify destination repository giorgioherma/Gs-PCPUMS-Data is private. Write JSON and concise HANDOFF.md on your own branch dev/eu-newest-a1 through dev/eu-newest-a10, under research/eu-newest/2026-12-15/A1/ through A10/. Create from private main if not present; never modify shared main, other agent branches, production or schedules. Report exact commit, counts, blockers and direct evidence links in chat. Coordinator validates coverage, reconciles platform-family settings, integrates tested configurations, then runs one shared CI. No automated source activation on the strength of research alone.

## Assignments
- **A1 (9):** bolha, salomon, slo-tech, njuskalo, bug-hr, index-oglasi, oglasnik, aukcije-hr, maltapark.
- **A2 (9):** kleinanzeigen, quoka, markt-de, hood, zoll-auktion, hardwareluxx, computerbase, willhaben, shpock.
- **A3 (9):** bazos-cz, bazos-sk, aukro-cz, aukro-sk, sbazar, annonce, hyperinzerce, bazar-sk, hardverapro.
- **A4 (9):** olx-pl, olx-ro, olx-bg, olx-pt, allegro, allegro-lokalnie, lento, sprzedajemy, bazar-bg.
- **A5 (9):** wallapop-es, wallapop-it, wallapop-pt, milanuncios, htcmania, custojusto, zwame, bakeca, subito.
- **A6 (9):** leboncoin, hardware-fr, rakuten-fr, paruvendu, 2dehands, 2ememain, vavato, marktplaats, tweakers.
- **A7 (9):** blocket, tradera, sweclockers, dba, guloggratis, tori, huuto, techbbs, adverts-ie.
- **A8 (9):** osta-ee, okidoki, hinnavaatlus, soov, ss-com, andele-mandele, skelbiu, alio, bazar-lu.
- **A9 (9):** lajumate, okazii, publi24, insomnia, vendora, car-gr, ebay, vinted, facebook-marketplace.
- **A10 (10):** bazaraki, hardwarehalle, jofogas, vatera, alo-bg, hardware-upgrade, toms-hardware-it, donedeal, luxmaart, olux.
