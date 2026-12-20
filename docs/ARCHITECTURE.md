# PCPUMS — Current development architecture

This document defines the approved development design, not production readiness. Execution state belongs in CURRENT-TASK.md; valuation methodology in MARKET-RESEARCH.md; runtime procedures in OPERATIONS.md; source details in scanner specifications and the coverage ledger. Historical designs and evidence are preserved in [architecture history](ARCHITECTURE-HISTORY.md). Do not execute historical instructions. Latest owner decisions govern conflicts.

## 1. System boundaries and data flow

- Online acquisition → private local snapshot → offline resolver → hardware/condition normalization → read-only valuation comparison → selective review → opportunity alerts.
- Independent market intelligence → reviewed evidence → versioned valuation ledger → read-only opportunity consumer.
- Inventory and build planning are separate from discovery and valuation. Compare component resale, assembly and part-out as alternative uses of capital.
- Acquisition never depends on recognition, condition, currency conversion, novelty filtering, valuation or ranking.
- Reuse shared interfaces and source readers; replace implementations only when verified simpler or more reliable. No competing retrieval frameworks.

## 2. Online acquisition and snapshot contract

- Owner-selected framework: Crawlee for Python; lightweight HTTP/HTML/embedded structured data first, supported browser rendering where necessary, permitted RSS/API alternatives. Standalone Playwright only where justified.
- Independent marketplace workers target hourly newest-listing responses in parallel, with per-origin pacing and bounded requests. No historical inventory census, uncontrolled traversal or speculative retries.
- Target new-listing coverage, tolerate overlapping, renewed and promoted listings. Use verified newest-first boundaries or publication evidence where available; do not claim complete coverage from a single page. First version may use bounded heads; measure gaps before expanding.
- Preserve all relevant delivered listing fields and native listing payloads, including identity, URL, title, description, specs, condition, availability, timestamps, location, price/currency and image references. Missing fields remain unknown. No indiscriminate detail-page traversal or image downloads.
- Record requested, displayed and independently verified geography separately. Missing optional geography must not prevent successful delivery; confirmed mismatch, denial or challenge remains a safeguard.
- Store latest successful snapshot privately/local per route, with retrieval UTC, source URL, content type, digest and outcome. Replace atomically; preserve previous valid snapshot on failure and distinguish stale from fresh. No credentials, unrelated account/session data or unnecessary seller personal information.
- Respect source terms, access controls, privacy, pacing and backoff. Stop on explicit denial/challenge; preserve coverage gaps. Buyer-side commercial purpose is not authorization to bypass restrictions.
- Source qualification, roster, routes and field locations belong in scanner specifications and data/marketplace-coverage-ledger.json. Reader existence, successful capture, live retrieval and recurring qualification are distinct.

## 3. Offline resolver

- Replay snapshots without marketplace requests. Reuse source-local readers and common canonical source IDs, opaque native identifiers and reviewed aliases.
- Extract and normalize fields; preserve original values, conflicts, missing fields, provenance and actual observation time. Resolve geography offline where possible.
- Use dated cached FX rates; never substitute unsupported conversions or move evaluation cutoffs to fit rates.
- Identify hardware using shared catalog (data/hardware_catalog.json) and recognition.py. Preserve suffixes, VRAM, variants, quantity, inclusion and condition uncertainty. Generic PC/bundle titles remain reviewable.
- Recognize overlapping/new observations locally where useful; duplicates must not block acquisition. Do not equate first seen with original publication. Failed/partial scopes cannot advance qualified checkpoints.
- Lean first-pass screening uses readily available identity, condition and price against existing references. Selective additional permitted detail retrieval only for promising or materially ambiguous candidates.
- Keep auction bids, alternative configurations and nonfixed amounts distinct from fixed asks. No inferred working condition or exact inclusion from a title alone.

## 4. Two independent scanner workflows

### A. Market Intelligence Scanner (valuation producer)

Own independent ordinary market samples, sale evidence, lifecycle review and versioned valuation publication. Keep opportunity-selected observations separate from representative research. Prefer SI, then HR comparator, then independent EU markets. Preserve exact cohort, country, evidence basis, counts, cutoff and uncertainty. Only Scanner A publishes reviewed valuation references; retain last valid revision on failure.

### B. Opportunity Scanner (valuation consumer)

