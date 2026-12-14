# System boundaries

The initial executable is an offline evidence audit using Python standard library and CSV. No runtime stack is committed for future integrations.

- Source adapters will capture timestamped observations, source IDs, listing history and access provenance. Store the minimum necessary public facts.
- Identification resolves exact parts and configuration alternatives. Normalization links repeat sightings and reviewed duplicates to a physical item. Keep incompatible observations out of comparable sets.
- Slovenian valuation consumes eligible local evidence only. Distinguish supply, demand signals, confirmed transaction amounts and time at risk. An observed date is neither a posting date nor a sale date.
- EU acquisition computes landed cost from purchase, inbound transport, buyer fees, exchange costs, applicable duties and taxes. Keep unknown costs explicit.
- Inventory tracks cost basis, condition, compatibility and alternative net resale proceeds. Build planning checks socket, firmware, memory, clearances, connectors, power and cooling alongside balance, presentation and buyer fit.
- Compare three mutually exclusive scenarios over the same horizon. For each, deduct landed costs, additional parts, preparation, testing, repairs, missing accessories, labor, packaging, delivery, seller/payment fees, applicable taxes and expected return/warranty costs once. Include unsold outcomes and time to recover capital. Unknown material inputs block net estimates.
- Component resale uses standalone receipts. Assembly uses whole-PC receipts. Compare assembling against selling the same inventory separately using incremental cash flows. Deduct forgone proceeds only in the incremental comparison, avoiding double counting historical cost. Dismantling uses one purchase and separate sale probabilities, dates and expenses per part. Track leftovers separately.
- Ranking considers expected net profit, invested capital, return, time to cash and risk with owner policy. Notifications link to evidence. Never execute purchases.
- Retain dated forecasts and reconcile against actual transactions, losses, returns and unsold inventory.

## Recurring market research

### A. Facts

Maintain an append-only observation history per source. Record run ID, source URL and ID, observation time in UTC, source timestamp or cache age when known, exact product or alternatives, seller type, condition, advertised price, currency, fees and evidence for status. Keep seller claims attributed. Preserve corrections as linked revisions. A failed fetch is a coverage gap. It never changes listing state.

Each snapshot records the query and filters, expected and reached pages, failures, duplicate decisions and last successful refresh. Mark coverage partial or unknown where it cannot be measured. Display the as-of time and freshness per source. A missed refresh retains the dated snapshot and marks it stale. Never silently carry it forward as current.

Publish reproducible counts and arithmetic only. Distinguish URLs, reviewed unique items, new offers, reductions on the same item, explicit expiries, reports of sale and verified transactions. Show denominators and exclusions. Compare equivalent windows and cohorts only. A change in the observed median ask is descriptive. Any claim about why it changed, unobserved values or future demand belongs in B.

### B. Forecasts

Read versioned snapshots from A. Never write estimates back into observations. Keep EU and SI markets, components and systems, and asking and realized prices separate. Freeze the forecast ID, issue time, evidence cutoff, cohort, target, horizon, direction or range, baseline, rationale, contrary evidence, invalidation conditions, scoring version and resolution rule before seeing outcomes. Revisions receive new IDs. Record misses and unresolved forecasts alongside successes.

### Proposed prediction strength index v0

This experimental score measures evidence strength at issuance. It has no financial authority and is not a probability. First require a measurable target, dated inputs, comparable periods, known coverage for that target and an independent future observation that can resolve it. Otherwise report **unscored** with the missing evidence. Never substitute asks for actual sales.

Award one point for each documented check below. Compute 20 × points, on a 0–100 scale. Keep the five checks and evidence visible. Unknown checks earn no points. Equal weights are provisional.

| Check | Evidence required for one point |
|---|---|
| Freshness | All contributing sources meet the predeclared refresh window |
| Replication | A second independent source supports the same direction after cross-post removal |
| Persistence | The movement repeats across two consecutive changes in non-overlapping windows |
| Robustness | Removing each seller in turn preserves the direction and leaves a measurable target |
| Track record | The same method beats the frozen baseline on earlier held-out windows for this target and horizon |

At maturity compare predicted and observed values using the frozen definition. Report absolute error in EUR for prices and direction accuracy for directional calls. Compare against unchanged last value for price levels, and a predeclared historical majority direction for direction calls. Publish resolved, missed and unresolved counts with reasons by score, market and horizon. Check whether higher scores actually perform better out of sample before using them in ranking. Never tune and evaluate weights on the same periods.

## Geographic scope of recurring research

Both research areas publish separate facts and forecasts on the same reporting dates. Geography and evidence type are independent dimensions. The initial trading direction is a hypothesis, never a filter on evidence.

| Area | Factual record | Forecasts |
| --- | --- | --- |
| Slovenia | Local offers, reductions, verified sale amounts and times, competing stock and domestic purchase alternatives | Achievable resale price, time to sell and local demand by strategy |
| Other EU countries | Offers by origin country, actual purchases, delivery eligibility to Slovenia, documented fees, currency and observed stock | Repeatable sourcing cost, future supply and price direction by country |

Classify offers by physical dispatch or pickup country, independently of marketplace domain and seller language. An offer shipped from Slovenia on a foreign platform belongs in Slovenia. Keep unknown origins separate. Link cross-posts before counting. Preserve country, marketplace, seller type, original currency and dated exchange rate. Report country results before any EU aggregate, disclosing coverage and weighting.

Join the two areas only for matched comparisons with dated evidence on both sides. A difference between asks is descriptive. Compare landed cost against an equivalent domestic purchase and separately compare expected Slovenian proceeds against all costs for each resale strategy. Do not count the domestic saving as additional profit. Keep conditional results in forecasts and reconcile realized outcomes in facts.

## Part versus working PC

For each candidate, show the standalone part alongside each feasible tested PC configuration. Keep dismantling as a separate strategy for complete acquisitions. Use the same evidence cutoff, market and evaluation horizon. Price PCs from comparable working systems, with supporting parts, condition and warranty matched explicitly. Do not infer a PC sale price by summing component asks.

