# Marketplace assignment and scope trial
Status: template, no marketplace assignments decided by this document.

The owner will supply marketplaces for investigation. Test each independently before assigning it to Market Intelligence (A), Opportunity Detection (B), both or neither for a specific capability. Source assignment is not a permanent exclusion of a market segment. Respect terms, permitted access, rate limits and privacy; never bypass authentication, CAPTCHA or anti-bot controls. Prefer official interfaces and authorized access. Public visibility alone is not authorization for repeated automated collection.

## Record per marketplace
- Name, official URL, country/market coverage and trial UTC date; source profile revision; terms/permission references; permissible acquisition method and constraints (manual, authorized API/feed, saved search, public research where permitted, blocked or unresolved).
- Available categories, search/filter/order, language, pagination, stable listing IDs/direct URLs, posting date/age, visible asks/currency, physical origin, seller classification, condition, exact description/specs, images and access limits.
- Active/inactive/expired/withdrawn/sold semantics, reported sold versus actual paid amount, completed-sale history, ability to recheck the same ID, relists and reductions. Document actual examples and counterexamples.
- Purchase/dispatch coverage, pickup and delivery destinations, buyer protection, fees, payment, returns/warranty and seller eligibility where available.
- Separate scanner A test: prospectively selected ordinary sample, targeted sale evidence, matched hardware cohorts, repeat follow-up and status/payment accuracy; counts per category, unique IDs, checked/blocked, reported sold, verified paid, unresolved, known dates, gaps and selection bias. Do not infer sale from expiration.
- Separate scanner B test: fresh/category/generic/model discovery, listing detail and accessible galleries, description/visual incremental finds, coverage and freshness, material price changes, availability/terms, dedup and ambiguity, viable route evidence. Compare same reviewed sample across discovery channels; no measured recall without a known denominator.
- Record evidence URLs, observation timestamps, queries, sample sizes, access/fetch failures, stale snippets, false matches and limitations. Keep broad observations in private archive, no copied personal data.

## Capability matrix (fill after actual trial)
| Capability | Verified examples / counts | Limitations | A assignment | B assignment |
|---|---|---|---|---|
| Ordinary active listings | Pending | Unknown | Pending | Pending |
| Reported sold status | Pending | Unknown | Pending | Not required for acquisition |
| Actual paid amounts | Pending | Unknown | Pending | Consume via A |
| Repeat status/price follow-up | Pending | Unknown | Pending | Pending |
| Fresh acquisition discovery | Pending | Unknown | Pending | Pending |
| Detail/specs/gallery access | Pending | Unknown | Pending | Pending |
| Origin, delivery and payment terms | Pending | Unknown | Pending | Pending |
| Permitted repeat access | Pending | Unknown | Pending | Pending |

Use verified, partial, unavailable, unresolved or not applicable per capability. Assign scope based on actual demonstrated capabilities and economics, not the marketplace name or a single search result. A source may be useful for ordinary asks and follow-up even without final paid amounts, or for acquisition discovery despite weak sold history. Define permitted queries/category scope, cadence limits, follow-up approach, blind spots, data quality and next decisive test before integration. No final interval, coverage claim, automation change or source adapter before validation. Record assignment decisions in CURRENT-TASK.md and source findings in docs/MARKET-RESEARCH.md; file actual evidence privately.


## Fraud-risk capability test (both scanners)

For each source record whether descriptions, galleries/provenance, seller-history clues, comparable prices, pickup terms and payment terms can actually be inspected under permitted access. Test concrete warning examples and benign counterexamples; do not infer fraud from price alone, no reviews, blocked photos or missing information. Record source and evidence reference for each applicable v1 rule, incomplete checks, route-specific warnings and unresolved outcomes. Apply the same review to ordinary market evidence and acquisition candidates. No claim of automated recognition or measured fraud accuracy until tested.


## Multi-component and condition capability trial