Consume a pinned verified valuation revision read-only. Search broadly across European acquisition markets and compare independent feasible resale destinations. Use existing recognition, economics and risk logic; never admit a candidate's own ask or aliases into its reference. Preserve uncertain leads for review, source links, observation age and material revision. No live-availability guarantee or automatic financial action.

### Shared contract

Use common evidence, identity, cost and risk interfaces; separate selection purpose, run identity and output ownership. Existing offline modules include scanners.py, lifecycle.py, evidence.py, resale.py, tracking.py, discovery.py, risk.py, exits.py and partout.py. Verify pinned digest, recomputed references and cutoff. One workflow's failure must not corrupt the other's last valid output.

## 5. Valuation and screening interfaces

- Existing HWIndex aggregate is a separate provisional screening input, not Slovenian realized price. Retain provider date, DE/EUR scope, shipping basis, source digest, sample counts and statistics; prefer 30-day median, label historical fallback.
- Owner-approved HWIndex current 30-day Q1 is inclusive standalone discovery ceiling; missing Q1 remains reviewable with independent references. Q1 is not a calibrated selling-time or profit threshold. Whole PCs/bundles use separate component/subtotal screening.
- Preserve independent local and foreign references, paid evidence, sold-associated asks, provisional approximate-sale projections and active asks. Never pool countries or evidence bases; missing evidence is unknown, not zero.
- Two valuation classes: factory sealed only = New; reviewed working used/open-box/refurbished = Used. Retain raw condition and warranty/packaging evidence. Faulty, untested and unresolved excluded from normal price classes, not erased from discovery evidence.
- Exact CPU/GPU model and suffix, GPU VRAM, DDR generation and RAM capacity are material. Supporting PSU wattage and other group estimates may be provisional only with dated reviewed evidence; no invented defaults or fixed haircuts.
- Market methodology, admission rules, liquidity and uncertainty belong in MARKET-RESEARCH.md and Scanner A specification. No automatic financial threshold or valuation rebuild authorized by acquisition work.

## 6. Economic and risk boundaries

- One acquisition, independent alternative exits: standalone resale, assembly and part-out (including whole-system resale where feasible). Compare destination-specific receipts and full landed/resale costs, capital, timing and risk.
- Inventory/build planning checks compatibility, power, cooling, balance and incremental cash flows. Do not double-count parts, kits, historical cost or alternative routes. Unknown material inputs block confirmed net estimates.
- Risk indicators are evidence-backed warnings, not fraud verdicts or automatic price penalties. Missing checks remain incomplete; absence of observed sales alone is neutral.
- Preserve actual transaction outcomes, losses, returns and unsold inventory for later calibration. No purchasing, bidding, contacting sellers, listing publication or financial commitments without owner approval.

## 7. Storage, publication and deployment

- Local acquisition snapshots are separate from the private reviewed market ledger, opportunity history and durable evidence archive. Public engine repository contains methods, code and safe fixtures only.
- Existing private ledger and hybrid Drive contracts remain valid for existing production workflows; do not assume the new local scanner is deployed or replace production storage without verified integration.
- Preserve source evidence, dated references, original observation age and approved rolling retention. Guard publication against stale leases, invalid manifests, unreviewed regressions and failed replay; retain last valid output.
- Existing operational modules include market_ledger.py, discovery_bridge.py and operational_run.py. Their historical production queue procedures belong in OPERATIONS.md, not the new acquisition path.
- Verify transport, field preservation, offline replay, recognition, reference comparison, failure isolation and end-to-end integration before promotion. Source coverage and recurring operation require actual evidence.
- main remains production baseline until marketplace integration is complete, verified and owner-authorized. No schedule or production activation from documentation changes.

## 8. References and status

- [Current task](../CURRENT-TASK.md) — execution state and next actions.
- [Market research](MARKET-RESEARCH.md) — valuation and evidence methodology.
- [Operations](OPERATIONS.md) — runtime and publication.
- [Scanner A](scanners/MARKET-INTELLIGENCE.md), [Scanner B](scanners/OPPORTUNITY.md), [source roster](scanners/SOURCE-ROSTER.md).
- [Detailed legacy contracts](AGENT-DETAILED-CONTRACT.md) and [architecture history](ARCHITECTURE-HISTORY.md) — targeted migration/reference only. Preserve compatible safeguards; superseded execution and acquisition designs are not active.
- Current design is approved direction, not a claim that every component or marketplace is implemented. Exact branch/code qualification remains in execution records.
