# Market research guide

The [private archive](https://github.com/giorgioherma/Gs-PCPUMS-Data) holds research by date. Repository access is required.

- [Market reports](https://github.com/giorgioherma/Gs-PCPUMS-Data/tree/main/reports) contain analysis, dated benchmarks and forecasts.
- [Listing observations](https://github.com/giorgioherma/Gs-PCPUMS-Data/tree/main/listings) separate whole PCs and components, including ordinary comparables and excluded offers.
- [Scan logs](https://github.com/giorgioherma/Gs-PCPUMS-Data/tree/main/scans) document access, coverage, duplicate decisions and failures.

The [first review](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/main/reports/2026/12/14/1508Z-market.md) uses evidence through 15:07 UTC on 14 December 2026. Preserve issued forecasts and append outcomes by ID. The four-row CSV here is a frozen audit fixture. Never import it as additional stock.

## Source limitations

[Slo-Tech classifieds](https://slo-tech.com/forum/20) provide public titles, asks and individual threads. A paginated index changes over time. Use thread links. Views do not identify buyers. No automated access permission or closed-sale feed established.

[Bolha expiry](https://www.bolha.com/help/stik-in-pomoc/osnove-portala-bolha-com/potek-veljavnosti-oglasov-cid58) indicates most ads expire after 30 days. [Deletion guidance](https://www.bolha.com/help/stik-in-pomoc/nekaj-ne-deluje-kot-bi-moralo/zakaj-se-moj-oglas-izbrise-namesto-deaktivira-cid73) documents other removal reasons. A missing ad has unknown outcome. [Terms](https://www.bolha.com/info/disclaimer) reviewed in part. Automated collection rights and realized-price access remain unresolved.

[Slo-Tech rules, classified ads](https://slo-tech.com/ostalo/pravila/) allow deletion after one month and specify eventual removal. [Bolha describes saved searches and email alerts](https://www.bolha.com/help/o-nas/o-portalu-bolha-com/bolha-com-z-vami-ze-20-let-cid362). These can support discovery but cannot establish full coverage or sales. No alert was activated. Neither source has a verified automated collection route in this audit. Preserve permitted minimal observations, avoid contact data and record cache age separately from review time.

[Kleinanzeigen help](https://hilfe.kleinanzeigen.de/hc/de/articles/17102975598492-Ich-m%C3%B6chte-automatisch-neue-Suchergebnisse-zu-meiner-Suche-erhalten-Wie-richte-ich-das-ein) describes native email notifications for matching new ads. No native alert was configured. Actual delivery time and public search lag are unmeasured. Fast sale of attractive listings remains a hypothesis.

## Interpretation

Observe Slovenian exits independently of foreign purchase opportunities. Multiple GPU options in a single PC do not establish separate stock. Repeated snapshots and possible relists need reconciliation. An expired page with checkout controls remains expired. A failed retrieval leaves the previous observation intact. No sale follows from either event.

## Manual review evidence

[Historical review index](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/main/review/2026/12/14/1519Z-index.md) groups source links and observation history. The initial sample cannot calibrate a daily cutoff. Use recent Slovenian transactions for selling speed, matched on price, condition and configuration. Separate inquiries from sales. Preserve unknown speed when sales are scarce and review below-cutoff samples to detect missed deals.

## Completed component sales

[Initial private register](https://github.com/giorgioherma/Gs-PCPUMS-Data/tree/main/valuations/2026/12/14) contains reference tables, local evidence limits and title-level condition examples. [HWIndex methodology](https://hwindex.de/methodik.html) distinguishes auction and fixed-price records from hidden negotiated prices. Its German platform groups do not certify individual dispatch country, warranty or homogeneous condition. Capture collection dates and measurement windows. Keep posted prices separate even when an ad is marked sold.

## Ongoing sales

[Private baseline and evidence log](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/main/sales/README.md) defines matched weekly comparisons. Collection includes ordinary unsold items. Distinguish reliable price observations from timing guesses. Keep platform-only sales benchmarks separate from confirmed domestic and EU amounts. A missing local sample cannot establish weak demand.

## Twice-weekly evidence pilot

Use Europe/Ljubljana for delivery at 16:00. Use UTC for measurement. On Monday close the preceding Monday through Sunday. On Thursday compare Monday through Wednesday with the previous Monday through Wednesday. Both windows end at 00:00 UTC on issue day, exclusive. Thursday is provisional and overlaps the next Monday. Never add editions together. Keep the first comparable complete week fixed. Show missing comparisons explicitly. List newer leads and later confirmations separately.

### Repeatable collection

1. Start with Bolha and Slo-Tech. Repeat the same permitted local-language searches, filters, order and depth. Record query, collection time, cache age if available, pages or results examined, exclusions, inaccessible pages and changes in coverage. Retain the full eligible sample in that scope. A search snippet alone cannot confirm availability. Report indexed samples as partial.
2. Follow RX 9070 XT, RTX 5070 Ti, RTX 3070 and RX 6700 XT separately as loose cards and in complete PCs. Keep exact variants separate within models. Continue the flagship desktop watch independently. Include ordinary and expensive offers. Revisit unresolved items in oldest-check order and record the backlog. Add fresh entrants each edition. Rotate through thin supporting-part categories, retaining ordinary observations. Keep expansion samples separate until comparable.
3. Repeat matching in Croatia as the preferred foreign resale reference, and in Italy including Trieste, Austria, Germany and accessible additional EU acquisition markets. Record origin, pickup feasibility and delivery basis. Compare local alternatives. Keep platform aggregates and new retail context separate from matched transactions.
4. Reconcile hourly records before filing. Use source and ID, then cross-check configuration, location, wording and permitted photos for relists. Link possible duplicates, withhold ambiguous repeats from independent counts. Track one latest eligible ask per physical item per window, preserving all revisions. Count a payment once. Separate newly observed stock from newly posted stock. A failed fetch has no price or disposition.

### What each edition must show

- Coverage by source, unique items, new and revisited counts, confirmed cuts among comparable revisits, explicit withdrawals, sold markers without amounts, confirmed payments and unresolved cases. Separate stock at cutoff from events during the window. Show known prices over all independently confirmed sales. Show missing follow-up over the full tracked cohort. Do not equate either ratio with demand.
- Paid median, quartiles and n by matching group alongside a separate asking series. For paired listings measure the original ask minus actual payment on the same price basis. Show matched changes from prior and first eligible windows. A single observation is provisional. Record unknowns where matched evidence is missing. Preserve unsuccessful outcomes and time still on market. Compare exact selling times only for dated events with known starts.
- For each route (component resale, assembly, dismantling), show supported net receipts, capital tied up and time to cash. Charge inventory at its foregone net resale value for route comparison. Include acquisition, travel or shipping, payment and selling fees, taxes, testing, repair, missing accessories, packing and return exposure once. If exits are uncertain, show required receipts to break even plus named unknown costs. Unsold parts are inventory, never cash.
- Link evidence, explain contrary signals, resolve due forecasts and state the next evidence gap. Preserve late information outside the original cutoff. After four complete weeks audit coverage, new verified payments per source, missing follow-up, relist errors and forecast accuracy against simple baselines. Do not enable scoring on elapsed time alone.

### Price evidence in both editions

Apply [price evidence levels](ARCHITECTURE.md#price-evidence-levels) to matched components and whole desktops. Search Slovenia first, Croatia next as a regional comparator, and collect other EU comparisons even with domestic matches. Display matched HR paid/ask samples and actual selected source; never mix Croatian prices into the local series. Display the level and strongest n beside separate country ranges for asks and payments. Also report reference_relevance v1 (0–6) per country and price type, labelled ordinal relevance, not measured accuracy. Keep Croatian and other EU references distinguishable and test their forecast errors against later Slovenian payments. Report missing searches and unresolved sales. Preserve lower-level evidence for studying negotiation and foreign pricing. Keep scoring independent of alerts.

### Whole PC screening

Search mainstream and flagship, AMD, NVIDIA, Intel, office, gaming and workstation desktops, generic and misspelled titles. Follow the [part-out method](ARCHITECTURE.md#whole-pc-part-out-screen). Retain fails and partial matches. Show source IDs, age, confirmed parts, unpriced items, domestic subtotal, EU fallback, ask, signed gaps, costs and missing checks. Keep tentative market context separate. Preserve the independent early flagship review.

### Beyond-title coverage

Sample categories without model terms, alongside targeted queries. Count unique detail opens, inspected galleries, blocked or unreadable images and unresolved backlog per source. Attribute incremental finds to the first qualifying channel in title, description/specs/tags, then actual visual inspection order. Keep uncertain clues separate from confirmed inclusion. Do not count thumbnails listed in text as inspected photos. Compare the same sample across channels before claiming improved recall.

### Warning audit

Apply [risk observation v1](ARCHITECTURE.md#risk-observation-v1) to opportunities and a rotating ordinary comparison sample. Record UTC revision, marketplace ID, evidence references, checks completed and missing, per-route warnings, points and reasons privately. No seller identities, payment details, serial numbers or copied images. Keep alert decisions separate. Distinguish independently confirmed fraud, successful transactions, corrected misunderstandings and unresolved outcomes. Delisting alone resolves nothing. Review misses and false alarms by rule and coverage. Report counts and selection bias before considering calibration.


## Croatia reference-source pilot

[Njuškalo hardware categories](https://www.njuskalo.hr/graficke-kartice) expose public ads. [Advertising rules](https://www.njuskalo.hr/help/kontakt-i-pomoc/njuskalo-osnove/pravila-oglasavanja-cid386), [sold marking](https://www.njuskalo.hr/help/kontakt-i-pomoc/njuskalo-osnove/kako-oznaciti-oglas-kao-prodan-cid247), [deactivation](https://www.njuskalo.hr/help/kontakt-i-pomoc/njuskalo-osnove/kako-deaktivirati-oglas-cid55) and [deletion reasons](https://www.njuskalo.hr/help/kontakt-i-pomoc/nesto-ne-radi-kako-treba/zasto-se-moj-oglas-brise-umjesto-da-se-deaktivira-cid73) reviewed on 14 December 2026. A sold marker is a status claim, not evidence of payment. Inactive ads may be renewed. No verified closed-price feed or automated access permission established.

[Bug.hr component classifieds example](https://forum.bug.hr/forum/topic/prodaja-komponente/prodaja-graficke-kartice-rx-9070-druge-kompone/314411.aspx) shows seller-updated sold annotations alongside asks. Such figures stay out of verified-payment samples unless the final paid amount is independently established. Investigate permitted repeat access and separate public discussion from actual transaction evidence; do not copy seller identifiers or contact details. Test Slovenia/Croatia matching by exact cohort and report source coverage and all failures. The preferred reference rule concerns resale research, not a restriction on acquisition countries.

## Lifecycle collection

Maintain the [reviewed replay](ARCHITECTURE.md#reviewed-listing-lifecycle-replay) sidecars with dated runs, including ordinary comparables and failures. Recheck oldest pending URLs as permitted; if a search-only or stale snapshot cannot establish active status, record unresolved with its historical ask as context, not a live price. Link explicit status and sale evidence. Keep direct URLs and historical Markdown records. Reconcile cross-posts before counting. Report queue size, attempted versus successful follow-ups, failed refreshes, disputed outcomes and verified payments separately. The first scheduled run and read-back require independent verification.

## EU resale and supply versus observed sales

Report potential resale in each feasible EU destination independently of the Slovenian-reference hierarchy, including markets with higher supported net receipts than Slovenia. Compare like-for-like units, costs, access and evidence windows; ask-only spreads are exploratory, never verified profit. For each matched cohort report reviewed active count, verified payments, sold markers without amounts, expired/withdrawn/unresolved records, observed reductions, follow-up coverage and duration when available. No matched observations are unknown, not zero sales. A small or absent supply with no observed sales is ambiguous; abundant comparable listings and no observed sale outcomes under adequate coverage, especially long exposure or price cuts, is a warning for owner review. Do not infer demand or shortage from absence alone, or automatically discount/reject offers. Keep plausible opportunities visible even with incomplete data.


## Current ledger and report presentation

[Open current ledger](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/main/ledger/current/README.md) · [Refresh and metric contract](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/main/ledger/README.md). Keep source observations or verified compact equivalents in the dated archive; maintain a compact dashboard and separate detailed category tables for GPU, CPU, RAM, PSU, coolers and motherboards. Prioritize individual GPU/CPU models and exact variants; supporting parts use appropriate specification cohorts, with broad provider groups labelled context only. For each matched country/cohort report paid median and middle half, verified count, observed ask range, active count, sale markers without amounts, expired/unresolved outcomes, cuts/exposure, baseline and previous comparable price changes, evidence dates and coverage where established. Unknown is neutral, not low demand. Keep new retail and platform benchmarks separate. Compare independent destination exits regardless of SI relevance. Each market edition should report meaningful changes, shortages or oversupply only when supported, opportunities, uncertainty and due forecasts, linking the full new ledger revision and archival evidence. Avoid repeating static tables or inventing movement when only one snapshot exists. Retain the last valid view on failed refresh; do not disguise stale values as new data.


Use [rolling retention](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/main/ledger/RETENTION.md) to avoid repeatedly storing full unchanged datasets. Preserve weekly trend points, evidence counts, coverage and important changes; retain unique source evidence and all verified transactions. A missing or failed refresh cannot displace the last usable reference. Do not invent continuous availability from repeated checks. Report compaction failures and storage growth separately.

## Independent collection purposes

Follow the [two-scanner contract](ARCHITECTURE.md#two-independent-scanner-workflows). Market research collects ordinary comparable listings and follows their outcomes independently of attractiveness, SI first, HR next and other EU in parallel as feasible. Record selection purpose and follow-up denominator. Opportunity discovery collects purchasable leads across EU, using the last verified valuation revision; it may contribute evidence but must not contaminate the representative market sample. Deduplicate observations across both workflows, preserve verified sale and reported sold distinctions, record separate coverage and failures. Twice-weekly reports consume valuation output; deal notifications consume opportunity output. Collection cadence will be set during coordinated automation integration.


### Reviewed scanner input pilot

The market CLI distinguishes prospectively selected ordinary items (market_sample) and targeted verified payments (sale_research). Supply and observed outcomes describe only the admitted ordinary sample; report excluded and pending cases through gaps and lifecycle follow-up, never assert market-wide demand. Keep source coverage and selection proof, cohort match proof and admission proof. Targeted sales are valid price context only when exact and dated; reported sold without amounts stays separate. The opportunity CLI consumes a pinned reference snapshot and separate acquisition evidence; known self-comparisons removed. Maintain SI-first research and HR comparator preference while retaining independent direct EU destination values. The existing ledger is not automatically refreshed by this CLI. No new source permissions or marketplace data were established in this implementation.


## Marketplace scope qualification

Use [SOURCE-TRIAL.md](scanners/SOURCE-TRIAL.md) for each owner-provided marketplace. Test ordinary comparables and completed-sale evidence independently from fresh acquisition discovery. Inspect real listings, status semantics, price and detail access, repeatability, permissions, buyer terms and coverage. Record concrete examples, counters, access failures and unknowns before defining scanner assignments. No fixed source roster or scope is implied by previous exploratory research. Keep full observations in the private archive and conclusions here. The two operating specifications are [Market Intelligence](scanners/MARKET-INTELLIGENCE.md) and [Opportunity Detection](scanners/OPPORTUNITY.md).


Use the shared scanner risk_summary in each research edition and opportunity review. Examine flagged_valuation_items against source and admission evidence; document corrections or unresolved doubts without automatically excluding a price because of points. Report payment warnings and incomplete checks separately. Source trials must establish which clues can actually be checked, record counterexamples and avoid false claims of clean coverage. The offline implementation does not independently retrieve or inspect external images, profiles or payment pages.


For resale reporting, show two sections: SI with HR comparator beside it (independent paid counts, ranges, ask-only and reported-sale context); EU independent destinations. A Croatian or other EU direct sale is not a Slovenian sale; no pooling. Report observed paid and asking ranges, then reviewed estimated price/time pairs (quick/typical/patient when support exists). Rough days are acceptable with evidence basis; no automatic faster/slower assumption, fixed discount or probability. Unknown timing remains neutral. Capture actual posting, price changes, disposition and follow-up to assess future price/time forecast errors; preserve unsuccessful cases. No timing estimates transferred across countries. See private ledger/README.md reporting contract and resale_report.py.


During marketplace qualification, test recognition of generic complete PCs, component bundles, mixed lots, RAM kits and optional configurations. Include boxed used items, claimed new items, sealed/open-box, refurbished, defective and untested examples. Capture exact condition and packaging separately; evidence of defect is not evidence of fraud. Do not admit whole bundle receipts as component payments. Preserve condition-specific paid and ask evidence, unknowns, inclusion and condition proof, and source coverage. Measure correct included-unit/condition identification and missed leads against the same independently reviewed sample; no claimed recall from synthetic tests.


## Slovenian source selection — 14 December 2026

[Selected roster](scanners/SOURCE-ROSTER.md): Bolha, Vinted and Facebook Marketplace. Preliminary indexed examples demonstrate cross-category PC discovery on Bolha and sold-marked GPU pages plus bundles/desktops on Vinted. Sold marking is not proof of actual settled amount; foreign listings on Vinted.si must not enter SI evidence without geographic proof. Facebook help access was blocked; official partnership docs do not establish authorized general search access. [Private evidence note](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/e518e402c10a70dab18fe34ad6644460075ab700/scans/2026/12/14/slovenian-source-roster.md). All three require full qualification. Earlier Slo-Tech research remains available but is not part of the selected primary roster.


## Regional source roster — 14 December 2026

[Expanded roster](scanners/SOURCE-ROSTER.md) covers Croatia and representative EU regions. [Private preliminary desk research](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/8aee201c0f741c3272520f003a854fd0820030ea/scans/2026/12/14/european-source-roster.md). eBay Product Research documents actual sold prices including accepted Best Offers for Seller Hub users; eligibility, access and allowed extraction are untested. Croatian hardware forums, auctions, classifieds and regional sources are qualification targets, not verified feeds. Separate SI/HR resale, independent EU destinations, item/delivery price basis, FX and fees; measure source yield and compare against logistics cost. No current paid amounts or new eligible reference evidence established by roster research.


The Opportunity Scanner roster is nonexclusive. Investigate public specialist classifieds, forums, dealer outlets, clearance/returns, refurbishers, auctions and surplus/liquidation listings beyond named marketplaces when relevant. Trace aggregators to originals and record individual access, seller/business provenance, exact condition, quantities, fees, tax/shipping terms and timestamp; do not claim a current sale from indexed advertisements or auction bids. Apply the same evidence/risk safeguards. Keep off-roster opportunity-selected observations separate from prospective ordinary market samples; independently verified payments may enter the existing targeted sale-research pathway after review. Evaluate incremental unique yield and coverage before adding recurring sources. No current source evidence or source permission established by this scope decision.


Historical acquisition asks from the opportunity-selected sample are a separate series from ordinary market evidence and actual resale payments. Use the private [opportunity history](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/main/opportunities/README.md) for comparable reviewed acquisition record lows with unique peers, observation period and source links. Keep original as-of valuation context rather than replacing old estimated margins with today's prices. Report signed discount against matched paid references separately from ask-only context and net ROI; include known costs, sale counts and reviewed price/time ranges. Unknown timing is neutral. Record realized purchases and sales in the transaction archive for later forecast error analysis, including unsuccessful cases.


For opportunity trials collect broad category and open-source discovery before triage. Use the same reviewed candidate sample to measure observations, unique reconciled listing IDs, explicit exclusions, terminal archives, conditional economic deferrals, retained leads, detailed reviews, access failures and unique valuable finds. Audit some excluded/deferred records independently of their initial decision to detect missed deals; preserve condition, bundle/optional price and country-specific counterexamples. Do not equate provider category counts with unique stock or observed rejection rate with market coverage. Use the pinned market valuation revision and evidence dates for gross screening signals; no new valuation from deal-selected asks. First-pass filtering is offline verified only; actual source trial measurements and permission qualification remain pending.


## Component recognition pilot — 14 December 2026

[Private evidence and sample review](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/df6148726e01b28d911090b3213928b7be47dae4/scans/2026/12/14/component-identification-pilot.md). 13 readable original-page representations across Bolha, Njuškalo, Willhaben, Kleinanzeigen, eBay, Allegro Lokalnie, Bazos and Vinted; 2 direct Subito failures, Facebook blocked. Two category pages, three image retrieval attempts (one readable GPU label, one too-small diagnostic screenshot, one failed). Targeted examples, not population coverage or independent accuracy evaluation. Generic titles hide high-end parts, specs and URLs may be stale, variant selections need bound prices, bundle claims need per-unit inclusion/quantity/condition. Current MODEL regex isolated check on 14 fragments identifies CPU and compressed GPU syntax gaps plus partial board/PSU/RAM/storage identification. Bolha clause 168, Kleinanzeigen §5 and Willhaben terms require further authorization review; eBay Browse API officially supports item/variation discovery but production eligibility untested. No confirmed new sales, resale reference prices or active opportunity claims; source-level follow-up and permissions remain open.


Owner prioritized exact CPU/GPU recognition and specification-based supporting values. Research RAM groups by capacity and known DDR generation/module count and PSU groups by wattage and known quality/condition (other supporting components where evidence permits). Preserve group definitions, sample count, arithmetic average/range or median as explicitly labelled, dates, country, condition, item/delivered basis and paid versus ask separation. Do not infer DDR generation from capacity, PSU quality from wattage or a new condition from packaging. Group estimates remain provisional and do not enter exact-cohort statistics or replace exact prices; unsupported groups stay unknown. Test against the same reviewed listing sample and record manual-review requirements. No group estimates calculated in this checkpoint.


Maintain independent DDR4 and DDR5 series at each observed capacity, country and condition, with kit attributes where known. Do not combine generations or infer a price premium. Publish only evidence-derived ranges/averages, dates, counts and paid/ask basis; refresh from reviewed research and retain prior dated values for comparison. No predetermined RAM or other component prices. Unknown generation or unsupported reference remains unpriced.


Catalog seed uses manufacturer reference families: NVIDIA GeForce comparison, AMD processor/graphics specification tables, Intel processor and Arc product families. Curated 146 desktop model names, 75 CPUs and 71 GPU models; reference VRAM options do not establish listed unit configuration. Individual board/OEM/mobile variations and older models are not comprehensively enumerated, and source-family links are not individual specification audits. The catalog contains no prices. Recognition regression inputs are synthetic or paraphrased from prior pilot failure cases, not new market observations. Next independent holdout must measure full-model and attribute candidates from title/detail/inspected photo evidence, false positives and unresolved variants; keep explicit DDR generation, kit quantity, wattage context, conflicting claims and source limitations. Supporting prices remain exclusively dated Scanner A reviewed evidence; no new valuation references were admitted.


Collect PSU price observations by rated wattage and reviewed quality, report median and range rather than assuming a constant PSU price. Keep RAM brand strata within DDR generation/capacity and known module configuration; unknown brand is possible lower value, not a predetermined discount. Collect independent case/cooler prices, including broad type-unknown comparison context; do not assume working condition/inclusion from omission. Existing admitted standalone component observations may now receive dated reviewed supporting_annotations for reproducible group references. No new observations or group prices have been collected in this implementation checkpoint.


## Supporting-component source pilot — 14 December 2026

[Private evidence](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/4f091eaca407ba8a94241223e6331646082b3a68/scans/2026/12/14/supporting-market-pilot.md). 24 targeted item-page attempts, 21 readable, 3 failed, SI/HR; no confirmed payments, no photos checked, seven terminal representations and one bundle not admitted. Mixed cache ages and unresolved permission/condition, sparse targeted sample; descriptive ask medians are not representative or production references. A PC holdout has exact model claims and RAM/PSU specifications, but omitted supporting details. Existing group estimator required exact SKU even for a clear supporting specification; separate reviewed group-only admission now implemented, preserving country/condition/basis/paid/ask and exact-cohort separation. No actual price admission or ledger refresh. Obtain permitted dated observations, then independently run holdout and verify group coverage.


Owner-approved research refresh cadence: market reference sources refreshed weekly using permitted mechanisms; twice-weekly reports retain original delivery cadence and distinguish newest valid reference, incremental evidence and stale/failed sources. Record source observation and cache/retrieval times, compare only eligible windows, preserve prior valid values when refresh fails. Hourly acquisition checks are independent and cannot make deal-selected asks into ordinary market evidence. No new observations or prices in this checkpoint.


Discovery and valuation baselines are independent. Use initial broad public research of core markets, then hourly new/unseen discovery; weekly market-reference refresh remains independent of deal searches. Preserve public indexed/cached evidence as dated context with uncertainty, not independently verified current availability or paid amounts. Do not require full source integration for individual public research. Validate provider IDs/order and record per-scope coverage, overlap, promoted/relisted and delayed items. No assumption numeric IDs represent creation order. The initial private discovery seed from existing archives is partial, not market stock or a new price admission.


Incremental index now supports source-namespaced provider IDs and scoped checkpoints over reviewed discovery batches. In core market trials record actual public search scope, newest sort or alternative order, promoted repeats, delayed/lower-ID unseen results, partial traversal and failure; never invent chronological thresholds or mark complete from one known row. The existing private seed is archive-derived; no new listing collection, live baseline completion, or price admission in this implementation checkpoint.


[Initial discovery baseline first pass](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/37e810262b69a20a23ff721157a9e10c0f105e1a/scans/2026/12/14/initial-discovery-baseline.md) covers selected public listings in Bolha, Njuškalo, Willhaben, Kleinanzeigen, Subito, Vinted, eBay and Bazoš CZ, plus failed Facebook scope. 53 new observed identities, 112 combined archive/new records, 110 stable IDs. Category and detail cache dates differ; collection-end time is not source observation time. Recently dated ads include lower numerical IDs; promoted rows and stale URL slugs reinforce opaque ID use. 12 partial scopes, one failed, no complete coverage or actual payment verified. Individual public research continues within source restrictions; no invented prices or additional discovery gates.

### Sale marker follow-up pilot — 14 December 2026

[Private dated evidence](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/d04bb2d6c0f81e3bba2c57a330ebc7ead9280115/scans/2026/12/14/221439Z-sale-followup-pilot.md): seven original-page identities (four revisits, three targeted discoveries) on Bolha/Njuškalo, six explicit sold headings, one inactive/expired ad, zero independently verified payments. Sold headings can coexist with expiry footers and checkout controls; explicit sold status is evidence of reported disposition, not settlement. Protected payment in progress can fail. The previously archived expired RTX 3090 PC now shows a sold marker in a retrieved representation, but cache age prevents dating a transition. Follow ordinary comparables prospectively, separately from targeted sale markers and verified-price research. Preserve price/status history, cache limitations and contrary evidence. No market-wide sale-rate or price claim.

### Sale-first research priority

Sale-first research priority: within a matched geography/condition/cohort, verified paid outcomes are the strongest price evidence; explicit sold markers with traceable last asking price are the strongest non-payment price proxy, and sold markers without price are direct reported-disposition evidence. Prefer these over ordinary active asks for qualitative valuation judgment and research effort. Distinguish source-reported sale from verified settlement; sold-associated asks remain historical asks, not actual paid amounts or guaranteed realizable prices. Pending/reserved is weaker; expiry/disappearance/failure is inconclusive. Keep independently selected unsold listings and coverage denominators for liquidity analysis. No inferred negotiation discount, numerical weights, pooled country series, or automatic deal gate.
Lead research with matched paid outcomes, sold-associated asking-price ranges, explicit marker counts and observed follow-up; active supply and price reductions provide supporting context. Preserve separate SI, HR and independent EU market evidence and actual observation dates.

### Sold-associated series v1 — implemented

Use verified payments first; report the two separate sold-associated ask series (pre-marker last ask with supported source chronology, displayed ask on the explicit sold page) as the strongest non-payment proxies, then active asks. Each series has exact country/cohort, n, range, median, quartiles, observation dates and linked evidence; singleton provisional. Count a canonical item once per series, not two sales when it has both prices. Do not assume negotiation discount, actual event date or representative demand. The actual archive replay retained six markers but zero admitted proxy prices because reviewed admissions remain pending. Next obtain matched, reviewed actual records, preserve provenance and validate against future payments. No prices or new forecasts established by the code tests.

### Sale-first market presentation checkpoint — 14 December 2026

Scanner A's versioned resale report now exposes the existing two distinct reviewed sold-associated ask series between verified payments and active asks, including proxy-only cohorts/countries and unique proxy-item counts. This is presentation only, not a sale-price estimate or admission into economic references. Retain marker observation dates (not sale dates), evidence IDs, gaps and risk separately. Actual archive replay and external ledger/report publication remain pending. Parallel source research independently published [supplemental coverage](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/bd75ad7d39168ca202f6495bdb8caad5fb3ad811/scans/2026/12/14/223113Z-market-coverage.md): report states 147 pending records, 145 stable IDs, 23 attempted scopes (22 partial, one failed), no complete traversal or verified payments; Tradera winning-auction price is reported outcome, not verified settlement. Primary agent has read the report and index but not yet independently replayed that expansion. Keep ordinary prospective samples separate from targeted outcomes and do not infer price/availability from cache.
