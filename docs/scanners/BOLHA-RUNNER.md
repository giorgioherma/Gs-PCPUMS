# Bolha runner preparation

Prepared on `staging/bolha-acquisition`; **not executed**. No live source request,
collection, publication, workflow or schedule is part of this change.

## Reused runner and cadence

Reference: `staging/bug-hr-acquisition` at
`7e2dc3a`. `acquisition/core.py` is copied unchanged from that revision;
`acquisition/crawl.py` reuses its transport and journal integration with a Bolha
adapter/profile, explicit future execution switch and optional session budget.
Scrapy stays optional tooling in the existing environment; the production
standard-library worker never imports it. No paid service or dependency change.

One request globally and per domain, minimum 15 seconds without downward jitter.
Robots crawl delay/request rate can increase that minimum. Reuse durable provider
cooldown and process lock across categories, two transient retries, exponential
backoff and delta/date Retry-After. Denials/challenges suspend the journal;
redirects, cookies, rendering and optional control servers remain disabled.
Coordinate with any other Bolha collector; this lock governs this runner only.

Baseline traverses reachable native category pages without an arbitrary listing
or page cap. `--max-pages` is an optional resumable session budget, not a baseline
completeness claim. Later hourly discovery starts at the native head against the
latest verified manifest; no scheduler is installed here. Ordering remains
unqualified: no early stop at known IDs, numeric-ID cutoff or complete engine
checkpoint. Promotion/order support needs separate implementation and review
before qualification can be enabled. Existing-lead follow-up follows material
changes, explicit research needs and pre-acquisition checks.

## Preparation blockers

The recorded [staging source receipt](BOLHA-STAGING.json) remains authoritative
for the known source-terms blocker. No new terms/robots check was made here.
Its historical `enabled=true` records source intent; it does not activate this
runner. `acquisition/bolha.json` has `live_enabled=false`, no access review proof,
and category selectors reviewed against one saved AMD category fixture only. Main requires explicit `--execute` **and** the
reviewed profile before opening the lookup/journal or starting the crawler.

Resolve the recorded source-specific access restriction using a documented
permitted route before collection. Populate selectors and pagination parameter
keys only from a permitted reviewed native representation, including exact
result containment, one title/link per row, dedicated price, native next and
explicit terminal evidence. No guessed DOM selectors or pagination URLs are
shipped. Category URLs are existing scope hints, not verified coverage.
Selectors may need different reviewed profiles for categories with different
representations. Synthetic test selectors are not Bolha source evidence.

`bolha.py` retains minimal canonical ID/URL/title/category and dedicated EUR asks;
unknown/alternative amounts remain null. No title-digit price inference,
condition/origin inference, contact details, galleries or full descriptions.
Contact-shape redaction is conservative, not a universal personal-data detector.
Actual upstream observation time stays unknown; retrieval time is not fresh
availability. Missing result containment, malformed rows, absent/ambiguous next
links and unverified termination stay partial; good rows survive. Displayed
totals are context only. Shared source identity deduplication handles cross-
category duplicates; a repeated ID is not a new physical asset or a sale.

## Future invocation — do not run during preparation

After the above review and separate authorization to execute, recover the
existing verified private hybrid manifest/objects/lookup. Keep all outputs in
the private data workspace. Example only:

```bash
/workspace/pcpums-tools/.venv/bin/python -m acquisition.crawl \
  --execute --profile acquisition/bolha.json --category gpu \
  --manifest PRIVATE/manifest.json --objects PRIVATE/objects \
  --lookup PRIVATE/lookup.sqlite --journal PRIVATE/bolha-gpu-journal.json \
  --output PRIVATE/bolha-gpu-planned.json --interval 15
```

Use a distinct journal/output for each category and the same provider lock and
cooldown. Resume the same journal against the same manifest/configuration;
original timestamps and partial-page evidence survive. Stale/corrupt bindings
fail; reconcile against a changed publication base rather than resealing old
observations as new. For a later hourly pass, use a new journal at the native
head and the current manifest. Do not repeatedly resume an exhausted journal.

The output's `batch` uses the existing discovery-batches contract; `receipt` and
`plan` support independent review. There is no separate seen list or publication
authority. Agent 1 reconciles against current private state and independently
replays through the existing guarded worker. No direct production writes.

## Verification state

Preparation includes synthetic offline contract tests in
`test_bolha_acquisition.py`, reserved for later execution. Only Python syntax,
JSON parsing, repository diff and reference consistency are checked now.
No test suite, crawler, pilot or live request was run for this preparation.
Actual extraction accuracy, terminal behavior, retention permission and hourly
coverage remain unverified. Stop invoking the optional tool to recover; retain
the last valid private index and evidence.

## Minimal detail review handoff

The category adapter v2 records numeric result totals or null, never HTML. Live
execution is disabled pending a documented permitted source route; the explicit
execution switch cannot override the gate. A changed adapter/profile revision
requires a new journal or explicit reconciliation, not reuse as fresh evidence.

`acquisition/bolha_detail.py` is an offline-only parser for a permitted saved
listing representation. It uses reviewed selectors, transient title/description
text, existing recognition, dedicated price and exact reviewed condition/status
label maps; stores only normalized model/specification claims and provenance.
It does not fetch URLs, store raw text or images, establish inclusion, infer paid
amounts or publish results. Unknown hardware, supporting parts beyond existing
recognition, ambiguous configurations and claim warnings require manual review.
Detail selectors and label maps are intentionally unset until verified against
actual permitted source fixtures. The result is a review sidecar, not an engine
batch; use existing reviewed input contracts for any later admission.

Offline verification commands (run from repository root in the existing Scrapy
environment):

```bash
python -m unittest -v test_bolha_acquisition test_bolha_detail
````

After qualifying a permitted local detail representation, Codex can invoke:

```bash
python -m acquisition.bolha_detail --html PRIVATE/saved-detail.htm \\
  --url 'OBSERVED_PUBLIC_LISTING_URL' --retrieved-utc ACTUAL_UTC_TIMESTAMP \\
  --profile acquisition/bolha.json --output PRIVATE/detail-review.json
```

Keep saved pages out of Git and discard transient source material according to
the applicable permission and retention policy. No tests or live execution were
performed by this handoff. No new scheduler or production modification.
