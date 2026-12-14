# Personal Computer Private Used Market Scanner - PCPUMS

Slovenian resale research · offline pilot · Python 3.11+ · no dependencies

From this folder on Windows run

    py -3 audit.py
    py -3 -m unittest -v

On Linux use python3 in place of py -3. Pass an optional CSV path to audit.py for a private working copy. Keep the four-row fixture unchanged. See CURRENT-TASK.md for the research plan.

Each CSV row records one observed state in Slovenia. Use a UTC timestamp ending in Z, direct URL, manually reconciled item key, pc or component, configuration and condition. Use pending for unresolved identity, options for alternatives, mixed for mixed condition and identified for a resolved listing description. Identification does not establish authenticity. Assign relists the same key only with evidence. Review changed identities manually.

Use listed for an observed ad, missing for an unexplained disappearance, withdrawn for an explicit withdrawal and reported_sold for an unverified claim. Only verified_sale accepts paid_eur and requires a private evidence reference in proof. Record the final item price separately from ask_eur. Use positive EUR amounts with decimal point or leave unknown amounts blank. Keep personal details and receipts outside the project.

The audit returns latest observations per item. It validates structure and conflicts. It cannot authenticate proof, discover duplicates across URLs automatically, verify availability or estimate resale value.

## Research records

[Private dated archive](https://github.com/giorgioherma/Gs-PCPUMS-Data) · [Research method](docs/MARKET-RESEARCH.md). The bundled CSV is a fixed test fixture. No archive access is required to run the audit.

## Offline component sales

Run `python3 resale.py sales.csv 2026-11-15 2026-12-14` with a separate reviewed export. Dates are inclusive UTC calendar dates. See [method](docs/ARCHITECTURE.md#component-resale-evidence). Use this header.

```csv
sale_id,status,kind,origin,sold,observed_utc,url,proof,paid_eur,sku,condition,warranty,months_left,transfer,box,receipt,accessories,seller,basis
```

- Admit only verified_sale component rows. Use a reconciled transaction ID, two-letter EU origin, ISO sale date, UTC observation timestamp ending in Z, source URL, opaque proof reference and positive EUR amount. The operator verifies evidence. Keep private records outside this repository.
- Use an exact SKU including variant. Conditions are new_sealed, new_open, used_working, refurbished or faulty. Record warranty as confirmed, claimed, expired, none or unknown. Use whole months remaining or unknown. Use yes, no or unknown for verified transfer, original box and original receipt availability. A claim alone cannot confirm transfer.
- Normalize accessories to a consistent description, seller to private, business or unknown, and basis to item or delivered. Only compare like bases. Report unknown evidence as unknown. Do not use the test fixture or marketplace summary tables as sales exports.

## Price tracking

Use reconciled exports, never raw hourly duplicates. See [methods](docs/ARCHITECTURE.md#price-realization-and-time). Example arguments below are illustrative.

```sh
python3 tracking.py compare original.csv previous.csv current.csv
python3 tracking.py sales sales.csv 2026-12-14 2026-12-21
python3 tracking.py value lifecycle.csv 300 2027-01-11T00:00:00Z
python3 tracking.py speed episodes.csv 2026-12-14T00:00:00Z 2027-01-11T00:00:00Z 300
```

- compare uses one HWIndex category per file from the same series. Fields are source_url, group, scope, count_check and median_eur_30d. Only platform_context_only rows marked ok are comparable. Supply the original, previous and current reference snapshots in order.
- sales uses the sales export above with first and reporting Mondays. Use globally reconciled sale IDs. Report gaps and late confirmations separately. No current rows means no current comparison.
- value uses a predefined launch cohort through the UTC cutoff. The number is the minimum gross amount in EUR. Use one latest known outcome per item at that cutoff, even after repricing. Use the original ask. Exact durations are optional.
- speed uses the same columns for first-price episodes, ending at first repricing, withdrawal or verified sale. Supply UTC launch start and cutoff. Optional final target defaults to original ask. Last active means the last confirmed activity at that initial ask. Omit unknown posting times. Unknown event time requires unresolved status for timing. No future information or invented dates.

```csv
item,kind,origin,sku,condition,warranty,months_left,transfer,box,receipt,accessories,seller,basis,ask_eur,posted_utc,last_active_utc,event_utc,observed_utc,status,paid_eur,proof,url
```

Use component and SI, the match fields above and a stable physical item ID. Status is listed, unresolved, repriced, withdrawn or verified_sale. Only a verified sale has a paid amount. Keep evidence for confirmed events. Use UTC timestamps ending in Z. Preserve links to the original observations outside these derived exports.

## Price evidence

Run `python3 evidence.py reviewed.csv 2026-12-01 2026-12-14` on a private reconciled export with inclusive UTC dates. See [price evidence levels](docs/ARCHITECTURE.md#price-evidence-levels).

```csv
item_id,status,kind,origin,sold,observed_utc,url,proof,paid_eur,ask_eur,sku,condition,warranty,months_left,transfer,box,receipt,accessories,seller,basis
```

Use the sales field conventions above. Assign a stable item_id across relists and observations of one unit in one selling cycle. Use component or desktop, with exact configuration in sku for a PC. Use active with a checked positive ask, verified_sale with a dated confirmed payment and proof reference, or sold_unknown, expired, withdrawn, unresolved or fetch_failed. Leave unused prices blank. Reconcile conflicting identities before use. Keep aggregate, uncertain, incomplete and stale evidence outside this input. The program trusts manually reviewed classifications.

## Whole PC part-out screen

Run `python3 partout.py desktops.json reviewed.csv 2026-12-01 2026-12-14` with private inputs. Use the price evidence CSV above. The JSON accepts one reviewed machine or an array. Example with an identified processor and an uncertain GPU follows.

```json
{
  "listing": "fixture/1",
  "kind": "desktop",
  "complete_at_ask": true,
  "ask_eur": "450",
  "costs_eur": {"transport": "25"},
  "parts": [
    {"slot":"cpu","confirmed":true,"sku":"fixture-v1","condition":"used_working",
     "warranty":"unknown","months_left":"unknown","transfer":"unknown","box":"unknown",
     "receipt":"unknown","accessories":"unknown","seller":"private","basis":"item"},
    {"slot":"gpu","confirmed":false}
  ]
}
```

Use one canonical listing ID per acquisition, one unique slot per independent sale unit, and reviewed component attributes for the intended resale. Include unvalued parts too. Enter nonnegative EUR totals for transport, payment, tax_duty, testing_repairs_accessories, selling_fees, packing_delivery, returns_warranty. Omit unknowns. Zero asserts no cost. See [interpretation](docs/ARCHITECTURE.md#whole-pc-part-out-screen).

## Discovery review

Run `python3 discovery.py snapshots.json` on a private array of redacted observations. Example input follows.

```json
[{"listing":"fixture/1","observed_utc":"2026-12-14T11:00Z","title":"Gamming PC","description":"32 GB","tags":"","specs":"","terms":"","price":"500 EUR","images":[{"number":1,"state":"read","kind":"screenshot","region":"GPU-Z Name","reading":"RTX 2080 Ti"},{"number":2,"state":"blocked"}]}]
```

Supply full snapshots with a marketplace-qualified ID. Missing fields mean unknown access. Use an empty image list only for an observed empty gallery. Photo states are pending, blocked, unreadable and read. Inspected photos require kind installed, screenshot, box, document, reference or unknown. Record an image revision identifier when available. Supply only redacted visual readings. The helper extracts some common hardware tokens from text and supplied readings. It downloads no images and performs no OCR. Review original evidence before admitting any component to the part-out input.

## Risk review

Run `python3 risk.py reviewed-risk.json` on a private array of reviewed observations. See [warning rules](docs/ARCHITECTURE.md#risk-observation-v1). Example input follows.

```json
[{"listing":"fixture/1","checked":["description"],"routes":{"pickup":{"terms_checked":true},"shipping":{"terms_checked":true,"flags":{"unprotected_advance":"terms-1"}}}}]
```

The optional listing-level flags object uses the same warning-to-evidence mapping as route flags. Each record describes a single revision. Use private redacted references. The command scores supplied observations only. It does not retrieve listings, detect copied images or control alerts.


## Reviewed lifecycle and Croatian reference

Run `python3 lifecycle.py /path/to/private/archive 2026-12-14T23:59Z` to replay the dated JSONL sidecars or pass one JSONL file. Redirect the output only to a private location. One redacted JSON object per line:

```json
{"item":"fixture-1","source":"fixture","listing_id":"1","url":"https://example.org/1","origin":"SI","kind":"component","observed_utc":"2026-12-14T10:00Z","status":"active","evidence":"fixture","ask_eur":"400"}
```

See [lifecycle rules](docs/ARCHITECTURE.md#reviewed-listing-lifecycle-replay). Supply explicit link_proof for an additional reviewed alias; keep raw historical records intact. Use verified_sale only with actual paid_eur and proof; sold date may be omitted until known. Record fetch_failed with no price. Status is last known, not current availability. The output is a review queue and history, not an automatic valuation export. No new dependencies.

Paid references now prefer SI, then HR_proxy, then EU_proxy. A single local payment remains provisional, with Croatia reported separately. The evidence ladder is unchanged; `preferred_paid_source`, `preferred_paid_origins` and `preferred_paid` identify the selected paid reference. `EU_proxy` in the evidence output remains the all-foreign comparison, not necessarily the selected reference. Part-out output labels the reference per part; do not treat any proxy as local liquidity or profit.

## Independent resale destinations

`python exits.py candidate.json observations.csv YYYY-MM-DD YYYY-MM-DD` accepts one reviewed acquisition (`listing`, `outlay_eur`, `units`, optional `destination_terms`). Units use unique slots, kind, confirmation and exact cohort fields; an assembly uses its reviewed final desktop configuration and full outlay. For each country, specify access and proof when known, plus the same seven cost categories as part-out; missing costs stay unknown. Part-out also emits `destination_markets`. Each route is a separate alternative, not additive revenue. Verified payments and ask-only context remain separate. Market activity counts describe reviewed observations only; no-sales alone never implies low demand. Manual review remains available. No scheduler dispatch or mixed-country optimizer.


## Current market ledger

[Open the private market ledger](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/main/ledger/current/README.md) for the latest GPU/CPU model-level watch, RAM, PSU, cooler and motherboard tables, and separate destination-market evidence. [Reporting contract](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/main/ledger/README.md). Full historical records remain in their dated archive folders. The initial ledger is a source-context projection, not a live valuation or automatic deal score.

## Two scanner workflows

[Market Intelligence and Opportunity Scanner architecture](docs/ARCHITECTURE.md#two-independent-scanner-workflows). The first publishes market valuation from ordinary comparable observations and sales follow-up; the second consumes a frozen reference revision to screen purchasable opportunities across EU. Both use common evidence and offline modules. Live pipelines and unified automation are pending.


### Offline scanner entry points

`python scanners.py market reviewed-market.json` emits a versioned valuation JSON to stdout.
`python scanners.py opportunity reviewed-acquisitions.json valuation.json` reads that exact snapshot and emits an independent review queue. Stage output in a temporary file, verify successful exit/read-back, then publish; never redirect directly over the last valid ledger.

Market input: UTC cutoff (Z), inclusive start date, archive_revision, coverage list, observations (existing lifecycle events), selections. For each selected physical item specify purpose (market_sample for a prospectively selected ordinary item, or sale_research for targeted verified payments), selected_utc, selection_proof, admitted and admission_proof, optional reviewed risk record. Eligible observations carry match (all resale.MATCH fields) and match_proof. Keep unadmitted and disputed items in follow-up. No manufactured selection or exact hardware evidence from historical snippets. The output preserves ordinary-sample activity separately from targeted paid research and includes normalized evidence rows, aliases, coverage, gaps, references and SHA-256 revision. The digest checks content consistency, not external authenticity.

Opportunity input: cutoff, archive_revision, valuation_revision (the emitted digest), observations (reviewed acquisition lifecycle events), candidates (one per canonical item). Optional snapshot uses discovery.py's redacted fields; optional risk uses risk.py's reviewed checks. Routes are reviewed component, complete_pc, partout or assembly strategies, each with review_proof, units as in exits.py, and destination_terms. Assembly additionally requires explicit outlay_eur including other inputs; the code does not plan or validate builds or manage inventory. For other routes the purchase ask is used once. Confirmed direct resale unit must match the acquisition cohort when one is supplied. The consumer verifies the revision and recomputes references, excludes the acquisition and known aliases from comparables, reports reference/acquisition age, destination costs, conditional net and ROI where supported. No live availability assurance, automatic alert or purchase. Missing/incomplete evidence stays reviewable; unavailable/conflicting acquisition checks cannot produce a positive acquisition screen.

The existing human-facing ledger and platform tables remain separate; this is the machine-readable offline valuation handoff, not automatic ledger publication. Supply counts are reviewed sample counts, not a population estimate. All new tests use synthetic records; archived seed replay is separately documented.


## Scanner operating instructions

- [Scanner A — Market Intelligence](docs/scanners/MARKET-INTELLIGENCE.md)
- [Scanner B — Opportunity Detection](docs/scanners/OPPORTUNITY.md)
- [Marketplace qualification and scope trial](docs/scanners/SOURCE-TRIAL.md)

Source assignments are pending individual trials; offline workflows remain unchanged and live integration is deferred.


Both offline workflows include the shared risk v1 assessment and risk_summary. Market output identifies flagged items present in valuation evidence; opportunity output includes listing and acquisition-route warnings. These are reviewed evidence inputs, not automatic external fraud detection. Missing checks are explicit and existing financial/alert policy is unchanged.


### Resale range and time reporting

Both workflows output `resale_reporting`: Slovenia with separately shown Croatia and independent EU destinations. Market input may contain `resale_estimates` with exact cohort fields, country, scenario (quick/typical/patient), price_low_eur and price_high_eur strings, days as [low,high] integers or null, admitted same-country evidence_ids, rationale and timing_basis when days supplied. These are reviewed estimates, not calibrated forecasts. Actual observed min/max, middle-half range and counts remain separate. Opportunity preserves candidate self-exclusion and conditional profit ranges for reviewed single-unit price/time pairs where costs and access are complete. No automated duration inference or portfolio timing.


### Bundle and condition review

Discovery reports multi_component_review and offer/component/condition hints from text and supplied reviewed photo readings. Lifecycle supports kind=bundle. Opportunity candidates with reviewed desktop/bundle contents can omit a manual part-out route: provide contents.at_ask, inventory_complete, review_proof, units and optional destination_terms. Each unit has unique slot, kind=component, inclusion, evidence, and confirmed flag; confirmed included units also require exact MATCH, condition_proof and nonoverlapping physical_ids (internal IDs, not serial numbers). The workflow generates the part-out route, excludes optional/excluded units and retains unpriced unknowns. Acquisition and per-unit reports include condition and box status; interesting_listing_ids lists positive-spread review candidates. The existing condition-specific cohorts and costs remain unchanged. Raw text clues are not confirmed inventory or condition, and no live image extraction or marketplace automation is added.


[Owner-selected marketplace roster](docs/scanners/SOURCE-ROSTER.md): Slovenian targets Bolha, Vinted and Facebook Marketplace; source qualification pending.


The [regional marketplace roster](docs/scanners/SOURCE-ROSTER.md) now includes Croatia and representative EU regions, with eBay settlement-price capability research and both scanner roles assigned provisionally. All sources require independent qualification before operational integration.


The Opportunity Scanner's [regional roster](docs/scanners/SOURCE-ROSTER.md) is a core search set, not a whitelist. Its [operating specification](docs/scanners/OPPORTUNITY.md) also requires permitted open discovery of third-party hardware offers, with the same evidence, valuation, fraud-risk and cost checks. New recurring sources require qualification; no live integration or automation change here.


### Opportunity history postprocessing

`python deal_history.py reviewed-opportunities.json previous-history.json` emits `history` and `comparisons` JSON; omit previous-history for an empty initial state. Stage output and extract the history object to update the private [ledger](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/main/opportunities/README.md) only after verification. Exact comparable acquisition record-low context, canonical deduplication, separate signed discount from paid/ask reference, retained price/time and cost context. No automatic persistence or scheduling. Seven targeted synthetic tests in test_deal_history.py.


### First-pass triage

`python triage.py reviewed-discovery.json valuation.json` outputs per-listing decisions and a detail_queue, with pinned valuation revision, age, counts and price markers. Input object: cutoff, valuation_revision, observations and optional explicit max_valuation_age_seconds (no default). Each observation has listing, url, observed_utc, status and reviewed status proof; optional offer_type/proof, hardware_possible, source/listing_id, origin, kind, ask_eur, match/match_proof and economic_review as documented in architecture. Omit the valuation file and requested revision for evidence-only structural triage. Without established freshness or complete matched reviewed alternatives, do not economically defer. Price markers are gross signals, not forecasts or net profit. All 106 tests passed in isolated CI run 49384184747; real source coverage and live pipeline integration still pending.


### Shared hardware recognition

`data/hardware_catalog.json` is a price-free, manufacturer-linked desktop seed with 146 CPU/GPU model names (75 CPU, 71 GPU), with GPU memory options. Add reviewed model rows in the catalog rather than per-source names. `recognition.recognize_fields([(field, text), ...])` returns catalog revision, typed model claims, supporting specification claims and warnings. `discovery.review` adds the same output under `recognition`, including supplied readable photo evidence. No automatic inclusion, condition, resale SKU or price confirmation; missing/ambiguous values stay reviewable. The catalog is not comprehensive or a price source. Full CI 118/118 passed in run 49388977122. Supporting market group pricing and independent marketplace validation remain pending.


### Supporting component context

Optional market input supporting_annotations bind item, sku, observed_utc, specification and proof to existing admitted standalone price evidence. supporting_values.py publishes reproducible medians/ranges by RAM generation/capacity/brand and optional kit/form factor, PSU wattage/quality, case/cooler type, country, condition and price basis; paid/ask separate. Optional supporting_spec on unconfirmed component or part-out units provides manual-review context only; no assumed inclusion, exact price, net or fixed discount. History retains that context. CI 125/125 (49392463412). Actual annotated data and automatic reviewed-input generation pending.


Group-only supporting price evidence may be admitted without an exact SKU via reviewed standalone event.supporting_group={specification,condition,basis,proof}, subject to the existing market selection/lifecycle gates. The separate supporting_group_rows are not exact valuation_rows; reference recomputation and self-exclusion cover both supporting populations. Full CI 130/130 (49395770170). Actual market pilot remains research-only; no production price data admitted.


### Incremental discovery index

`python discovery_index.py initialize discovery-baseline-seed.json` emits a new pending index; seed optional. `python discovery_index.py advance index.json reviewed-batch.json` emits staged `{index,counts,pending,scope_checkpoint}`. Batch fields: base_revision, cutoff, scope={source,query,category,filters,sort}, status (complete/partial/failed), proof, observations, optional cursor and evaluations. Observations require public redacted URL, retrieved_utc and evidence; optional genuinely dated observed_utc, observed provider metadata ID with proof and material fields. Never restamp stale page data as current. Evaluations bind key/material_revision/state/proof and valuation_revision if evaluated. Counts are observation-level, not marketplace coverage. Save staged index only with expected prior revision; no automatic publication or collection. Full CI 138/138 (49403012752). Actual private seed initialization and core baseline expansion still pending.
