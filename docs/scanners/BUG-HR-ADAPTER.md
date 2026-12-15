# Bug.hr acquisition staging handoff

**PARK for production/source qualification.**

## Live baseline and numeric sanitizer correction (2026-12-15)

Both boards subsequently passed independent ID/scope validation across 222 visited native pages (6,629 unique topic IDs). Three titles had numeric false redactions by the original broad phone pattern. The v4 sanitizer requires contact context or telephone-like prefixes/shapes for grouped numbers, retains conservative standalone long-digit and email redaction, and preserves hardware timings/model sequences. Focused stdlib tests cover the three hardware strings, other hardware sequences, and synthetic contact formats. This is not a universal PII detector; atypical unlabeled contact formats remain a limitation. Ambiguous data stays reviewable.

The v4 adapter revision rejects older transport journals. Unprefixed mobile numbers require an actual 2-3-3/4 digit group shape or a contiguous token; adjacent 9000-series hardware model numbers must not be redacted. Do not recrawl the 222 pages or mutate the immutable evidence merely to change parser revision. The private verified baseline and three separately dated reviewed alternatives remain normal partial discovery inputs; no source-observed timestamp is invented and no uncertain title is silently promoted. Agent 1 must verify the exact staging commit, replay the existing reviewed batches against the current pointer/ledger, and retain prior observations. Production enablement and activity-sort qualification remain pending.

## Live scope correction (historical pre-baseline status)

Network access subsequently succeeded. A three-page pilot was quarantined: the independently checked page contained 30 correct board links and 80 unrelated sidebar links. The parser now positively scopes extraction to `#maincontent .f_tablica table` and its `tr td > a[href]` descendants; missing board markup remains partial. The parser version changed to `bug-hr-board-rows-v2`, requiring a fresh journal at the native entry. Old quarantined evidence and its cursor must not be resumed or imported. Regression cases use synthetic data only. Fresh live precision/recall, price coverage, ordering and terminal behavior remain unverified. No source enablement or production change. Optional Scrapy tooling, shared
checkpoint integration and synthetic regression cases are implemented. Actual
extraction accuracy, price coverage, pagination and permitted retention remain
unverified. This is not a completed marketplace integration.

Scope: public component sale board 141. Historical private
`dev/agent1-remaining-baseline:ops/remaining-forum-probe.json` reports a
successful public probe at 2026-12-15T05:36:35Z: 106 distinct thread identities,
19 navigation occurrences and robots allowing that path. These are historical
probe measurements, not rows collected by this adapter. Computer sale board
140 is a separate future scope. Bazoš collection is untouched.

The environment rejected host grants for `forum.bug.hr`: “The published
configuration does not allow this network access.” No remote runner, proxy,
alternate client or paid service routed around that restriction. Zero live
requests/records; real accuracy and coverage denominators are unknown. All
HTML fixtures are synthetic contract examples, not provider captures.

Verification: 254/254 tests passed (nine new acquisition cases); isolated worker
replay reproduced exactly without altering production files/history. An offline
Scrapy lifecycle smoke test used only an in-memory synthetic downloader, with
no network requests. Actual-source accuracy and coverage remain unmeasured.

## Architecture and recovery

`acquisition/bug_hr.py` extracts minimal canonical topic links/titles using the
observed URL pattern and existing `bug-hr` identity namespace. Duplicate
occurrences survive extraction; `discovery_index` and `incremental_lookup`
provide shared identity deduplication. No numeric ID ordering, valuation,
seller data, images, per-topic requests or price inference. Topics can include
non-offers; existing triage must review them. Price, currency, condition,
availability, origin and configuration remain unknown when not observed.

`acquisition/core.py` journals page evidence and transport continuation on
private staging. It is not a second seen/index authority. Journals bind scope,
extraction configuration and the exact existing hybrid manifest. Corrupt or
stale journals fail closed. Resume a bounded baseline with the same journal
and manifest: original times and successful pages survive. A partial page
retains its cursor and good rows; retry merges original evidence. Failure
retains the last complete engine checkpoint. A changed publication base needs
reconciliation, not resealing old evidence as fresh.

