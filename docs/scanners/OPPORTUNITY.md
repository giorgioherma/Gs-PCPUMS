# Scanner B — Opportunity Detection

## Mission
Find undervalued European hardware for sustainable risk-adjusted net profit, capital efficiency and turnover. Consume HWIndex and existing reviewed references read-only; compare SI and independent feasible EU exits. Follow [architecture](../ARCHITECTURE.md), [market methodology](../MARKET-RESEARCH.md) and [operations](../OPERATIONS.md).

Independent market intelligence is retired. No separate sale tracking, valuation construction or market reports.

## Discovery and screening
- Hourly bounded newest-listing acquisition, no initial historical census. Preserve complete relevant delivered payloads; resolve offline. Overlap, promoted and renewed listings acceptable; first seen is not publication. No mandatory online deduplication or valuation gate.
- Prioritize Bolha, eBay, Vinted, Wallapop and Facebook Marketplace; use roster and coverage ledger for other sources. Include components, bundles, generic/misspelled desktops, multilingual queries and other eligible hardware.
- Independent complete-desktop flagship watch: RTX 3090 Ti, GTX 1080 Ti, RTX 2080 Ti, RTX 3090, RTX 4090, RTX 5090. Standalone GPU ads do not qualify for that watch. Preserve ambiguous credible clues.
- Pin verified valuation revision/digest and actual cutoff; use current HWIndex Q1 inclusive standalone screen under methodology, separate whole-PC/bundle screening. Missing reference or uncertain identity stays reviewable.
- Resolve native IDs, aliases, material revisions, price basis, included/optional parts, condition, origin and availability offline. No title-only inclusion claim. Selective permitted detail review only where useful. Exclude wanted/inactive/comparison-only offers from actionable output with reasons.
- Qualified checkpoint advancement requires source-specific evidence; partial/failed scopes preserve last successful boundary. Numeric IDs opaque; no guessed IDs. Bounded head coverage is not complete delta coverage.

## Economic review
- Group alternatives under one acquisition: component resale, whole-PC resale, dismantling, assembly with inventory. Compare independent destination receipts, all costs, capital, timing and risk; no double counting or unsupported compatibility.
- Exclude acquisition and aliases from its own references. Prefer matched paid evidence, separate provisional approximate_sales context and conditional provisional_net_eur; proxy-only evidence cannot reject a lead. Unknown material costs/access/inclusion leave confirmed net and ROI unknown.
- Partial component subtotal may justify review, not full receipts. No fabricated value for unknown parts, mixed-country allocation or liquidation timing. Apply shared risk.py checks per route, distinguish missing checks and actual warnings.
- Preserve plausible uncertain leads and independent foreign positive routes. No invented minimum return, quotas, risk weights or financial action. Recheck availability before owner action.

## Existing interfaces and outputs
- scanners.py opportunity, discovery.py, recognition.py, triage.py, exits.py, partout.py, risk.py; discovery_index.py maintains scoped checkpoints and pending work where used.
- Verify private ledger/current/markets bundle via market_ledger.verify_bundle and scanners.verify. Use discovery_bridge.run/apply with revision-bound inputs; see ../DISCOVERY-BRIDGE-HANDOFF.md. Existing operational_run.prepare_scan and production queue contract remain separate from new local acquisition.
- Owner record: direct URL, native/canonical ID, country, exact hardware/condition/inclusion, original/current ask, observation times, availability caveat, evidence and uncertainties; each route's pinned reference, counts/dates, costs, gross spread, conditional net/ROI/time and risk.
- Status: supported positive spread, exploratory, uncertain/manual review or unavailable/excluded with reason. Keep interesting_listing_ids and approximate_listing_ids distinct; no automatic purchase clearance.
- deal_history.py: compare reviewed comparable historical asks, unique peers, prior low/date/source and own price change; no whole-market record claim. Keep paid-reference percentage separate, never use partial subtotal as full reference.
- Preserve actual notification history, suppress identical material/availability alerts, retain pending and failed work. File privately through authorized operations; no automatic seller contact, bidding, purchase or listing.
- [Historical specification](OPPORTUNITY-HISTORY.md) preserves prior receipts and compatible safeguards. Historical bulk-baseline/median-gate directives are superseded by current snapshot-first and HWIndex policy. Production readiness requires verified integration.
