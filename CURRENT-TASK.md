# M1 · Slovenian resale evidence

Question — which exact new and used products sell in Slovenia, at what realized price and how often?

## Listing lifecycle and Croatian reference pilot

- Use the reviewed append-only lifecycle sidecars in the private evidence archive. Run the offline replay before valuation, verify source IDs and follow-up ordering, and retain unresolved or conflicting records outside paid-price exports. Initial historical backfill is a limited convenience sample, not new stock or a live scan.
- At each scheduled scan record newly observed items and oldest pending rechecks within permitted coverage. Record failed retrievals separately; verify retry idempotence, private write/read-back, cross-post linkage and recovery after missing data. Compare follow-up queue output with the archived evidence. No automated marketplace access or payment verification.
- Research Croatia after Slovenia as the preferred regional resale comparison. Start with Njuškalo and Bug.hr public classifieds. Record actual payment evidence, local asks, sold markers without amounts, origin, exact cohorts and coverage separately. Validate terms and closed-price visibility before integrating a source.
- Use matched Croatian payments (HR_proxy) before other EU payments where a matched SI payment is absent. A singleton SI observation is provisional; show Croatian context alongside it without blending or replacing local evidence. No calibrated sufficiency threshold yet. Report reference_relevance v1 separately from evidence_score; verify all seven levels and compare forecast errors by origin before calibrating numerical accuracy. Test relative errors against later Slovenian payments using frozen cohorts and dates; compare HR with each existing EU proxy. Do not infer Slovenian sale speed from foreign data.
- Verify first scheduled lifecycle filing and fallback reporting in Operations & Scheduler separately. Existing alerts, financial thresholds and schedule cadence remain unchanged.

## Risk observation pilot