| Output | Method |
| --- | --- |
| Selling speed | Estimate time from listing to confirmed sale and probability of sale by the common horizon. Show a range and evidence coverage. Include outstanding listings as right-censored where appropriate. Track withdrawals separately and leave ambiguous exits unresolved. Withhold the median if the data cannot establish it. |
| Cash recovery | Track dated outlays and cleared receipts from first spend, including sourcing, assembly, testing, listing and payout delays. Report time to recover invested cash, remaining exposure and final settlement separately. |
| Expected net profit | Weight mutually exclusive outcomes including discounts, returns and unsold stock. Deduct all applicable costs once. Show expected cash result and separately disclose any estimated residual inventory value at the horizon. Never report that value as cash received. |
| Capital efficiency | Report additional cash needed, peak capital tied up including inventory at cost, and expected net profit divided by peak capital over the same horizon. Show capital-days as the sum of daily unrecovered capital. Withhold ratios with missing or zero denominators. |

Show two comparisons. First show the part and the PC as individual transactions. Then compare the PC with separate sales of the candidate and all existing inventory it would consume. Subtract the separate-sale portfolio's expected net profit from the PC's expected net profit to isolate the gain from assembly. Include purchases needed only for assembly on the PC side only. Never deduct forgone proceeds again. Track separate payouts over time, since the first component sale may recover only part of the capital.

Keep forecasts separate from verified outcomes. Show the faster route, higher expected profit and capital requirements independently. Where they conflict, surface the trade-off without inventing a preference or assuming immediate reinvestment.

## Complete-PC flagship watchlist

The acquisition unit is one complete desktop including the named GPU. Standalone GPU offers and sales serve only as comparables for this watchlist. Keep whole-system cost once. The historical benchmark gap is PC ask minus the dated GPU reference. It does not represent profit or a guaranteed GPU sale.

For a real break-even calculation, required net proceeds from the rest of the PC equal landed system cost plus shared preparation costs minus expected net GPU receipts. Keep the signed result. Deduct selling costs, taxes, testing, return exposure and other costs exactly once. Compare remaining parts sold separately against keeping the remainder together, accounting for a replacement graphics card if necessary. Track time to GPU payout and full cash recovery independently.

## Finding hardware inside poorly described PCs

### Discovery

For each permitted source, take the union of a chronological desktop category feed, broad local-language searches and targeted model searches. Include workstations, custom builds, relevant mixed categories and generic titles such as “Gamming PC”, “računalnik” and “PC assemblato”. Use spelling normalization for retrieval only. A title hit, GPU tag or price floor must never be required. Record coverage and gaps per channel. If only keyword search is available, mark the blind spot.

Use source IDs and revision fingerprints. Recheck new or changed descriptions, tags, prices and permitted images even when the title stays unchanged. Cache unchanged extraction work. Version claims, invalidate stale evidence after edits and group likely cross-posts without erasing contradictory details.

The offline discovery.py helper takes complete redacted snapshots and returns the newest per marketplace ID. Its fingerprint covers title, description, specs, terms, tags, price and supplied gallery metadata. Changed pixels require a changed input identifier or reading. Keep earlier observations separately. Model hints retain the field and offset. A match can be an exclusion, comparison or price. No match removes nothing from review. Only a separate inclusion and condition check can promote a hint into the part-out screen.

### Component evidence

Create a separate claim per component and field. Store listing revision, time, source field or permitted image reference and region, minimal supporting text, extraction method and version, candidate identities and unresolved questions. Preserve the difference between what the seller says, what is visible and what is inferred. Avoid retaining identifiers, contact details, serial numbers or unnecessary photos.

1. Parse title, category, tags, specifications and description in the original language. Resolve abbreviations and spacing without silently changing model numbers or suffixes. Bind each claim to the offered configuration, price and inclusion terms. Distinguish comparisons, wanted items, optional upgrades, removed parts and alternative builds.
2. Where permitted, inspect listing photos, including photos on text-poor listings. Read labels, product codes, invoices and diagnostic screenshots using OCR. Check ambiguous characters against the original crop and verified product references. Record whether the image depicts the installed hardware, packaging, a screenshot or a reference image. A box alone cannot establish inclusion.
3. Use visual similarity only to suggest candidates for review. Shared coolers, fan count, logos and memory capacity cannot resolve an exact SKU. A copied image, matching description and repeated tags may all originate from one claim. Do not count them as independent confirmations.
4. Reconcile CPU, GPU, motherboard, memory, storage, PSU, cooling and case independently. Keep exact model, inclusion at quoted price, working condition and evidence of authenticity separate. Treat conflict as a review event. Missing evidence stays unknown.

### Routing

**Prioritize recall during discovery.** The owner accepts extra false positives to reduce missed flagship PCs. If a credible clue leaves a flagship among the plausible models, surface the PC for owner review even when a lower-tier model appears more likely. Show the clue, the competing models and what would resolve the uncertainty. Missing prices, resale evidence or precise model confidence may block valuation but must not suppress a plausible review lead.

A PC awaiting extraction is still pending. Count a lead as surfaced only when it becomes visible to the owner. Group duplicates and prioritize time-sensitive leads without silently dropping uncertain ones. Preserve explicit evidence that a GPU is excluded or mentioned only for comparison. The proposed review policy below distinguishes visibility in the index from a direct alert.


- Send plausible candidates with unresolved identity or inclusion to a review queue with evidence, alternatives, missing checks and the reason they may matter. Include generic listings awaiting image inspection even when no component was extracted. Prioritize fresh and reduced listings while reserving review capacity for unexplored ads.
- Only use the exact-model path when evidence supports the model and inclusion at the stated whole-PC price. Require separate condition, acquisition and resale checks before ranking. Never price an ambiguous GPU as the most valuable possible variant. Label sensitivity scenarios separately.
- Route explicit exclusions away from the flagship watchlist while retaining the reason for audits. A source access failure or unreadable image is a coverage gap, never evidence of hardware absence.
- Keep identification reliability separate from forecast strength. A preliminary review alert must say what needs confirmation and must never imply verified profitability.

## Market evaluation report

Maintain dated observations, news and forecast outcomes separately. For each price series preserve geography, item definition, price basis, seller type, observation window, sample size and coverage. Compare matched intervals. Flag changing baskets, seasonal effects and missing observations. Report both component and whole-system movement. Test whether complete PC prices lag GPU sales before inferring a dismantling opportunity.

