# Scanner A — Market Intelligence
Status: operating specification v1; marketplace assignments pending source-by-source trials.

## Mission and boundaries
Establish current achievable resale values, supply, observed sales and uncertainty for individual hardware and complete PCs. Prioritize Slovenian evidence, research Croatia as the preferred approximation, then collect independent evidence in other EU markets. A country preference applies to estimating Slovenian resale, not to the attractiveness of an independent foreign exit. Collect ordinary and expensive as well as inexpensive items. Never optimize sample selection for bargain discovery. Do not send deal alerts or authorize transactions.

Read AGENTS.md, CURRENT-TASK.md, docs/ARCHITECTURE.md, docs/MARKET-RESEARCH.md, docs/MILESTONE-RECAP.md, and the private ledger/retention contracts. Reuse scanners.py market, lifecycle.py, evidence.py, resale.py, tracking.py and risk.py. Source-specific permissions, query depth, collection interval and marketplace assignment are to be established by the source trials, not presumed here.

## Hardware coverage
Priority: GPU and CPU at model and variant detail; RAM, PSU, coolers and motherboards; whole PCs tracked as separate configuration cohorts. Other parts remain eligible. Distinguish GPU chip/VRAM/board, CPU model/suffix/socket, RAM type/capacity/module count/speed/timings, PSU exact model/wattage/form factor, cooler model/type/mount, motherboard exact model/socket/chipset/form factor/memory support. Record condition, warranty term and transfer, box, receipt, accessories, seller type and item-only versus delivered price basis. Group-level platform statistics are contextual, not exact-SKU prices. Keep faulty, incomplete, new and used cohorts separate; unknown remains unknown.

## Run procedure
1. Freeze UTC cutoff, collection window, run ID and source-profile version. Read last valid ledger, baseline, unresolved follow-up queue and relevant prior observations. Record source coverage and failed attempts.
2. Collect prospectively selected ordinary comparable listings within declared search/category scope independently of price attractiveness. Preserve eligible expensive and cheap items and exclusions. Select before known outcome. Separately search for documented completed transactions; targeted sales can inform price evidence but not ordinary-sample supply or realization rates.
3. Review each unique source ID/direct URL, physical item, origin and configuration; inspect description, specs and permitted images where useful. Resolve cross-posts and relists only with reviewed evidence. Track first sighting, posting date if available, last successful check, actual observations and price changes. Opportunity-selected listings may supply follow-up evidence but must not silently enter the ordinary sample.
4. Revisit unresolved and active items in oldest-attempt order within permitted coverage. Explicitly classify current active, reported sold without amount, verified sale, expired, withdrawn, unresolved, failed retrieval or disputed/review required. Mark outcomes internally; never alter marketplace listings. A disappearance, expired ad, checkout price or sold marker cannot establish payment. Preserve reported sold without amount, historical last ask and unresolved outcomes independently. A verified payment without reliable sale date remains historical evidence, not an in-window dated price statistic.
5. Apply documented risk indicators to comparisons as well as deals. Preserve pending, rejected and disputed records with reasons. Require reviewed cohort and admission proof before exact valuation. A low price alone does not establish fraud or justify deleting evidence. Record source/date/basis, cache age, seller class and collection restrictions; no personal identifiers, copied images or proof documents.
6. Reconcile and calculate using exact cohort, country, observation window and price basis. Separate ordinary sample activity, targeted verified-price research, checked asks, seller-reported sales, verified payments, third-party platform aggregates and new retail. Preserve counts and quartiles, median and range, original ask vs actual paid where paired, prior and frozen baseline deltas, elapsed listing/sale time if supported. A singleton is provisional. No inference of market-wide demand from convenience samples.
7. For SI approximation, use matched SI paid evidence first, HR when absent, then other EU proxy; show HR alongside thin SI and independent country values regardless of local evidence. Preserve reference_relevance 0–6 as ordinal SI relevance only. No numerical discount or calibrated accuracy assumed. If no qualifying paid evidence, report ask-only or contextual estimate separately, not a confirmed achievable price. No-sales alone is neutral. Many comparable listings with no observed sales under adequate follow-up, especially persistent stock or reductions, is a warning for manual interpretation.
8. Produce the content-addressed machine-readable valuation snapshot, source-linked current ledger and dated research output. Preserve prior valid snapshot on failure; no future observations, stale values presented as fresh, or silently changed cohorts/baselines. Record gaps and required follow-up. Respect rolling retention: preserve protected evidence, compact redundant observations only after verified replay; no unapproved deletion.
9. Deliver twice-weekly report according to the existing reporting contract when integration is enabled: material changes, category coverage, local versus independent EU resale, supply/sales warnings, retail context, material news with dates and contrary evidence, frozen forecasts due/resolved/missed/unresolved, limitations and next research targets. Keep broad archive separate from concise ledger. Do not repeat static full tables.

