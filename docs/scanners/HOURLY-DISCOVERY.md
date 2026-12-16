# Hourly buyer-side marketplace discovery

## Owner correction — parser-first, combined test afterward (2026-12-16)

The active construction milestone is marketplace reader implementation only, integrating all available readers before a combined Windows live test. The revised hourly coverage work packages v2 assign 20 priority/missing IDs to P1, 24 remaining saved-page readers to P2, and 32 existing registered readers to P3. Reuse 61 staging readers; finish 15 staging gaps, including isolated Bolha code. Offline fixture checks are appropriate; live scans, per-marketplace hourly waits, scheduler changes and credential setup are deferred to coordinated P4 after parser handoffs. P5 schedules verified eligible connections and connects unchanged measurements read-only. Source-specific future transport actions are retained but inactive. No agent launched by this change; no live tests performed. Revised plan `669e11f4d853de00a42847e1f336ddc5aee966e6`, packages `c0376a18c1551170af0675d227e296bf22359bc1`; exact 76 unique source assignments verified. This replaces any earlier phase ordering requiring individual hourly runs during reader construction.


## Active execution plan

[Phased agent coverage plan](HOURLY-COVERAGE-PLAN.md) and [machine-readable packages](../../data/hourly_coverage_work_packages.json) record the current verified implementation status and outstanding source-local work. No proof of live recurring operation is implied.


Owner clarification — 2026-12-16. This is the current implementation milestone, not a new valuation project or bulk acquisition campaign.

## Scope

- Read the current newest-listing head of each hardware marketplace once per hour, using its ordinary public category/search representation where supported. Prefer simple direct reading; native RSS or saved-search notification delivery are acceptable alternatives. API integration is optional, not a prerequisite or default requirement.
- Include all observed listings in that head, including boosted, repeated, renewed, and older listings. The objective is high discovery coverage, not exact original-post classification. No historical census, pagination sweep, or inter-hour duplicate suppression in this milestone. Same-page identity conflicts remain an integrity check.
- Capture only useful listing fields: direct listing URL, identifier if available, displayed title, price/currency if available, and retrieval time. Unknowns stay unknown. Keep raw source material transient. One head cannot guarantee every listing on a busy marketplace.
- Compare observed listings to our existing measurements/valuation references using their existing read-only contracts, after the scan works. Do not collect additional valuation evidence, change measurements, create new pricing rules, rank inventory, redesign alerts, or build downstream systems in this phase.
- No seller contact, purchasing, bidding, or financial action.

## Implementation and execution

Reuse existing source readers, `acquisition_hourly_scope.py` and `acquisition_hourly_scan.py`. Windows is the intended local runtime, with a 3600-second interval and sequential paced requests. Free Windows Task Scheduler can be used after actual repeated-run verification; no third-party scheduler or paid service is necessary. A source must pass its existing access and data-integrity checks; avoid retries on explicit denials/challenges and do not bypass site protections.

Priority platforms: Bolha, eBay, Vinted, Wallapop, Facebook Marketplace. Existing access barriers and offline-only status remain accurately recorded. Other already implemented marketplace readers can be verified without expanding source scope.

eBay: saved webpage reader and optional Browse API code already exist. Owner prefers no API registration/credentials now. The general eBay user agreement expressly restricts automated service access; the German storefront terms and applicable route must be resolved separately before a raw automatic connection is activated. Native saved-search notifications and manual public head captures remain alternatives; notification delivery is not assumed to be exhaustive or hourly. Reference: https://www.ebay.com/help/policies/member-behaviour-policies/user-agreement?id=4259 ; https://www.ebay.de/help/policies/member-behaviour-policies/user-agreement?id=4259 (reviewed 2026-12-16). Keep the optional API implementation, do not request credentials or treat it as required for the project.

## Definition of success

For each marketplace, show a real current-head input, extracted listing rows with timestamp and explicit price where present, and successful repeated hourly delivery. A dry-run, saved-page test, API credential setup, or existing parser alone is not a successful live connection. If a route fails, state the actual failure and preserve the source as a target; no false success. Zero of five priority families have verified recurring live operation as of the latest audit.

No production scheduling, source activation, or new measurements are implied by this design.