Test loose parts, generic/misspelled complete desktop titles, CPU/motherboard/RAM bundles, mixed lots, multiple identical parts, kits and configurable ads. Inspect price at the stated configuration, included versus optional/excluded items, reviewed physical inventory and separability. Compare title-only with description/specs and permitted images on the same sample. Include sealed, open-box, used with original box, refurbished, defective and untested claims; distinguish claim from verified condition, and record contradictions and missing checks. Measure exact-unit/inclusion and condition recognition and missed opportunities against reviewed evidence, not synthetic fixtures. A bundle total must never become an individual component price. Establish which fields each source can actually expose; no automatic condition authentication or repair-value assumption.


## Open-discovery qualification

Include an off-roster search sample in Scanner B trials, with recorded search terms, discovery channel, source domain and original listing URL, date, permission/access limitations, duplicates, unique reviewed leads and gaps. Compare incremental eligible leads against the core roster on the same research window; count each physical acquisition once. A one-off individually reviewed public offer may be surfaced without a recurring adapter. Confirm origin, condition, included contents, availability, seller/terms, costs and warnings before a supported economic claim. An unresolved source or offer remains labelled, not automatically trusted or discarded. Qualify recurring sources under this full procedure before enabling scheduled collection.


## First-pass triage and measured yield

Apply triage to the reviewed broad-discovery sample using the pinned valuation revision and explicit freshness policy if established. Compare raw observations, unique reconciled IDs, archive/exclude/deprioritize/retain counts, retained detail checks, source access failures and unique promising leads. Independently audit excluded/deferred examples for missed bundles, condition or country exits and false nonoffers. No target exclusion percentage or assumed complete coverage; report denominators and sampling limitations. Record reasons, source evidence and revisions privately. No live collection or automatic exclusion policy established by synthetic tests.


For identification, compare the same source item revision's title, current description, structured specs, URL slug, selected variation and actual inspected images independently. Log exact component candidate, attributes, quantities, condition/inclusion and unresolved conflicts; record where additional fields add or contradict recognition. Test generic titles, stale reused metadata, mixed new/used, manufacturer identifiers, modified/partial defects, compressed model/VRAM and unreadable photos. Do not count page image links as inspected galleries or claim representative recall from targeted examples. Keep synthetic regression fixtures separate from independent real-source holdout evidence.


Qualify source freshness separately for hourly deal discovery/rechecks and weekly market-reference refresh. Test permitted incremental/conditional requests, authoritative unchanged responses, stale index/cache representations, unknown upstream age, failed/blocked retrieval, and changed/terminal status. Measure actual observed/revalidated timestamps, request/coverage counts and backlog. No recrawling restrictions bypass or automatic timestamp renewal from cached content. Test last-valid reference retention and unchanged-listing alert suppression before scheduled integration.


Test source identity and incremental discovery: stable public listing ID from URL/fields, namespace/storefront aliases, creation/update ordering if supported, promoted/reordered results, lower-ID unseen and delayed indexed results, relists, duplicate pages, checkpoint scope and failure recovery. IDs are opaque unless monotonic semantics independently established; no enumeration of unobserved IDs. Compare broad initial scope with subsequent incremental runs; distinguish known, pending, reviewed and new records. Public individual research does not require full recurring adapter qualification; source restrictions and evidence limitations still apply.


Use discovery_index.py for replay of reviewed baseline/incremental batches; test source/query/category/filter/sort independently. Establish actual traversal completion and cursor meaning from public source behavior. The module rejects outdated index bases, keeps lower-numbered unseen items and pending reviews, and does not advance complete checkpoints on partial/failed runs. Synthetic tests verify bookkeeping, not live coverage or provider chronology.


First real baseline replay verified 53 new observed identities and 112 total pending records; 13 attempted scopes, none complete. Bolha/Njuškalo recently dated rows contain older numerical IDs; Czech promoted entries show title/slug conflicts. No monotonic provider ordering or complete cursor claimed. Expand actual category/page coverage and use current index, with public evidence limitations recorded rather than blocking discovery.