For news retain the original source, publication date, event date and affected markets. Deduplicate syndicated coverage. Separate confirmed announcements, reported observations and rumors. Log the expected mechanism, competing explanation, affected time horizon and observations that would contradict it. News cannot replace transaction evidence. Preserve the initial forecast and append outcomes, including misses and missing data.

## Observation and notification timing

Derive both [report editions](MARKET-RESEARCH.md#twice-weekly-evidence-pilot) from the same observation history. Each view records the issue time, exclusive UTC cutoff, evidence IDs and coverage. Thursday is a provisional subset of Monday’s full week. Recompute from underlying events and keep each issued view immutable. Separate sales known by cutoff from late confirmations. Collect evidence more frequently than reporting. The initial chat watch checks hourly. Search indexing and source restrictions may delay first sighting. Treat the run context as temporary. The scanner should persist dated listing revisions independently of alerts and derive one deduplicated observation per item per daily snapshot. This avoids overweighting frequently seen listings or selecting only attractive deals.

The current chat watch surfaces credible new opportunities as soon as detected, including preliminary flagship leads. Use listing identity and material changes to suppress repeats. Keep a price cut, clarified inclusion or resolved model as an update to the original lead. Unchanged listings and empty checks require no deal notification. Weekly reports summarize full evidence coverage, news and forecasts independently of deal alerts.

## Evidence storage

The private [data repository](https://github.com/giorgioherma/Gs-PCPUMS-Data) stores listings, scans and reports under separate YYYY/MM/DD paths. Observations use UTC collection dates, reports use issue dates. Keep posting dates, evidence windows and forecast maturity separate. Preserve previous revisions and failed lookups. A retry of the same run must not create another observation. Compare marketplace and listing ID across days before alerting.

Chat tasks file evidence independently of notification decisions. A failed write leaves a coverage gap. Preserve the result in run context and verify recovery before claiming continuity. The offline Python audit has no GitHub dependency. Its fixed fixture is excluded from production counts.

## Manual review shortlist (design, pending calibration)

Capture broadly and publish a dated private index of all reviewed listings, including exclusions with reasons. Count a purchase once across matching ads and routes. Keep all original URLs, including cross-posts. Flag suspected duplicates for review. Keep unresolved links and search-only sightings visible with an access label. Never imply that a search page is a direct listing.

1. Compare feasible routes using only expected net return and the timing of net receipts over the same horizon. Show revenue, costs, break-even and final sale separately. Use recent matched evidence in the proposed destination at comparable asking prices. A missing destination sample means unknown speed. Keep confidence separate. Prefer a route when it pays at least as much with no slower recovery and settlement, with at least one improvement. Show trade-offs when neither dominates. A numerical score requires an agreed return versus time rule.
2. Apply an owner-approved minimum score to the best supported route per purchase. Require a score strictly above the cutoff. Rank qualifying purchases by score, then earliest first sighting and stable source ID for ties. Never fill unused places with weaker offers. An unscored candidate remains in a linked research queue. Do not equate unknown with zero. Keep plausible uncertain flagship PCs visible there immediately.
3. Limit direct review requests to an owner-selected number of distinct purchases per Ljubljana calendar day across all scans. At each check send one combined message for the highest ranked newly qualifying items within the remaining allowance. Include tentative alerts in the same allowance if enabled. Keep overflow ranked and accessible immediately, rechecking eligibility before later delivery. Never promise that early alerts are the best of the entire day.
4. Link each item directly and include ask, location, discovery time, delivery terms, hardware evidence, missing checks, best route and alternatives, expected net and recovery time where supported. Link the full dated index in every message. Group material updates under the original ID. No repeat for a relist, rank drift or a new day alone. Reevaluate deferred items after a change. Suppress inactive offers. Record review decisions, reasons and delivery timestamps independently of source observations.

Keep live alert policy unchanged during calibration. Record discovery, index visibility, direct alert and manual review separately. A database row alone does not count as owner-visible.

## Component resale evidence

The offline resale module takes a manually reconciled transaction export. A single sale ID denotes one transaction across reposts. Never pass a system price, a group statistic, a last ask, a hidden accepted offer or a sale without a verified paid amount as a component event. Review identity, proof, origin and corrections before export. The observation audit remains separate because it lacks settlement dates and condition detail.

Use an explicit inclusive sale window and exclude later knowledge. Group by exact SKU, condition, evidence for remaining warranty at sale, transfer, original box, receipt, accessories, seller type and price basis. Unknown is its own stratum. Do not equate omission with absence, a receipt with warranty coverage or a claim with verified transfer. Do not assign arbitrary premiums. Match category-specific characteristics such as memory kit layout, disk health, PSU cables and cooler mounting hardware before treating products as comparable.

For each matched cohort report count and median paid EUR by origin. Use Slovenia alone when present. Otherwise use matched Croatian payments alone (HR_proxy) when available, then a transaction-weighted pooled median from other EU countries (EU_proxy). Croatian relevance is an owner-selected hypothesis, not a calibrated adjustment. Report the Croatian comparison alongside a thin local sample; do not blend or replace existing SI observations. The automatic fallback currently activates only when no matched SI payment exists. Each sale contributes once. A single match is a single observation. No evidence yields no value. Coverage gaps and thin samples remain explicit. An EU proxy cannot establish local liquidity. Platform aggregates without per-sale origin or condition stay in a separate reference table. Do not add shipping twice or treat buyer payments as net proceeds.

## Price realization and time

The primary outcome is a verified gross payment at least equal to a specified EUR target, with matching delivery basis. A negotiated sale below the target is a miss. Gross payment is distinct from net proceeds. Separate advertised launch price, acceptable payment and paid amount. Test multiple proposed targets on the same initial ask group. Keep evidence independent of timing precision.

Use one reconciled lifecycle per physical Slovenian listing, sampled before the outcome, including unsold listings and relists. The value mode follows the original ask through revisions. A verified withdrawal closes that attempt without payment. Unresolved, still active and repriced items with no final result remain unknown. For N tracked items, H confirmed hits and U unknown outcomes, the observed bounds are H/N to (H+U)/N. Also show the lower 95% Wilson endpoint for H and upper endpoint for H+U as an uncertainty envelope. This assumes independent sampling and cannot fix selection bias, incomplete markets or seller clustering. Neither measure is a calibrated probability for a new item. Do not derive a probability of sale from sold-only records.

The price distribution uses inclusive linearly interpolated quartiles among confirmed payments, with no spread for a singleton. Report counts alongside all ranges. For rapid versus patient pricing, compare observed ask levels and actual receipts. Avoid interpolation across unsupported levels. The time note may be a labelled judgement with rationale. A rough day and approximately three weeks are illustrative horizons, never guarantees.

The optional speed mode measures reaching the target before a price revision or withdrawal within 24, 168 or 504 hours. End the episode at the first event. A later sale can count in value mode only. Include only mature launches per horizon, with pending counts. Treat lost follow-up before the deadline as unresolved. Horizon groups can differ in age. Avoid reading them as a single cumulative curve. These are elapsed times from posting, not payout times. Inexact posting or event timestamps stay outside exact timing analysis.

### Fixed comparisons

Use initial, prior and current snapshots with identical source definitions. Compare gross values by subtraction and divide the signed difference by the reference for percentage change. Do not infer price movement from a missing period, a source switch, a disputed aggregate or a first observation. Direct transaction summaries use first eligible matched week, separate local and fallback series, and split EU comparisons on origin set. Changes in country weights can still affect pooled values. Keep each country's series separately by running the same export per origin. The weekly sales view includes evidence known by that week-end. Retain late confirmations in a separate reconciliation, never backfill a forecast input.

## Price evidence levels

Version 1 ranks the strongest available evidence per exact matched cohort and window. Levels are ordinal. Never add, average or multiply them by prices. Keep seller class, delivered versus item basis, condition, variant and configuration separate.

| Level | Strongest evidence | Interpretation |
|---|---|---|
| 4 | Verified SI payment | Local paid reference |
| 3 | Verified payment elsewhere in EU | EU_proxy, domestic paid value unknown |
| 2 | Checked SI ask | Domestic advertised range only |
| 1 | Checked ask elsewhere in EU | Foreign advertised range only |
| 0 | No qualifying price | No supported figure |

Show each country's ask and paid distributions independently, including lower levels even when stronger observations exist. The ordinal levels and strongest_n retain their original evidence-type meaning. Report preferred_paid_source, preferred_paid_origins and preferred_paid separately from the evidence ladder, plus HR_proxy and the unchanged all-foreign EU_proxy comparison. A Croatian ask cannot replace any verified payment. Do not splice a change of selected origins into historical deltas. Use the actual negotiated amount. A sold marker without a payment can support status only. Keep platform aggregates separate. Retain the latest successful observation per unit in the window. An in-window payment supersedes its earlier ask in this view. A past sale discovered late is reconciled separately. Keep launch asks for negotiation analysis in the lifecycle history. A failed fetch contributes no price and cannot establish availability.

Report the strongest sample count, dates, matched attributes, observed minimum and maximum, median and quartiles. Flag singletons as provisional. An empty input yields no groups. For tracked targets absent from results show level 0 and coverage separately. Levels measure evidence type alone. They do not measure confidence, chance of sale, profit, market demand or alert eligibility. Validate against later independent payments before considering predictive weights.

## Whole PC part-out screen

Screen all complete desktops regardless of GPU. A reviewer verifies the advertised configuration, working condition, separability, price, source, observation date and currency conversion before admission. Reconcile cross-posts, alternative configurations and revisions first. Count a kit once, exclude bundled child parts, and identify separate drives by slot. Exclude optional, uncertain, locked or proprietary parts from ordinary standalone matches unless independently saleable and exactly matched. Never assume a transferable warranty. Keep provenance in the private listing record.

The offline batch command indexes reviewed component evidence once per inclusive UTC window. For each confirmed item use exact item-only matched paid medians, first SI, then HR_proxy, then other EU only for gaps. Identify the selected reference per part. Show the domestic subtotal independently. Show the combined scenario only if it uses proxies. Unknowns earn no assumed value. No qualifying payments yields no subtotal. Aggregate platform references and active asks may support clearly separate exploratory comparisons only.

For each scenario subtract the full PC ask from the priced subtotal. A strictly positive difference flags a gross comparison for review. Also show a stress scenario summing the individual lower quartiles only where all exist. This sum is not the portfolio's 25th percentile. Report singletons, counts and missing parts. Subtract the listed expense totals once and keep the full-cost result unknown if any category is missing. Even a positive modeled difference assumes sales at the input prices. Track unsold stock and payout delay separately. Do not equate this comparison with a whole-system resale estimate, a guarantee or realized profit.

## Risk observation v1

Record warning points separately from price evidence, hardware condition, expected margin and deal ranking. Points are experimental, never probabilities or findings of fraud. Do not suppress or promote alerts, quarantine listings or approve payment based on them. Recalculate from current evidence per revision. Retain all reasons and use the maximum in each family, then add across independent families and cap at 100. Do not encode one fact in several families.

| Family | Input and points |
|---|---|
| Provenance | unrelated_photo_reuse 35, copied_description 15, stock_only 10 |
| Specification | photo_mismatch 30, inconsistent_specs 15 |
| Pricing | low_price 10, extreme_price 20, cheap_inventory 20 |
| History | new_account 10 |
| Availability | pickup_refused 20 |
| Pressure | pressure 10 |
| Payment per route | external_payment_link 40, unprotected_advance 30 |

Each flag requires an evidence reference. Only use unrelated reuse after checking legitimate cross-posts. Generic templates, ordinary manufacturer images among real photos, a missing seller profile or shipping-only terms cannot establish deceptive behavior. Use pickup_refused only for demonstrated contradiction of offered pickup. Use a dated comparable set and document the reason for any price flag. A positive part-out gap alone earns no points. No fixed discount or account-age cutoff. Omit ambiguous flags, document unresolved clues. Do not treat disclosed damage as deception.

Report listing points and independent pickup and shipping totals. Add only the applicable payment family to each route. Flag any external payment link or required unprotected prepayment explicitly regardless of total. Never follow payment links. Retain safe alternatives as unverified options. Unknown or absent routes stay unassessed. Do not assume platform protection applies.

Bands are low observed 0–19, moderate 20–39, elevated 40–59, high 60–79 and critical 80–100. Mark checked only for completed description, photos, seller_history and comparables checks. For routes also require terms_checked. Report missing checks at every level. Below 20 with incomplete checks show insufficient coverage instead of low. Even complete checks cannot establish legitimacy.


## Reviewed listing lifecycle replay

The archive remains the source of truth. Reviewed JSONL sidecars at listings/YYYY/MM/DD/HHMMSSZ-lifecycle.jsonl link the original evidence; no separate production database or network dependency. Use original observation dates and precision on historical imports. Never count the same record as new supply because it was imported. Keep original evidence immutable while retained; superseded redundant data may be consolidated only under verified rolling retention.

Each event contains a stable physical item/selling-cycle key, marketplace source, source listing ID, direct URL, origin, kind, UTC observation timestamp, status and evidence reference. A second source alias requires reviewed link evidence on first sighting. The operator reconciles ambiguous identity or origin corrections explicitly; automatic fuzzy linking is not implemented. Retain configuration and other optional reviewed metadata without treating it as authenticated. Use active only for a checked observed active state; an unknown price may be blank. Historical snapshot asks and tentative model claims can be retained as labelled metadata; they do not establish active prices or verified payments. Statuses distinguish active, expired, withdrawn, sold_unknown, unresolved, fetch_failed and verified_sale. Verified payment requires actual amount and proof; sale date is optional for the ledger, and date-window valuation still requires it.

Replay to a frozen cutoff deduplicates identical source/time retries, refuses conflicting source identities or same-time events, preserves last successful observation independently of failed checks, and retains per-source ask changes. Conflicting cross-post dispositions or payment evidence require review; no sale amount is emitted for a disputed outcome. A later confirmed date may refine an otherwise identical payment without adding a transaction. The top-level status is last known, not a live availability guarantee; report last_success_utc and failed_refresh. Follow-ups include unresolved and active items in oldest-attempt order, along with conflicting or failed checks; verified sales and explicit withdrawals normally leave the queue. No follow-up result may overwrite a previous source observation.

Review and reconcile records before exporting existing resale/evidence/tracking CSVs. No automatic sale verification, production connector, scheduler execution or Markdown-to-ledger migration is claimed. Verify private writes and read-back before operational use. All test fixtures remain outside the private market evidence counts.


### Regional reference relevance v1

The additional ordinal field `reference_relevance` ranks eligible matched price evidence for Slovenian resale: 6 verified SI payment, 5 verified HR payment, 4 verified other EU payment, 3 checked SI ask, 2 checked HR ask, 1 checked other EU ask, 0 no eligible price. Component sales report this for each origin and the selected paid reference. The broader evidence output reports it per country and price type and the maximum eligible level for the cohort. It is not a probability, measured accuracy, arithmetic weight, valuation adjustment or deal score. Preserve the existing evidence_score ladder, paid-reference selection, sample counts, country series, uncertainty and risk indicators. Do not average ordinal levels or let asking prices override verified payments. Croatian similarity is an owner-selected prior to be evaluated against held-out Slovenian sales.

## Independent destination-market screens

`exits.py` evaluates mutually exclusive single-country exit scenarios, including SI, every observed matched EU market and explicitly supplied destination terms. `partout.py` retains its existing SI-reference fields and includes `destination_markets`. A German payment is direct German resale evidence, regardless of its Slovenian reference relevance. No pooling or transfer of country-specific costs. Require explicit access state and proof for feasible/unavailable routes, and complete route cost inputs and priced units before reporting an estimated net. Gross paid spreads and separately labelled ask-only spreads may prompt research; neither guarantees profit. A route with no positive spread or unknown evidence stays available for manual review. Unavailable routes cannot qualify as actionable review candidates but remain visible. `market_activity` records deduplicated latest states and observed active-item cuts in the reviewed window. Distinguish zero observed sale outcomes in a sample from no matched observations or unknown market coverage. Sold markers without amounts are not verified payments. Many active offers with no observed sales, persistent exposure or repeated cuts warrant manual scrutiny only when coverage supports that interpretation. No-sales alone cannot establish low demand, create a penalty or imply scarcity; no arbitrary threshold. No automated mixed-country allocation, compatibility planning, sale-speed model or alert dispatch is introduced.


## Current market ledger and archive separation

The private archive remains the source of truth; append observations or verified compact equivalents, then retire redundant raw material under the retention gate. Dated listings, lifecycle events, verified sale records, coverage logs, complete reports, frozen forecasts and raw provider snapshots remain separate. The [current ledger](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/main/ledger/current/README.md) is a replaceable, source-linked projection, with Git history preserving published revisions. Six priority category CSVs contain latest platform reference, published median and count-check status, reported sales count and quartiles, frozen baseline, previous comparable date and value, EUR/percentage changes and dated last usable reference. Missing or review-only observations have blank eligible reference values. No initial delta is manufactured. Exact source group/URL, method, basis, currency and window define comparable series; a changed definition starts a new series. Source group labels do not authenticate exact hardware. Maintain separate exact-cohort destination-market evidence, including asks, paid amounts, counts, follow-up, supply and costs when available. Model variants and countries remain distinct; platform counts are not verified unique sales or local supply. Use the [ledger contract](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/main/ledger/README.md) for staged refresh and coherent publication. The twice-weekly report summarizes material supported changes and links the current revision; hourly opportunities consume the last valid view without silently refreshing prices. This initial projection was materialized from frozen archive data; no scheduled execution or automated refresh implementation is claimed.


## Rolling retention

The owner-approved [retention contract](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/main/ledger/RETENTION.md) governs both archive and current ledger. Current views are replaced; older redundant source snapshots can be retired after preserving current/previous/last-usable references, frozen baselines, compact weekly metrics and provenance. Consolidate unchanged successful checks only if timing and sample denominators survive; retain price/status/identity changes, failures, unresolved cases, verified settlements, realized financial records and forecast evidence. Compaction requires a manifest and verified replay/comparison before replacement. Existing raw material is not removed by this design update. Git history continues retaining blobs; actual physical storage reduction is a separate task, not a force-push.

## Two independent scanner workflows

### A. Market Intelligence Scanner (valuation producer)

Own the unbiased market evidence sample, follow-up queue, sale reconciliation and publication of the versioned valuation ledger. Start SI (Bolha and Slo-Tech), then HR (Njuškalo and Bug.hr), then other EU countries; verify access rights and capabilities before any direct integration. Collect ordinary, expensive and cheap items, not just bargains. Track GPU/CPU exact variants in detail, RAM, PSU, cooler and motherboard cohorts, complete PCs and other hardware. Maintain separate ordinary prospectively selected and deal-selected samples; a lead discovered by B does not automatically enter the unbiased sample. Revisit tracked items, record actual changes, distinguish verified paid amount, seller-reported sold without amount, active, expired, withdrawn, unresolved and failed access. No sale inference from disappearance or last ask. Use existing lifecycle.py, evidence.py, resale.py and tracking.py. Apply risk checks to ordinary evidence as well. Publish dated source coverage, exact cohort, country, basis, window, counts, paid/ask statistics, trend anchors and gaps in the private ledger; keep aggregate platform context separate. Preserve last valid dated reference after failure. Produce market reports independently of opportunity notifications. Follow rolling retention.

### B. Opportunity Scanner (valuation consumer)

Search purchasable hardware broadly in SI and across EU acquisition countries; do not require a Slovenian resale match. Use generic category searches as well as model searches and reviewed title, text, specs, tags and permitted visual readings; preserve plausible ambiguous flagship PCs for review. Read a frozen, verified ledger revision at the start of evaluation; record revision, evidence cutoff, exact reference and acquisition snapshot in each review. Check availability, configuration, condition, transport, payment, seller risk and fees. Use existing discovery.py, risk.py, exits.py and partout.py; add assembly/inventory planning separately when validated. Compare standalone resale, complete PC resale, dismantling and feasible assembly as distinct alternatives for one acquisition, with destination-specific direct references (SI, HR and other EU), acquisition and exit costs, ROI, risk and timing where supported. Do not mix destination prices into an assumed local exit, multiply one purchase across routes, or use ordinal SI relevance as an EU deal penalty. Missing sales or price evidence is neutral and leaves estimated profitability unknown; credible leads stay visible for manual review. Ask-only gaps are exploratory. High observed stock without observed sales is a warning only with adequate coverage; no automatic volume cutoff. Keep risk indicators separate from financial evidence and owner-approved alert thresholds. Do not contact sellers or commit money. Share raw evidence and material changes with A through the existing archive; never promote the candidate ask into its own reference, rewrite the current ledger or count opportunity-selected observations as representative supply.

### Shared contract and acceptance

One source adapter per marketplace, common canonical item/source IDs, reviewed alias linking, normalized observation schema, cost logic and risk rules. Separate run IDs, selection purpose (market_sample, opportunity, followup), coverage, failures and output ownership. Both may use the same permitted retrieval/cache; don't fetch or count twice merely because both workflows inspect an item. A is sole publisher of validated valuation revisions; B consumes those revisions read-only, with independent assessment of fresh acquisition facts. Re-evaluation may use a later published revision without silently rewriting an earlier decision. A failure in either workflow must not corrupt or block the last valid output of the other. B must identify stale or unavailable references and keep uncertain leads reviewable. Report file/URL and actual evidence date, not just current run timestamp.

Before automation: test ordinary sample selection independent of price, sold-marker vs paid admission, relist/failed-access handling, exact cohort separation, frozen ledger read and stale/missing references, no self-comparison, no duplicate sale across scanners, country-specific exit with an unfavorable SI exit, cost gaps, ambiguous hardware, no threshold suppression of uncertain leads, retention/replay and independent failure recovery. Compare archived manual examples with offline outputs; verify source permissions and measured coverage separately. No scheduler modifications or new live adapters until the coordinated integration phase. Existing chat research jobs remain unchanged. Current Python modules are offline helpers, not two operational marketplace polling services.


### Offline workflow implementation v1

scanners.py exposes independent market and opportunity CLI commands over reviewed JSON. The market entry replays common lifecycle observations at a frozen cutoff; only explicit admitted selections enter references. Ordinary sample selection precedes observed terminal outcome; targeted verified sales are a separate purpose and do not inflate ordinary sample activity. Reconcile conflicting aliases and cross-post asks; unresolved or failed refreshes cannot produce a current eligible ask. Preserve review gaps, sample scope, risk checks, follow-up, evidence links and source archive revision. Exact hardware cohort fields and match proof required on admitted observations; undated payments remain outside dated price statistics. No random or representative sampling claim from supplied selection records alone.

The valuation JSON includes normalized rows and ordinary rows, country references, aliases and SHA-256 content revision. Consumer checks schema, digest, pinned revision, reference recomputation and nonfuture cutoff. Integrity verification does not authenticate evidence or guarantee full coverage. The consumer excludes its own canonical item and known aliases even if the acquisition ID has changed. Reconcile duplicate candidates; one purchase with separate reviewed routes. Candidate availability is last observed with age and recheck required, not live. An unresolved acquisition does not receive a positive spread screen; uncertain leads remain manually reviewable. Direct country scenarios reuse exits.py, with ROI only for complete supported conditional net and costs; missing sales does not penalize. Reviewed assembly is input-only (explicit final configuration and total outlay), not automated compatibility or inventory economics. No automatic ranking or notifications. Source adapters, machine-to-human ledger publication, atomic last-valid persistence/recovery, broader market coverage and automation remain pending. CLI stdout allows staging and verification rather than unsafe in-place replacement.


### Scanner operating specifications and marketplace qualification

The role-specific run procedures, input/output requirements, guards and completion checks are maintained in [Scanner A](scanners/MARKET-INTELLIGENCE.md) and [Scanner B](scanners/OPPORTUNITY.md). The [source trial](scanners/SOURCE-TRIAL.md) defines the evidence needed to assign a marketplace and particular capability to either workflow. One source can serve both workflows, one, or neither; source-specific assignments remain pending owner-provided marketplaces and actual listing tests. These specifications do not alter the offline executable, change alert thresholds or assert permission or live integration.


### Shared scanner risk visibility

Both scanners use risk.assess and risk.summarize_reviews. The new additive risk_summary identifies assessed items, flagged IDs, payment warnings by acquisition route and incomplete listing checks. Scanner A includes flagged_valuation_items (intersection of flagged IDs with admitted normalized evidence rows, not necessarily every row used in a price statistic). This makes suspicious evidence visible for admission review rather than silently deleting it. Scanner B retains full per-item and per-route risk observations alongside opportunity economics. Existing v1 weights, bands, reviewed admission, price and alert calculations are unchanged. No flags is not clearance; unassessed routes and missing checks remain visible per item. These are reviewed-input warnings, not automatic image analysis, scam classification or a calibrated probability. No schema-breaking change to valuation snapshots.


### Two-block resale presentation

resale_report.py adds deterministic reporting over existing exact-cohort evidence. The slovenian_market section contains SI and separately labelled HR comparator (pooled=false); eu_resale maps independent non-SI destinations, with HR also eligible as a direct exit, not an extra sale count. Observed paid/ask min-max, middle half, medians, counts and IDs stay separate; singleton is not a forecast range. The market input optionally supplies resale_estimates: kind and exact MATCH fields, country, quick/typical/patient scenario, price_low_eur, price_high_eur, days [low,high] or null, evidence_ids referencing admitted matching same-country price evidence, rationale and timing_basis when days known. These are reviewed uncalibrated judgments, not inferred probability or guaranteed prices. The pinned snapshot includes normalized estimates and reproducible reporting; older v1 snapshots remain readable. The opportunity consumer filters estimates whose supporting IDs are no longer eligible after self-exclusion and attaches per-unit evidence and country ranges. Complete known cost/access permits conditional single-unit estimate net range; observed quartile sums for multiple units are sensitivity only, never a portfolio prediction. Portfolio sale duration unknown. Existing ranking, median-based screen and financial policy unchanged. No automatic time inference or cross-country timing transfer. Real predictive validity remains untested.


### Bundle, desktop and condition discovery v1

The existing discovery review adds offer_hints, component_hints, condition_hints and multi_component_review from text fields and supplied permitted visual readings. These multilingual patterns are retrieval clues, not authenticated type, inclusion, condition or complete hardware identification. Multiple component-category clues can prompt review of a generic offer. A box mention is separate from sealed/open-box/used claims; conflicting and untested clues remain reviewable. The exact valuation cohorts already distinguish new_sealed, new_open, used_working, refurbished and faulty; unknown/untested is not an eligible working cohort.

The opportunity CLI accepts lifecycle kind=bundle as one acquisition; Scanner A retains the lifecycle but explicitly excludes bundle totals from standalone price statistics. For a reviewed desktop or bundle, optional candidate.contents includes at_ask boolean, inventory_complete boolean, review_proof, units and optional destination_terms. Each unit is a component resale unit with unique slot, inclusion (included/optional/excluded/unknown) and evidence. A confirmed included unit requires complete exact MATCH attributes, condition_proof and unique reviewed physical_ids (internal identifiers, not personal data or serial numbers). Reject overlapping physical units including a kit and its child. Optional/excluded units cannot contribute; unknown or unconfirmed included units remain unpriced; an incomplete inventory adds an unpriced remainder. A reviewed fixed-price purchase generates a part-out route without duplicate manual route entry. Bundles require this reviewed contents path for part-out; existing manually reviewed desktop routes remain supported. Use purchase ask once and existing destination cost/evidence checks. A partial confirmed subtotal can justify review; no full net estimate when units/costs/access are unresolved. Keep whole-system and part-out alternatives separate. Acquisition reviewed_condition/reviewed_box and per-unit resale reporting distinguish condition from claim. interesting_listing_ids is a derived list of existing positive spread review candidates, not an alert threshold. No automatic extraction of complete inventory from raw listings, no proof of real condition, no repair profitability model or marketplace permissions inferred.


The owner-selected [source roster](scanners/SOURCE-ROSTER.md) defines intended marketplace coverage, separate from verified integration capability. Slovenia targets Bolha, Vinted and Facebook Marketplace for both roles. Source locale is not transaction geography; cross-border Vinted evidence remains country-specific. Qualification, permitted access, and scope remain independent per source.


The expanded [regional roster](scanners/SOURCE-ROSTER.md) defines intended coverage for both roles by capability, not separate duplicate adapters per locale. Deduplicate cross-border storefronts and shared platform families by reviewed identity. Country remains physical/transaction geography, native currency and FX basis explicit. Auction bid/archived advertisement is not paid evidence. Only verified source capabilities can enter operational collection.


### Opportunity discovery beyond the core roster

Keep two complementary discovery lanes in Scanner B: repeatable search of the core regional roster, and open discovery of permitted third-party offers. Both feed the same reviewed acquisition/lifecycle schema, canonical identity, risk checks and pinned valuation consumer. Preserve discovery channel, source URL and original listing, observation date, actual origin and provenance; aggregator entries and cross-posts are not additional physical stock. Off-roster source identity must not itself block a credible lead. Individual evidence review can admit a one-off candidate; recurring integration requires source-specific qualification. Missing details stay unknown and do not become positive availability or net-profit claims. Separate off-roster coverage and unique yield from roster coverage. No new adapter layer, price/risk formula or geographic expansion implied by this policy.


### Opportunity history ledger v1

The standalone deal_history.py postprocessor consumes serialized Scanner B output and an optional previous history JSON; returns a staged replacement history and per-candidate historical comparisons. It does not write inputs, fetch sources or dispatch alerts. Preserve every reviewed acquisition with material evaluation revisions (including changed pinned valuation), original observed versus evaluated times, archive/valuation revisions, canonical/source identity, risk and compact destination-specific price/cost/timing evidence. Consolidate unchanged material revisions using first/last timestamps; source/risk/economic changes are retained. Historical comparisons use strictly earlier evaluated and observed matching country, kind, exact cohort and price-basis records, with reviewed aliases excluded and peer count deduplicated. A bundle comparison requires complete reviewed fixed-price included inventory and explicit acquisition price_basis. Unknown keys cannot generate historical price claims. Prior peer low/date, sample start, source, count, signed discount and previous own price are separate; a repeat at its own previous low is not a new record. A record is relative to reviewed history only, not market coverage. Per-destination paid and ask context preserves sample IDs/counts and complete-subtotal percent discount against route outlay; never treat it as net profit. Partial valuations have no full-reference percentage. Preserve reviewed price/time scenarios and unknown portfolio time; no automatic fast-sale prediction or timing cutoff. [Private contract](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/main/opportunities/README.md). Live history publication, older archive backfill, automatic compaction and outcome calibration remain pending. Existing scanner economics and alert policy unchanged.


### First-pass opportunity triage v1

Insert triage.py between broad discovery of permitted core/open sources and detailed Scanner B review. Independent offline CLI consumes reviewed rows (canonical listing ID, URL, observed_utc, source/listing_id, status/status_proof, offer_type/offer_proof, optional reviewed match and acquisition ask). Unknowns, access failures and incomplete identities remain reviewable. Reviewed nonoffers are excluded and terminal ads archived. Triage verifies the requested Scanner A snapshot once via scanners.verify and indexes exact item-only country/cohort references. Caller pins the current valid revision and may supply explicit max_valuation_age_seconds; unset or exceeded freshness limit prevents economic deferral and positive priority, rather than inventing a default. Snapshot age is not proof every source observation is fresh; include underlying evidence dates. Direct reviewed matches get lightweight potential gross value markers. Optional economic_review describes all_plausible_strategies_reviewed, all_plausible_destinations_reviewed, unknown_value_units, proof, and scenarios with strategy/country, reviewed units, proof and minimum_outlay_eur (at least ask). Optional unavailable_destinations needs reviewed proof. Derive price signals from country paid/ask maxima and admissible price-time estimate highs, never caller receipt numbers. The observed highest supported figure is not a guaranteed maximum or forecast. Defer only when complete covered alternatives and paid evidence support a nonpositive signal, no supported destination omitted, no unresolved units, no self-reference contamination and freshness established. Withhold an aggregate containing the candidate or its known source alias rather than allowing self-valuation; the detailed workflow can recompute exclusion more precisely. Output sorted detail_queue, per-listing decisions, evidence, markers, sample counts and revision age. Prioritize fresh positive gross signals, retain all unknowns. No automatic economic rejection, ranking weights, notification or collection adapter; first-pass decisions are separate from Scanner A's prospective sampling and from full history evaluations. File audit output with source-run coverage during integration. Full synthetic verification passed; live recall and performance not measured.


### Identification pilot findings (design constraints, not yet implementation)

The initial marketplace sample demonstrates the need for typed component candidates with source field/span, normalized candidate model, attributes, quantity, condition/inclusion, conflicting claims and unresolved attributes. Title/category/URL/specs/description/selected variation/linked model references and inspected photo readings remain distinct evidence. Manufacturer part numbers can disambiguate but must be corroborated. Do not treat manufacturer country as acquisition origin, installed parts as sealed, or seller benchmarks as independently verified. Whole offer condition and per-unit condition differ; modified and partially defective hardware must not enter ordinary working cohorts without reviewed treatment. Preserve quantity for RAM kits/storage, rated vs SPD speed, GPU suffix/VRAM/board, PSU model rather than watts, motherboard full model rather than chipset. Detect stale structured fields and reused URL slugs; unresolved conflicting configuration cannot be bound to price. Existing discovery.py stays retrieval-only until this capability is implemented/tested; no new extraction adapter authorized by public page visibility.


### Tiered identification and provisional supporting values (approved design)

Refine the recognition pilot: CPU exact model/suffix and GPU exact chip/suffix/VRAM are primary screening identities. Board partner and exact GPU board variant remain distinct attributes when known, and unresolved attributes cannot become an exact resale cohort. Supporting RAM capacity (DDR type/module count/speed if known), PSU wattage (brand/quality/certification if known), motherboard platform/chipset, storage capacity/type and cooler/case type may be partial. Missing exact supporting SKU must not prevent screening. Preserve inclusion, quantity, per-unit condition and conflicts. Scanner A will derive separate specification-group averages/ranges from reviewed country-specific evidence, with paid/ask populations, counts, dates, currency/basis and group definition explicit. Do not pool incompatible conditions, DDR generations or PSU quality categories as though equivalent; if known fields cannot support a group, keep unknown. Scanner B consumes the pinned groups as provisional manual-review context only, separate from exact matched subtotal; show any combined preliminary range as partial/conditional and never treat it as confirmed proceeds, supported net or a reason for economic deferral. No invented blanket prices or group-to-exact admission. Wattage does not establish safety, quality or compatibility. Exact unit identity and costs remain required for the existing final matched valuation; assembly compatibility remains a separate check. This is a design change, not a new implemented estimator.


RAM grouping invariant: DDR4 and DDR5 form disjoint reference populations, including equal-capacity kits; other generations remain separate too. Unknown generation cannot select either price group without independent evidence. Runtime estimates must be derived exclusively from pinned, reproducible market research with dated provenance. No fixed supporting prices, per-GB tariff, assumed DDR premium or static fallback table. Synthetic fixtures verify calculations, not real prices. Missing group evidence leaves the unit unpriced and the offer reviewable.


### Shared catalog recognition v2 — implemented seed

The JSON catalog groups manufacturer-linked desktop CPU model names and GPU reference model/VRAM options; no price fields, exhaustive coverage claim or board-level SKU mapping. recognition.load_catalog validates basic identity/provenance, builds normalized aliases by family/grade and bare token, caches one revision for the process, and records the SHA-256 of catalog bytes. Restart a run after changing the catalog. recognition.recognize_fields accepts redacted field/text pairs; model-shaped token extraction looks up generated aliases rather than creating new model identities. It preserves raw spans, competing candidate IDs, explicit or missing VRAM, unresolved suffixes, shorthand/bare aliases, mobile context, multiple model/VRAM warnings and cautious comparison/optional/condition cues. Multiple claims may be legitimate in a bundle, not automatic fraud or a contradiction. RAM claims use nearby RAM/DDR context and total/kit arithmetic; generation is explicit only, conflict remains unknown. PSU-labelled watts are distinct from unbound wattage; no implied quality or compatibility. GPU reference options are catalog facts, not actual installed memory or board verification. Every claim has manual-review/unknown inclusion and condition; recognition output is not resale.MATCH. Existing discovery.review attaches recognition to title/description/tags/specs/terms and supplied readable photo evidence, preserving prior hint and snapshot digest semantics. Scanner B receives it through existing discovery output when provided; Scanner A can reuse the same helper during reviewed import, not an automatic admission path. The catalog is additive and no financial or source policy changed. Remaining: more verified coverage, exact market SKU crosswalk, selected variation/inclusion resolution, spec group references and independent holdout. CI full suite 118/118; synthetic verification is not marketplace recall.