`newest_overlap.collect` builds the existing batch and performs boundary
planning from the verified manifest and existing lookup. Qualified fixtures
test exhaustion, prior non-promoted anchors, delayed lower IDs and a clean page
of overlap. **Real Bug.hr activity order is unqualified.** The profile remains
`qualified=false`: no complete checkpoint or early stop on a known identity.
An incremental bounded pass starts at the native head in a new journal against
the latest manifest; the shared lookup classifies new/changed rows. Efficient
early termination needs verified ordering, promotion markers and terminal-page
extraction first. Activity does not establish publication order or sale.

Transport: one request globally/per domain, minimum 15 seconds without downward
jitter, host-wide process lock, durable provider cooldown, robots rules/delay/
request-rate, two retries for transient HTTP/network failures, delta/date
Retry-After. Source delays can only increase the floor. Redirects, cookies and
rendering are disabled. Denial/challenge representations suspend the journal;
no automatic challenge solving or restart. Locks cover this adapter's
instances; coordinate with any other Bug.hr collector before deployment.

Totals are receipt context: no valid identities are discarded on mismatch.
Missing/ambiguous next links, malformed candidates and unqualified termination
remain partial. Native next URLs must stay on the same host, board and sort
and only use observed sort/page parameters. No invented terminal/total selector
is configured for the real source.

## Reproduce verification

The installed optional Scrapy environment is separate from the standard-library
production worker. No dependency manifest changes or paid services are needed.

```bash
UV_CACHE_DIR=/workspace/pcpums-tools/cache uv run --python /workspace/pcpums-tools/.venv/bin/python --no-project -m unittest -v
UV_CACHE_DIR=/workspace/pcpums-tools/cache uv run --python /workspace/pcpums-tools/.venv/bin/python --no-project -m acquisition.offline_pilot --data-root /workspace/Gs-PCPUMS-Data --receipt /workspace/worktrees/bug-hr-evidence/verification/offline-pilot.json
```

Offline verification reads the real private index/pointer/ledger, stages only
temporary synthetic rows through `opportunity_input.prepare`,
`operational_run.stage_scan` and `verify_stage`, and independently repeats the
request. It checks prior files/history remain unchanged. The temporary result
contains 363 real base identities plus two synthetic identities; never publish
or count it as acquired inventory.

## Next live pilot

After the host is allowed, check current source rules/robots, capture permitted
minimal source fixtures and independently enumerate a small page sample.
Measure matched/expected IDs and titles, false positives/negatives, duplicate
occurrences, unknown prices, requested/reached pages, native next links and
stop reasons. Real extraction correctness is unknown until then. Qualify any
price field separately; title digits never become an asking price.

Recover the existing verified hybrid manifest and DirectoryObjects through the
existing runtime. With those local paths, run a bounded staging-only pilot:

```bash
UV_CACHE_DIR=/workspace/pcpums-tools/cache uv run --python /workspace/pcpums-tools/.venv/bin/python --no-project -m acquisition.crawl --manifest PRIVATE/manifest.json --objects PRIVATE/objects --lookup PRIVATE/lookup.sqlite --journal PRIVATE/bug-hr-journal.json --output PRIVATE/planned.json --max-pages 3 --interval 15
```

The budget limits one pilot session, not baseline scope. Resume the same
journal for subsequent pages. `planned.json.batch` is a normal discovery batch;
`receipt` and `plan` are supporting verification. Agent 1 extracts the batch
into the existing reviewed opportunity document, binds named source receipts
and current pointer/ledger, and independently replays the production worker.
No new queue kind, workflow, schedule or direct production write. Never submit
synthetic fixtures or blocked/empty observations as new discoveries.

Recovery: stop invoking the optional tool and retain private evidence. Existing
engine, Bazoš workers and last valid production state remain usable.