Check the first scheduled [risk records](docs/ARCHITECTURE.md#risk-observation-v1) against source terms and the offline calculation. Compare pickup and shipping separately. Audit duplicate warnings, missing evidence and outcomes during the four-week review. Keep alert decisions unchanged.

## Whole PC discovery

Run the [part-out comparison](docs/ARCHITECTURE.md#whole-pc-part-out-screen) alongside the flagship watch. Review underpriced complete systems across all GPU families. Track coverage, rejected matches and false positives against later component sales, including unsold parts. Verify the first scheduled filing independently of offline tests.

## Component values before deal scoring

Include [price evidence levels](docs/ARCHITECTURE.md#price-evidence-levels) in both editions. Verify the first reports against the underlying item IDs. Audit singletons, missing payments and EU fallback frequency. Keep the existing paid benchmarks and deal alert policy unchanged.

Build current references by exact SKU across PC parts before activating deal scores. Run local searches first. Keep a coverage log even for empty results. Extend the initial marketplace reference to Croatia first, then additional EU origins, new stock and missing categories including cases and fans. Verify transaction origin, documentation and condition before admission. Test out-of-sample errors by origin and condition against later Slovenian sales. Keep foreign prices out of domestic selling-time estimates.

## Local evidence pilot

1. Establish an offline ledger and test it against a small source audit. Preserve ambiguous listings for review.
2. Next, check permissible repeat access and closed-sale visibility separately for Slo-Tech and Bolha. Revisit the four source URLs. Append observations only with evidence. Check relists and alternative configurations manually. Record failed retrievals separately.
3. Predefine parallel cohorts for standalone cards and complete PCs. Pilot RX 9070 XT and RTX 5070 Ti against RTX 3070 and RX 6700 XT as separate model groups. These are exploratory choices. Expand coverage as evidence permits. Match condition, warranty, seller type and observation window. For PCs also match platform and supporting parts.
4. Record all eligible entries over identical windows, including stale, withdrawn and unsold units. Track unique new offers, competing stock, reductions, explicit sales, unknown exits and buyer requests separately. Compare seller concentration and cross-posts. Preserve publication and transaction dates independently of observation times.
5. Test the premium shortage hypothesis using lower available supply alongside sustained verified sales relative to exposure and stronger realized pricing versus comparable alternatives. Thin supply with stale stock or heavy reductions weakens the case. Repeat by source and with ambiguous exits treated as unknown. Report uncertainty and selection bias.
6. Before issuing valuations, document comparable selection, evidence coverage, holding-time censoring and error on later independently verified outcomes. Withhold estimates where unsupported. Before ranking, verify landed costs, inventory and each strategy separately.

No capital, risk or profit limits have been set.

## Recurring research pilot

The initial audit and rechecks are in the private archive linked from docs/MARKET-RESEARCH.md. Run the [twice-weekly evidence pilot](docs/MARKET-RESEARCH.md#twice-weekly-evidence-pilot) before scoring. Verify Thursday 17 December 2026 and Monday 21 December 2026 delivery and private read-back, cross-date deduplication and recovery after a failed write. Review the first four UTC weeks on 11 January 2027, flagging partial initial coverage. Direct marketplace polling remains unimplemented.

1. Establish repeatable discovery per source. Verify rights, freshness and coverage before automating. Retain intraday observations with UTC timestamps and derive daily snapshots in Europe/Ljubljana. Include ordinary, unsold and rejected listings alongside potential deals. Use a permitted manual sample when necessary and label gaps.
2. Keep the original test fixture fixed. Implement separate historical snapshots and test expiration despite checkout text, conflicting brand fields, relists, retrieval failures and stale caches. Test that forecasts never enter fact aggregates.
3. Produce a provisional Thursday comparison of like Monday–Wednesday UTC windows and a Monday facts report covering the previous complete Monday–Sunday window. Compare to the prior equivalent week. Split components, PCs, retailer and private offers. Show unknown seller type separately. Do not infer demand from disappearance.
4. Separately test a forecast for the following week's median advertised price of the exact Gigabyte RX 9070 XT Gaming OC 16 GB variant on Bolha, used, private sellers only. Use one last observed eligible ask per reviewed item within each week. Freeze the cohort rules before issuance. Missing comparable coverage or an empty outcome window leaves the target unresolved. This tests asking-price forecasts only.
5. Review matured forecasts monthly using the index in docs/ARCHITECTURE.md. Keep the premium shortage hypothesis open pending independent demand and realized-price evidence.

## Geographic comparison pilot

Hypothesis H1 — sourcing used hardware in other EU countries can repeatedly improve risk-adjusted net returns on Slovenian resale relative to domestic sourcing.

1. Continue Slovenian resale research. In parallel survey source access, delivery terms and evidence quality in other EU countries. Start with Italy and Austria for pickup comparisons and Germany for shipping comparisons. These are exploratory choices, with no ranking or country exclusions.
2. Use the same observation window and exact Gigabyte RX 9070 XT Gaming OC 16 GB used private-sale cohort as the SI pilot. Separate pickup, verified delivery to Slovenia, unavailable delivery and unknown terms. Include actual travel costs for pickup. Record rejected and unmatched offers with reasons.
3. For each origin report how many reviewed offers are comparable, obtainable and cheaper delivered than the matched domestic alternative. Report missing costs separately. Keep confirmed purchases distinct from quoted costs.
4. Test Slovenian resale economics independently for component resale, assembly and dismantling using appropriate matched inputs for each. A card alone cannot validate a dismantling strategy. Compare net proceeds, capital committed, time to cash and losses across repeated windows. Report cases where local sourcing wins or neither route is viable. Missing resale evidence leaves profitability unresolved.

## Paired resale pilot

- For the existing RX 9070 XT cohort, identify comparable standalone cards and separately priced, fixed-configuration working PCs. Document missing inventory and build costs. Withhold estimates where comparable sales or timing data are absent.
- Produce a comparison of the part, feasible builds and the separate-sale portfolio using the architecture's common-horizon measures. Show missing inputs, evidence dates and forecast uncertainty per metric.
- Test fixture in EUR, illustrative only. A part nets 50 profit and other owned parts net 70 combined. A PC netting 150 adds 30 over separate sales. A PC netting 110 loses 10 relative to separate sales despite beating the part alone. Verify both signs, build-only purchases, staggered receipts, unsold stock, returns and unknown exit dates.
- Compare projected time and profit with eventual outcomes, retaining delayed and unsuccessful cases.

## NVIDIA flagship watchlist — complete desktop PCs only

- This watchlist targets complete PCs offered with a flagship desktop GPU included in the quoted price. Standalone cards supply reference evidence only. Preserve the broader project's other strategies separately.
- Start with RTX 3090 Ti, then investigate GTX 1080 Ti, RTX 2080 Ti, RTX 3090, RTX 4090 and RTX 5090 separately. Search generic titles like PC assemblato, gaming računalnik, Gaming Rechner and workstation. Inspect descriptions and permitted photos for exact board and memory. Include spelling variants such as 3090Ti. Reject comparison-only mentions, optional or removed cards, wanted posts, laptop GPUs and base prices excluding the GPU. Flag missing specifications or disputed condition for review.
- Record fresh listings and reductions. Verify complete configuration, functionality, duplicates, actual pickup or shipping to Slovenia, payment protection and costs. Preserve ambiguous evidence outside purchase rankings.
- Show whole-PC ask minus the dated GPU sales benchmark as a discovery metric. Prioritize cases where the GPU alone may recover the cost or where conservative net proceeds from remaining hardware materially improve the case. Never infer seller knowledge. Match board and country before estimating real exits.
- Compare dismantling, keeping the remaining system together and rebuilding with inventory. Track cash recovered after each sale. Withhold recommendations absent local evidence. No automated contact or bids.

## Discovery validation before automated ingestion

Verify the broadened scheduled pass and [offline review queue](README.md#discovery-review) on the same permitted sample. Audit description-only and photo-only leads separately. The queue accepts supplied visual readings. Image capture and automatic OCR remain outside this offline pilot.

1. Audit allowed access to categories, pagination, tags, full descriptions, photos, edits and update frequency independently by source. Document restrictions and blind spots before choosing extraction tools.
2. Build a manually reviewed, time-bounded sample from permitted chronological pages independent of GPU keywords. Include generic titles, misspellings, photo-only evidence, rejected ads and unresolved cases. Keep cross-posts and relists together when separating development and evaluation samples. Keep synthetic tests out of market evidence.
3. Compare title-only discovery with full text and tags, then add permitted image evidence on the same held-out sample. Report eligible PCs found / known eligible PCs, exact-model precision, false inclusion at quoted price, unresolved counts, delay to review, review load and processing cost. Break down by source and language. Audit missed and rejected listings. Report inaccessible coverage separately.
   - Make owner-visible recall the primary discovery metric. Divide known eligible PCs surfaced for review by all known eligible PCs in the independently reviewed sample. Report raw counts and leave recall undefined if there are no known positives. Flag listings surfaced only after expiry separately. Pending extraction does not count as surfaced.
   - Track false positives and review workload separately. Compare the actual missed listings before accepting a stricter filter. A cleaner queue alone cannot justify suppressing plausible flagship leads. Audit a sample of low-ranked and rejected listings for systematic misses.
4. Use these cases as initial checks. The Pescara example is a historical description hit, not a confirmed sale. The remaining examples are synthetic.

| Input | Expected action |
| --- | --- |
| PC assemblato with MSI 3090 Ti Suprim X only in description | Surface the claimed model and cite the description |
| Gamming PC with GPU-Z screenshot only | Inspect permitted image, retain screenshot claim, check inclusion |
| Unnamed tower with only a triple-fan cooler visible | Keep unresolved, no exact GPU valuation |
| Title 3090 Ti, tag 3090, unreadable suffix on label | Flag conflict and preserve both candidates |
| RX 6900 XT wie RTX 3090 | Treat 3090 as comparison only |
| Brez grafične, senza GPU or ohne Grafikkarte despite photo | Flag exclusion, no included flagship |
| 3090 Ti optional at additional cost | Exclude from base offer, evaluate explicit full configuration separately |
| Unchanged title, edited description removes GPU | Invalidate former inclusion and dependent valuation |
| Photo access denied | Record incomplete coverage and keep usable text evidence |
| Generic PC, cooler consistent with both flagship and lower-tier GPUs | Surface for owner review with alternatives even if the lower-tier card is more likely. Withhold exact-model pricing |

## Market review follow-up

Use [the first report](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/main/reports/2026/12/14/1508Z-market.md) as the baseline. Check EU-RET-001 on 21 December 2026 and DE-USED-001 on 11 January 2027. Retain the exact source windows. Track weekly changes and report longer trends only as comparable history accumulates. Reconcile monthly against benchmarks and preserve unresolved cases.

## Alert validation

Measure publication to first sighting when a source timestamp exists, then first sighting to owner notification. Record missed checks separately. Test that an unchanged cross-post produces no duplicate alert, a meaningful cut or newly identified GPU resurfaces the opportunity, and an ambiguous flagship can reach review before valuation. Check how often listings are already inactive at first sighting before changing cadence. Compare permitted native alerts with public search lag.

## Calibrate the manual shortlist

- Replay dated scans in observation order. Label which unique purchases merited manual inspection independently of rank. Include a sample of deferred, uncertain and rejected items. Collect the owner's acceptable daily workload and return versus time preference before activating limits.
- Compare candidate cutoffs and daily caps on later days. Measure distinct daily requests, peak volume, useful reviews per request, missed opportunities, delayed alerts and expiry before review. Include quiet days. Unknown outcomes remain unresolved.
- Test no qualifying deals, exact cutoff, ties, multiple exits for one PC, cross-posts, uncertainty, price cuts, exhausted capacity, stale overflow, retries and local midnight. Verify direct URLs and the all-results link. Keep current delivery in place until the policy is selected.

## Weekly price validation before scoring

1. Reconcile hourly observations by physical item. Follow a prospective sample of ordinary Slovenian listings as well as shortlisted items. Keep a complete listing history and a separate first-price episode. Audit exclusions, missing sale amounts and late confirmations.
2. Report verified weekly sale counts, individual changes and median changes against the first eligible week and previous complete UTC week. Keep the 14 December platform snapshot and earlier forecast benchmarks separate. Monitor missing categories and count discrepancies.
3. For each tested launch ask, freeze minimum acceptable realized prices before evaluation. Compare observed success bounds, counts above and below target, withdrawals, unresolved exposure and realized quartiles. Include a rough timing column. Do not lose an otherwise valid price because the exact time is unavailable.
4. Evaluate price estimates against later independent sales. Report median absolute EUR error, signed bias, interval coverage and unresolved share by model, condition and market. Test any proposed probabilities against observed frequency on future complete cohorts before live scoring. Compare conservative and patient prices for the same item. No automatic minimum success threshold.

## Independent EU exit review pilot

Evaluate feasible resale destinations independently even if a Slovenian paid reference exists. Preserve SI/HR fallback valuation for its original purpose. Use `exits.py` for component/desktop and reviewed assembly scenarios (explicit total outlay and sale units); `partout.py` also emits destination markets. Report destination-specific matched payments, asks, missing costs, access, reviewed supply, observed sales and cuts. Retain every evaluated route for manual review; a positive spread is a research flag, not purchase approval. No-sales evidence alone is neutral. Many comparable listings with no sales and adequate coverage/persistence is a manual warning; no automatic volume cutoff or score penalty. Investigate destination access, fees, payment, packing/shipping, taxes, warranty and returns before asserting net proceeds. Validate first scheduled reports in Operations & Scheduler; no schedule change here. Mixed-country allocation and automated inventory/assembly planning remain pending.


## Current reporting ledger pilot

The owner approved a concise current hardware ledger with broader research retained separately. The [private current view](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/main/ledger/current/README.md) is initialized at archive revision efd096234688745bee82e47793f47e67a2a018e3. Six category files preserve 1,740 provider groups (639 published medians, 631 passing the count check, eight review-only, 1,101 without medians). CPU and GPU watch tables are model-level source labels, not authenticated SKUs. The original 1,876-group snapshot remains in valuations/; other component categories and complete systems are not excluded from discovery.

At the next scheduled market edition, follow the [ledger refresh contract](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/main/ledger/README.md): first archive new evidence, reconcile comparable series and preserve baseline/previous references; refresh category views and independent destination-market evidence at the same cutoff, verify provenance/counts/deltas and missing fields, publish one coherent revision, and link it from the report. Show material movements and supply/sales warnings in the report rather than repeat the full ledger. Keep market evidence country-specific, with the SI/HR approximation separate from independent EU resale opportunities. Report any failed refresh while retaining the last valid view. Initial materialization and read-back verified; scheduled refresh, automated generator and actual country-matched settlement ledgers not yet verified. No changes to cadence, alerts or financial thresholds.


## Rolling retention pilot

Owner approved replacing redundant historical raw data. Follow the [retention contract](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/main/ledger/RETENTION.md): keep current and previous comparable source observations, latest usable reference, frozen anchors and protected evidence; compact unchanged listing checks and retain weekly series. Next refresh should avoid redundant full snapshots. Produce a dry-run compaction manifest and verify replay, report calculations, links and unresolved denominators on real archived data before enabling removal. No arbitrary age cutoff, automatic deletion or history rewrite. Measure active-tree and Git storage independently.

## Next implementation priority — split scanner responsibilities

Implement the two [scanner workflows](docs/ARCHITECTURE.md#two-independent-scanner-workflows) independently, reusing current offline modules. A produces the market valuation ledger from unbiased SI-first evidence, revisits and matched sales; B consumes a pinned ledger and searches profitable acquisitions across EU, preserving uncertain leads. Start with shared reviewed observation provenance and a deterministic offline valuation publication/read contract. Then exercise both pipelines on archived inputs; verify independent collection coverage and source permissions, assembly/inventory gaps and failure behavior before integrating live collection. Keep report generation separate from collection frequency. No new or amended scheduled tasks during development; integrate and verify all automation in one coordinated phase with Operations & Scheduler. No invented intervals, profit thresholds or automatic penalties.


## Offline two-scanner implementation checkpoint

Implemented scanners.py market and opportunity entry points and test_scanners.py. The market workflow consumes reviewed lifecycle events plus explicit sample-purpose/admission and hardware cohort evidence; publishes a content-addressed valuation snapshot with ordinary sample activity, targeted verified-price research, coverage gaps and follow-up. Opportunity verifies the exact digest and reproduces reference aggregates; uses a separate acquisition input, excludes its own physical item and known aliases, groups reviewed strategies per purchase, evaluates direct EU destinations, conditional net and ROI, and keeps ambiguous or incomplete candidates visible. Existing 58 tests plus 10 new tests passed locally; hashes matched staged source files. Archived seed CLI replay at 2026-12-14T16:24Z on archive revision 4125b4813899d68089b1f302a933e191af94539d: 18 observations, 12 items, 12 follow-ups, no eligible price references, 12 manual historical reviews, zero active-as-observed candidates or positive spreads; no admissions inferred from historical notes. No live search performed.

Next: validate permitted marketplace source collection and measurement coverage (SI first, HR next, other EU independent), build reviewed input/export and snapshot-to-ledger publication contract with last-valid recovery, then inventory/assembly planning and retention. Add real prospectively selected ordinary cohorts and dated sold evidence; distinguish reported sold from verified payments. Snapshot digest verifies integrity, not truth. No live feeds, automatic assembly, ranking cutoff, automated reporting or schedule changes in this checkpoint. Coordinated automation phase remains deferred.


## Current checkpoint — scanner instructions established; marketplace trials next

The two operating specifications are complete: [Market Intelligence](docs/scanners/MARKET-INTELLIGENCE.md) and [Opportunity Detection](docs/scanners/OPPORTUNITY.md). Next, investigate owner-provided marketplaces individually using [the source trial](docs/scanners/SOURCE-TRIAL.md). Inspect actual listings and outcomes, verify source rights and capabilities, measure coverage and gaps, then define the appropriate role(s) and scope per source. Do not equate public visibility with automated access authorization. No final marketplace assignments, cadence changes, new adapters or automated collection in this checkpoint. Existing offline scanner implementation and 68-test baseline unchanged. Record source trials in MARKET-RESEARCH.md and actual evidence privately. Coordinate scheduling only in the deferred integration phase.


## Shared fraud-risk integration checkpoint

Both offline entry points already call risk.assess on reviewed risk inputs. Added a shared risk_summary with assessed item count, flagged item IDs, payment warning routes and incomplete listing checks. Market output additionally identifies flagged items present in normalized valuation rows. Review these against admission proof and evidence; unresolved or confirmed-invalid comparables must be handled through existing reviewed admission, not by an invented point cutoff. The local suite now passes 70/70 (two new workflow tests), with all three changed Python files matching staged GitHub blob hashes. Source trials must test observable fraud clues, missing checks, permitted image/provenance checks, payment terms, and false positives independently. Automatic extraction and calibrated fraud determination remain pending; no scheduling or alert policy changes.


## Resale range and time reporting checkpoint

Implemented additive resale_reporting in both offline workflows via resale_report.py. Scanner A publishes SI and separate HR comparator, independent EU destinations, observed paid/ask ranges, separate counts, and optional reviewed quick/typical/patient price/time estimates linked to admitted same-country price evidence and timing rationale. Scanner B consumes the pinned estimates and excludes those supported by the acquisition itself, shows independent country ranges and conditional net ranges with complete costs and access. Existing median calculations and review eligibility remain unchanged. Singletons are points, unknown timing is explicit, and multi-part completion time is not inferred. The full local suite passed 73/73 (3 new workflow tests); the three edited Python files match staged blobs. Initial test exposed a field-name collision with cohort price basis; corrected before passing tests. Private reporting contract updated at 78544904977d429d6b22e11237e85a5603f5cb91; no live values changed. Next: owner-provided marketplace capability trials to establish real price and timing evidence, then calibrated price/time evaluation; no automated prediction, new schedule, live refresh or automatic ranking in this checkpoint.


## Bundle and condition capability checkpoint

Extended discovery.py with multilingual bundle/desktop/part-out, component-category and condition clues from existing text fields and permitted supplied photo readings. Added reviewed contents normalization for fixed-price bundles and desktops, with explicit inclusion, condition evidence, physical-unit overlap checks, incomplete-inventory reporting and automatic part-out scenario construction from reviewed contents. lifecycle.py accepts bundle acquisition identity; bundle totals are excluded from standalone valuation cohorts. scanners.py reports acquisition kind, reviewed condition and box status, per-unit condition and interesting_listing_ids for existing positive spread review flags. Existing exact condition matching in resale.py remains unchanged. Local Python suite 84/84 passed (11 new tests); all five changed Python files matched staged GitHub blob hashes. Seven new regressions first failed on baseline. New tests are synthetic, not marketplace recall results. Next: test actual source listings for generic desktops, component bundles, mixed/boxed/defective/untested items, optional-price exclusions and condition/quantity accuracy. No live integrations, automated raw photo interpretation, repair prediction, schedule changes or ranking thresholds.


## Slovenian marketplace roster

Owner selected Bolha, Vinted and Facebook Marketplace for Slovenia; target both scanners as defined in [SOURCE-ROSTER.md](docs/scanners/SOURCE-ROSTER.md). Preliminary index research recorded privately at e518e402c10a70dab18fe34ad6644460075ab700: six listing examples (2 Bolha, 4 Vinted, 0 Facebook), two indexed sold markers, zero verified payments, no live listing/gallery or longitudinal rechecks. Facebook help blocked. Vinted origin and price basis must be established separately from UI locale. Next: qualify capabilities/permissions per source and extend the roster with owner-selected other countries. Slo-Tech not a primary selected target; preserve historical evidence. No new schedules, adapters, or valuation changes.


## Regional source selection checkpoint

Owner requested Njuškalo and Facebook Marketplace in Croatia, additional Croatian sources and eBay plus representative EU regions. Expanded SOURCE-ROSTER.md with Bug.hr, Aukcije.hr, Index Oglasi and nearby/central, eastern, western, southern, Nordic and Baltic marketplaces. Preliminary desk research filed privately at 8aee201c0f741c3272520f003a854fd0820030ea. Next: qualify SI and HR targets first, eBay sold-price capability, then nearby IT/AT/DE and regional sources; measure actual listing discovery, repeat access, price/outcome evidence, conditions, bundle inclusion, costs and source permission. Priorities are trial order, not permanent exclusions or ranking. Non-EU deferred pending separate scope and import-cost review. No executable, schedule, valuation, alert or financial policy change.


## Open opportunity discovery scope

Owner confirmed the regional roster is a core search set, not a whitelist. Opportunity Scanner must also search permitted public third-party offers beyond it. Add a separate open-discovery lane to the future source trials and operational integration: search engines, specialist forums/classifieds, local dealers' clearance/open-box/refurbished stock, liquidation and surplus sellers, auctions and other credible hardware sources. Follow aggregators to the original offer; do not treat snippets or duplicated ads as verified stock. Review source/terms, exact included configuration and condition, canonical identity, acquisition and exit costs, geography and fraud clues. File one-off leads under shared evidence rules, including incomplete but credible opportunities for manual review; source unfamiliarity alone is not rejection. Record off-roster discovery coverage and incremental unique yield; qualify promising sources independently before recurring ingestion. Scanner A's SI/HR and country-specific valuation rules remain unchanged. No new country/import authorization, adapters, schedule, code or valuation changes in this checkpoint.


## Opportunity history checkpoint

Added standalone deal_history.py postprocessor over reviewed serialized Scanner B outputs, with test_deal_history.py and private opportunities/history.json initialized at archive revision d134e9a8b87f585f543dae37db3c4b47da891219. Retains compact evaluated revisions, canonical identity, original prices and pinned valuation, route reference/estimate/cost/risk context; consolidates unchanged material observations. Compares earlier distinct matching acquisition asks, historical peer low/date/count and same-item previous ask; calculates signed percent below complete paid and ask-only destination reference separately. Explicitly incomplete or unreviewed comparable keys yield no record-low comparison. Seven new standalone tests passed locally using hash-matched resale.py; both added files matched staged blob hashes. Full prior scanner regression suite not rerun here. Next: chronological reviewed backfill, source trials and end-to-end serialized real scanner output, record-low coverage audit, atomic persistence/retention and historical evaluation replay during coordinated integration. No automatic history refresh, alerts, forecast or new valuations. Existing archives untouched.


## Active execution plan — pre-automation completion (owner approved 2026-12-14)

Resume from e80d4df5867da207943e7f720ab7ef67e3ee0736. This is the current priority order; prior checkpoints are historical. The two scanners, shared evidence and history contracts, nonexclusive EU source roster, condition and risk rules remain approved. Do not change scheduled tasks until phase 7.

| Phase | Deliverable | Acceptance / decisive check | State |
|---|---|---|---|
| 1 | Broad discovery and conservative first-pass triage | Retain unknown/defective/bundle/off-roster opportunities; discard only reviewed nonoffers/out-of-scope ads, archive verified terminal ads, defer economics only against pinned verified fresh market evidence and complete reviewed alternatives. Preserve exclusion reasons and sample denominators. | In progress |
| 2 | Source qualification and real observation import | SI/HR first, eBay paid evidence, nearby markets, then other regions and open discovery; verify actual permissions, direct listing fields, status semantics, condition/inclusion, dedup and source-level coverage. No blocked access bypass. Measure unique yield, exclusions and sampled false negatives, not assumed rejection rates. | Pending |
| 3 | Verified valuation and history publication | Reproduce as-of references, stage current ledger and history updates, check aliases/cutoffs, last-valid recovery and concurrent write safety; chronological reviewed backfill, no invented values. | Pending |
| 4 | Inventory, assembly and capital recovery | Record physical inventory and cost/condition; compatibility and missing parts; compare assembly against foregone separate resale; compute break-even/maximum purchase price with supported costs and owner-approved targets only. Model staged cash recovery, and mixed-country part-out without duplicate costs/stock. | Pending |
| 5 | Opportunity comparison and calibration | Evidence-linked price/time ranges, signed discounts and historical lows, risk indicators, net/ROI/capital turnover; no automatic penalty for missing sales. Compare realized results including misses, unresolved and unsold stock. No invented ranking weights. | Pending / data dependent |
| 6 | Full regression, replay and retention | Exact-revision full suite, end-to-end serialized real reviewed inputs, failure/retry/restart and concurrency, retention dry run preserving protected evidence and original assessments. Confirm every derived result and reporting link. | Pending |
| 7 | Coordinated scheduler integration | Connect only verified collection paths, valuation publication, opportunity history, reports and deduplicated alerts; verify cadence, overlap, failures and permissions in Operations & Scheduler. | Deferred |

Phase 1 clarification: search broad categories and third-party sources before filtering. The latest valid Scanner A snapshot is the economic reference, not a supplied unsupported resale number. No freshness or profit threshold invented; if freshness, identity, coverage or potential resale route is unresolved, retain. A low observed reference is not proof of zero market value. Deprioritized candidates remain auditable and eligible after material price/valuation changes. The first-pass filter is not a new seller-contact or acquisition authority.


### Phase 1 checkpoint — offline triage implemented and verified

Added triage.py, test_triage.py and test_triage_integration.py. The independent prefilter accepts reviewed discovery observations and the pinned Scanner A market snapshot; verifies the snapshot once, rejects future or mismatched revisions, indexes exact country/condition/item-basis evidence and optional reviewed estimates. Direct-match markers prioritize plausible gross spreads; all confirmed route units use reference maxima/upper reviewed estimates, not caller-provided price totals. No economic deferral without explicit freshness limit, complete reviewed plausible routes/destinations, paid references for every included unit, and no self-reference contamination or omitted supported destination. Other results retain, archive, or exclude with reviewed evidence. Preserve decision counts and compact audit output; no permanent exclusions. Phase 1 offline acceptance passed; real filtering yield and false-negative audit depend on Phase 2.

12 targeted tests passed locally (mock verification boundary, exact resale.py hash); full GitHub Actions run 49384184747 on isolated verification branch commit 1c12dee9235edcd5d29835c9b322e67d96dcf55f passed 106/106 on Python 3.14.4, including 3 actual Scanner A/triage/Scanner B/history integration tests. Tested source revision 2a08fdd83d7dbcfed7be482d07f6814b047cf67d; verification branch adds only one push-triggered test workflow, which is not merged. Local direct checkout and archive retrieval failed; CI supplied full-repository verification. No source collection, new admitted prices or live alert dispatch performed. Next: Phase 2 real source qualification and reviewed import, then Phase 3 publication/recovery; no scheduler changes.


### Phase 2 checkpoint — component identification pilot

Targeted 10 relevant platform families (not a measured market-size ranking). Reviewed 13 readable original listing-page representations on 8 families; 2 Subito direct-page failures with indexed descriptions; Facebook search blocked. Retrieved 2 category pages; attempted 3 image links, 1 readable product-label image, 1 unreadable diagnostic screenshot, 1 failure. [Private pilot](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/df6148726e01b28d911090b3213928b7be47dae4/scans/2026/12/14/component-identification-pilot.md). No stock or paid-price admissions. Checked the current MODEL regex in isolation against 14 short observed hardware fragments; no full module or recall benchmark. Reproduced misses for Ryzen 5600/7500F, Core Ultra 265K and compressed 2060Super8g; weak shorthand/variant, RAM kit, PSU, storage and full board identity. Found conflicting Allegro structured specs, eBay multi-variant price risk, Njuškalo hidden flagship and faulty bundle, mixed conditions, modified CPU and misleading brand fields. Next implement common typed candidate recognition with provenance, deterministic model aliases/part-number resolution, per-component line/quantity/condition/inclusion context, configuration-price binding and explicit conflict review. Test redacted synthetic fixtures based on pilot failure modes, then independent holdout for title vs detail vs image yield. Do not invent full SKU or force a match. Bolha/Kleinanzeigen/Willhaben recurring extraction authorization unresolved/restricted; eBay official Browse API capability documented, actual project access untested. No source adapter, full test rerun, valuation or schedule change. Phase 2 remains in progress.


### Phase 2 recognition priority clarification — owner approved

Build recognition v2 around exact CPU model/suffix and GPU chip model/suffix/VRAM first. For desktop/bundle screening, RAM total capacity and DDR generation if known, PSU wattage and other visible supporting specifications are sufficient to retain and provisionally assess the offer. Exact RAM/PSU SKU is not a gate. Scanner A must produce separate country/condition/specification-group references derived from reviewed evidence (paid and asks separate, count, range, observation dates, price basis and gaps). Scanner B may show provisional supporting-unit average/range estimates from those pinned references alongside the exact matched CPU/GPU subtotal, marked manual review. Preserve unpriced unknowns, quantities, condition and inclusion; no assumption of premium quality or compatibility from wattage alone. Do not upgrade grouped estimates into exact SKU references, confirmed total or complete supported net. No economic deferral merely because supporting exact models are missing. Initial priority may be based on confirmed CPU/GPU subset, with other plausible strategies retained. Add regression cases for unknown RAM/PSU models, DDR/quantity ambiguity, missing wattage, mixed conditions, contradictory inclusion, unsupported groups and separate paid/ask provenance; compare against an independent holdout. This policy refines the preceding full-attribute recognition plan; implementation and actual group data still pending. No new values, source adapters, code or schedules in this checkpoint.


Owner clarification (2026-12-14): DDR4 and DDR5 are independent RAM valuation groups, never interchangeable. Build group keys with DDR generation and total capacity, plus condition, destination, price basis and known kit attributes; preserve missing generation as unresolved, not a blended price. Derive averages/ranges solely from dated Scanner A reviewed market evidence; never encode example values, fixed per-GB prices, assumed DDR premiums or unsupported fallback amounts. Add tests proving separation of equal-capacity DDR4/DDR5, unknown-generation retention, and recomputation when the pinned market reference changes. Synthetic fixture prices may test arithmetic only and must never enter runtime references. No new implementation or prices in this clarification.


### Phase 2 checkpoint — shared catalog recognition v2 seed

Implemented data/hardware_catalog.json (146 curated desktop model names: 75 CPU, 71 GPU; GPU reference VRAM options retained separately), recognition.py and additive discovery.py integration. The standard-library loader builds normalized alias maps from catalog entries, preserves content SHA-256 revision and manufacturer reference links. Typed claims retain source field/span, model candidates, VRAM claims/options, unresolved suffix/grade, shorthand/bare-model review, mobile context and multiple-model/VRAM warnings. Supporting specification claims distinguish DDR generations, RAM capacity/kit quantity and PSU-labelled vs unbound watts; conflicting kit arithmetic remains unresolved. No recognized claim authorizes valuation or proves inclusion/condition. Existing discovery hints and all exact cohort admission/economics remain unchanged. The catalog is a curated seed referenced to manufacturer sources, not a fully enumerated or individually audited hardware database; no prices in it. GPU board variants, detailed supporting models, automatic configuration/price binding, model-to-valuation SKU crosswalk, reviewed group price computation and fresh holdout testing remain pending.

Verification: initial isolated CI 49388598387 passed 116/116; strengthened catalog recognition CI 49388977122 on Python 3.14.4 passed 118/118 (12 new tests, including earlier marketplace-inspired synthetic CPU/GPU fragments, RAM/PSU cases, board-separated VRAM, cross-field mobile context and photo evidence). Tested code commit 3205ee84a7b29f8ba104ce4841ccf3096907af13; CI commit 2b4e0b30529e9afa2a4d85a37348e6624e410154 adds only isolated workflow, excluded from main. The disposable CI branch was reset between runs; main was not rewritten. No local full checkout or independent live recognition benchmark performed. Next implement market-derived specification-group references with distinct DDR4/DDR5 and capacity/condition/country/basis, then consume them as provisional manual-review context with exact CPU/GPU matches; independently sample fresh marketplace listings and measure missed/false claims. No new prices or scheduler changes.


### Phase 2 checkpoint — supporting specification-group estimator

Owner requested researched PSU medians by wattage; known RAM brand grouping and possible-lower-value warning for unknown brand; approximate researched case/cooler values when descriptions omit exact models. Implemented supporting_values.py plus additive scanner and history integration. Scanner A optional supporting_annotations binds reviewed item, exact admitted SKU, observed_utc, specification and proof to existing admitted price observations. Groups derive median/min/max/quartiles and individual evidence; separate country, condition, price basis and paid/ask populations. RAM requires generation/capacity, optionally brand/module count/form factor; PSU wattage with optional quality; case/cooler optional type. Broad groups are mixed populations, not equivalent models. Scanner B consumes pinned groups for unconfirmed reviewed route units with supporting_spec and proof, recomputes after excluding acquisition aliases, flags unknown RAM brand, provides conditional case/cooler reference context if inclusion/condition uncertain. Missing generation/wattage or no matching group stays unknown; no forced brand fallback or assumed price discount. No sum of group values or change to existing net/alert logic; exact units not double counted. History preserves context. Old snapshots remain readable. Full isolated CI 49392463412 (Python 3.14.4) passed 125/125, seven new tests; tested source 5a546b7a813df74cbdb3e60d221f16f323629cc4. Verification workflow excluded from main. Limitations: only existing admitted exact-item observations can populate groups; group-only price admission, actual reviewed annotations/data, automatic conversion of recognition claims to reviewed supporting units, automatic omitted case/cooler placeholders, market SKU crosswalk, live holdout and economic priority based on provisional figures remain pending. No new live data or prices, scheduler changes or private ledger publication. Next: independently review and annotate real source evidence and test complete PC flow; extend group-only admission if exact SKU coverage proves insufficient.