## Required outputs
- Reviewed observations and selection records: run ID, source profile, canonical item/alias, source/date, purpose (market_sample, sale_research, followup), selected time, proof, reviewed admission, exact cohort and status; missing/failed access explicitly logged.
- Per-cohort market view: geography, scope, window, verified paid count and distribution, reported sold count, observed active count/ask distribution, expired/withdrawn/unresolved, observed price cuts and duration if supported, evidence IDs, relevance, coverage and gaps. Separate platform and retail context.
- Dated immutable valuation handoff: scanner-market-v1, cutoff, start, archive revision, coverage, aliases, normalized rows, ordinary rows, references, gaps, followups and content digest. Use the existing offline CLI; stage before publication.
- Human-facing ledger: six priority categories, detailed GPU/CPU, independent country references, baseline and previous comparisons, dated last usable reference. Full source and history filed privately under existing layout. Automated refresh and atomic publication not yet implemented.
- Report summary and evidence links. No invented price, availability, supply, demand, precision, probability or future result.

## Completion checks
Separate selected sale research from ordinary counts; duplicate observations/payment/alias count once; stale/failed retrievals do not establish active prices or sales; missing cohorts and unknown paid amounts remain gaps; exact revisions reproducible; last valid reference retained; coverage measured per source; source permissions reviewed. Verify private storage before filing. No new schedule changes during development. Marketplace-specific scope is assigned only after the trials defined in SOURCE-TRIAL.md.


## Shared fraud-risk checks (required in the workflow)

Use risk.py v1 to record reviewed evidence for pricing anomalies, unrelated photo reuse, copied descriptions, stock photos, photo/specification mismatch, seller history, contradictory pickup availability, pressure and payment-route warnings. Record completed versus missing checks; no warning without a concrete evidence reference. Review the risk_summary, especially flagged_valuation_items, before publishing market values. Investigate suspect evidence and apply reviewed admission when the underlying identity or price is invalid or disputed; points alone do not reject evidence. A reported sale must still have independent payment proof to enter verified prices. Retain risk and outcome history privately, with no personal data. Source-specific automated recognition remains subject to actual capabilities and permission tests.


## Required resale presentation

Publish a Slovenian market field (SI evidence with HR comparator alongside, separate sale counts and price ranges) and an independent EU resale field by destination. Keep verified payments, asks and unknown sale amounts separate. Report observed ranges and quartiles, plus reviewed price/time estimates for quick, typical and patient sales where justified. Rough time ranges may be judgment-based with a stated basis, not guaranteed. Missing duration remains unknown. Do not pool SI and HR or transfer timings automatically. Use optional resale_estimates in the market CLI and its validated resale_reporting output; actual forecast accuracy awaits source trials and realized outcomes.


## Condition and bundle evidence

Keep new sealed, new open-box, working used, refurbished and faulty cohorts separate. Untested or unknown condition stays outside exact working valuation until reviewed. Packaging, receipt and warranty remain independent attributes. Never derive a component payment from a bundle or PC total; bundle lifecycle records are retained but are not individual price references. Use reviewed condition evidence, not lexical clues alone. Validate source-specific claims, photos and price semantics during marketplace trials.


Consult [SOURCE-ROSTER.md](SOURCE-ROSTER.md) for owner-selected targets. Slovenia: Bolha, Vinted, Facebook Marketplace. Collect SI-origin evidence only into SI series; preserve foreign Vinted evidence separately. Verify actual outcome/price and permitted follow-up before relying on any source.


The [expanded regional roster](SOURCE-ROSTER.md) prioritizes SI and HR price evidence and eBay sold-price capability trials. Other EU sources provide independent destination context according to verified capabilities. Current bids, archived ads and expired listings are not verified payments. Preserve country, currency, conversion basis and origin; no geographic pooling or unauthorized repeat access.


## Supporting specification-group references (planned)

Alongside exact CPU/GPU and other exact-model references, research separate RAM capacity/DDR groups and PSU wattage/quality groups, with additional supporting categories as evidence permits. Keep country, condition, group definition, paid vs ask, count, average/range, dates and price basis explicit. Do not infer missing specifications or pool materially different conditions or known incompatible types. Publish provisional group context separately from exact cohorts for Scanner B manual-review estimates. No guessed generic prices or promotion of grouped evidence to exact SKU. Implementation and real data collection pending.


