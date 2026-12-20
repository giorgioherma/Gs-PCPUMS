# Scanner A — Market Intelligence

## Mission
Produce independent reviewed resale references and market trends, not bargain-selected samples or deal alerts. Follow [market methodology](../MARKET-RESEARCH.md), [architecture](../ARCHITECTURE.md) and [operations](../OPERATIONS.md). Read only relevant sections.

## Workflow
1. Pin run ID, UTC cutoff/window, source profile and last valid ledger. Record coverage and failures.
2. Prioritize explicit sold evidence and independently selected ordinary comparables (cheap through expensive), SI first, HR comparator, independent EU destinations. Preserve selection proof and denominators; opportunity leads cannot silently enter ordinary samples.
3. Revisit unresolved/active items oldest-attempt first within permitted scope. Record actual source chronology, disposition, price revisions, origin and evidence; apply shared risk checks. Admit only reviewed exact cohorts or qualified supporting groups.
4. Use recognition.py and data/hardware_catalog.json for candidate identification, not automatic admission. Record GPU chip/VRAM/board, CPU suffix/socket, RAM generation/capacity/brand/kit, PSU model/wattage, cooler type/mount, motherboard socket/chipset/form factor and complete-PC configuration.
5. Apply current two-class condition and separate paid/provisional/active price methodology. Preserve raw condition and unknowns. Review conflicts and risk flags without automatic price penalties.
6. Generate reproducible scanner-market-v1 snapshot and report, verify against prior valid ledger, stage reviewed inputs and publish only through authorized operational procedure.

## Existing interfaces
- scanners.py market, lifecycle.py, evidence.py, resale.py, tracking.py, risk.py; sale_tracking reports outcomes independently of price admission.
- supporting_annotations: item, sku, observed_utc, specification, proof. Reference membership gates prices. supporting_group admits reviewed standalone group-only events with specification, condition, basis and proof; sku=null in supporting_group_rows. Valid active asks or verified in-window payments only; reject duplicate, conflict, failed refresh, terminal ask, bundle and missing required attributes.
- sold_associated.rows/series/gaps: reviewed sold_unknown exact MATCH, selection and marker proof; displayed historical ask requires sold_displayed_ask_eur/proof. Paired pre-marker ask requires same source/ID and reviewed source_observed_utc/source_time_proof. Never relabel legacy asks.
- resale_reporting: paid, pre-marker ask, sold-page ask, active ask; unique_sold_proxy_items avoids double counting overlapping series.
- approximate_sales.references/rows/predictions/gaps: separate provisional estimates with evidence, weights, dates and contradictions. Apply methodology admission rules; no calibrated probability.
- condition_price_view.build/compare: two-class sale table and same-series changes.
- market_ledger and operational_run.prepare_market: explicit reviewed input, named source hashes, previous manifest; frozen reviewed_b2 only for original replay. Current private ledger/current/markets/{snapshot.json,manifest.json,README.md}.

## Outputs and acceptance
- Reviewed observations, aliases, selection/admission proof, ordinary rows, references, coverage, gaps, followups, archive revision and digest.
- Six-category ledger, exact GPU/CPU detail, whole-PC cohorts, independent country references, separate evidence distributions, trends and forecasts per methodology. Refresh permitted reference evidence weekly; report twice weekly under existing operations contract.
- Verify no duplicate payment, cross-country pooling, future observation, unreviewed reference loss or stale data presented as fresh. Preserve last valid output on failure.
- Source qualification: [SOURCE-TRIAL.md](SOURCE-TRIAL.md); current coverage: [SOURCE-ROSTER.md](SOURCE-ROSTER.md).
- [Historical specification](MARKET-INTELLIGENCE-HISTORY.md) retains detailed prior receipts and compatible safeguards; obsolete assignments and superseded condition rules are inactive. No production activation implied.
