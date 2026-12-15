# EU newest-first qualification — parallel work packages

Owner deployment 2026-12-15. Frozen roster at engine commit `4ce86910426cb7387b3b8e476df24885d7889be8`, `data/eu_source_roster.json`. A1–A9 independently research assigned sources; A10 is reserved for the coordinating agent, who alone integrates the shared registry and CI. This supersedes historical bulk-baseline work for this assignment. No historical census. No production enablement, purchasing, schedule edits or changes to shared engine files by research agents.

## Required work per source

Investigate actual hardware searches and newest-first ordering together. Prefer one broad components and desktop category each when available; add localized query keywords only to cover gaps. Try representative model searches (e.g. 5800X3D, RTX 4090) and generic hardware/PC terms, not an exhaustive SKU crawl. Record source ID, country, native language and explicit/default currency, tested public category/search URL, exact sorting label, actual URL parameter or feed/UI method if verified, whether order is original publication / renewal / activity / promotion / unknown, stable ID extraction, timestamp availability, pagination/next cursor, minimal card fields and any promoted/sticky listings. Use actual observations and UTC timestamps, distinguish web indexed evidence from direct response. Where permitted, test first page and a second observation or next page only if necessary to establish ordering. Do not equate search result crawl dates with listing dates. No historical traversal. Preserve existing source-specific restrictions and owner deferrals; inspect public help and permitted routes, record actual blocks, do not bypass authentication, CAPTCHA or anti-bot controls. Do not require generic permission audit or manual review of each ad. No personal data, credentials or copied photo archives.

For each source deliver a machine-readable record with: source_id, status (verified_search_sort / partial / blocked / deferred / unavailable), tested_utc, evidence_urls, search_scopes (category, query, URL), newest_method (label, parameter, value, URL, semantics), listing_identity (pattern or field), publication_time (field and semantics), pagination, promoted_behavior, language, currency, sample_count, limitations, suggested_adapter_family. Null means unknown; no guessed endpoints. Separate observed facts from proposed settings. Explicitly report sources with zero usable evidence. A public sort control is not proof of working automated polling.

## Handoff

Read AGENTS.md, CURRENT-TASK.md, docs/ARCHITECTURE.md, docs/MARKET-RESEARCH.md, docs/MILESTONE-RECAP.md and this file at the assigned frozen revision. Work independently on assigned IDs only. Verify destination repository giorgioherma/Gs-PCPUMS-Data is private. Write JSON and concise HANDOFF.md on your own branch dev/eu-newest-a1 through dev/eu-newest-a10, under research/eu-newest/2026-12-15/A1/ through A10/. Create from private main if not present; never modify shared main, other agent branches, production or schedules. Report exact commit, counts, blockers and direct evidence links in chat. Coordinator validates coverage, reconciles platform-family settings, integrates tested configurations, then runs one shared CI. No automated source activation on the strength of research alone.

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