RAM grouping must distinguish DDR4 from DDR5 even at identical capacity; other generations separate. Unknown generation cannot populate either series. Compute and refresh all provisional prices from dated reviewed observations only, keeping paid and ask context separate. Never publish predetermined prices, assumed generation premiums or unsupported per-GB values.


Use shared recognition.py and data/hardware_catalog.json to support reviewed evidence import. Keep catalog candidates and technical attributes distinct from confirmed exact-cohort evidence, including unresolved VRAM, mobile variants, condition and quantity. Source-family catalog provenance is not sale evidence. Specification-group price generation from independently reviewed observations (DDR4 and DDR5 disjoint) remains the next implementation; no catalog price values or automatic admission.


Supporting groups v1 implemented via optional supporting_annotations on the market input: item, sku, observed_utc, specification, proof. Reference membership gates all prices. RAM generation/capacity with optional brand, module_count, form_factor; PSU wattage and optional quality; case/cooler optional type. Country/condition/basis/paid-versus-ask medians and ranges with evidence IDs and dates. Broad strata are mixed observations, not equal quality. Unknown generation and wattage not priced. Real annotations and data collection still pending; group-only admission not implemented.


Group-only admission is supported for reviewed standalone component events without match: supporting_group with specification, condition, basis and review proof. The same selection/lifecycle/condition/origin/risk gates apply; only valid active asks or verified in-window payments. Publish separate supporting_group_rows (sku=null) and reproducible supporting references, never fabricated exact identities or exact-cohort activity. Reject duplicate identity, failed refresh, conflict, terminal ask, bundle and missing required attributes. Current evidence pilot is research-only pending permitted dated admission.


Refresh permitted market-reference sources weekly; validate before replacing the current revision. Twice-weekly report delivery is independent: report the actual reference/evidence dates and incremental observations distinctly. Failed/partial refresh must not silently replace last usable data or restamp old observations. Track source cache/revalidation evidence and coverage; no claim of fresh data from unknown-age cached pages.

## Sale outcome summary

Use sale_tracking to report observed outcomes independent of price admission, grouped by purpose, origin and kind. Preserve marker evidence/observation time, latest disposition, failures, historical ask in source archive and verified paid amount/date/proof where known. Reserved/pending, expiry, deletion and failed retrieval do not prove a sale; an explicit sold heading is reported status only. Keep targeted sale-marker research apart from ordinary sample outcomes and report historical markers separately from latest states. Follow ordinary cohort during permitted weekly market research refresh; include actual evidence dates in twice-weekly editions. No new schedule, fixed threshold or automatic price/demand inference.

## Sale-first research order

Sale-first research priority: within a matched geography/condition/cohort, verified paid outcomes are the strongest price evidence; explicit sold markers with traceable last asking price are the strongest non-payment price proxy, and sold markers without price are direct reported-disposition evidence. Prefer these over ordinary active asks for qualitative valuation judgment and research effort. Distinguish source-reported sale from verified settlement; sold-associated asks remain historical asks, not actual paid amounts or guaranteed realizable prices. Pending/reserved is weaker; expiry/disappearance/failure is inconclusive. Keep independently selected unsold listings and coverage denominators for liquidity analysis. No inferred negotiation discount, numerical weights, pooled country series, or automatic deal gate.
Lead report with verified payments and separately labelled sold-associated asks and marker counts; then active asks, reductions and unresolved coverage. Prioritize permitted sold-source research and ordinary cohort outcome follow-up. No numerical weighting or automated price promotion.

## Sold-associated ask output v1

Read sold_associated.rows, series and gaps in the offline market snapshot. For explicitly reviewed sold_unknown records with exact MATCH, selection admission and marker proof, use sold_displayed_ask_eur plus sold_displayed_ask_proof for the displayed historical ask. A separately paired pre-marker ask requires same source/ID and reviewed source_observed_utc/source_time_proof on last active and first marker; ambiguous or stale chronology is a gap. Do not relabel legacy snapshot asks as reviewed. Separate both series by country/cohort, never add their n as distinct sales. Flagged proxy items are listed in risk_summary; no automatic score penalty. Keep verified payments, active asks and ordinary activity unchanged. Current output supports qualitative research; actual ledger publication and reviewed proxy-based scenario evaluation remain pending.

Use the verified v2 resale_reporting country/cohort projection in the human-facing report: paid, pre-marker last ask, separately displayed sold-page ask, then active ask. Proxy-only cohorts remain visible; report unique_sold_proxy_items without adding series counts. Read sold_associated.rows/gaps for evidence and unresolved admission; label marker observation dates and historical asks explicitly. Never substitute proxy amounts for actual settlement, verified paid medians, or calibrated estimates. External publication still requires actual archive replay and guarded read-back.
