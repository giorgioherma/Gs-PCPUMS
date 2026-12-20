# PCPUMS — Operations and deployment

## 1. Runtime separation

- main is the existing production baseline. Development branches integrate marketplace acquisition; no production promotion, scheduler change or private production publication from development without owner authorization.
- Current development execution is governed by CURRENT-TASK.md; system interfaces by ARCHITECTURE.md; evidence admission by MARKET-RESEARCH.md. This runbook governs execution and recovery.
- Historical operational receipts and superseded bulk acquisition procedures are preserved in [OPERATIONS-HISTORY.md](OPERATIONS-HISTORY.md).
- Existing production jobs and local development workers are distinct. Do not treat a successful parser, capture or test as recurring deployment.

## 2. Local marketplace development

- Use the owner Windows TEST environment and existing Crawlee/Playwright dependencies. Pin exact branch and revision, reuse supported retrieval and readers. Agents access GitHub only through the connected integration.
- Run bounded permitted newest-listing retrieval per route; independent workers may run in parallel with per-origin pacing. Preserve access gates, stop/backoff and source failure isolation.
- Deliver complete relevant available listing payloads privately/local, with route, requested/displayed/verified scope, UTC retrieval, digest and status. Missing optional geography is not a delivery blocker; confirmed mismatch or access denial remains a safeguard.
- Replace latest successful snapshot atomically. Failed or incomplete delivery must not overwrite last valid data or advance qualified boundaries. Distinguish stale, empty valid, blocked, failed and parser-incomplete results.
- Offline replay must require no marketplace requests. Resolve fields, FX, identity, condition, overlap and valuation separately. No historical census, automatic detail traversal or mandatory deduplication in online acquisition.
- Record source-specific evidence in data/marketplace-coverage-ledger.json; distinguish reader, capture, live transport, recurring qualification and production activation. Report bounded head coverage limitations rather than invent completeness.
- Verify actual captures, field preservation, source isolation, replay, integration and repeated execution before promotion. Reuse verified evidence; no unnecessary repeat traffic.

## 3. Existing production schedules (preserve, do not activate from development)

The historical approved schedule contract specifies Scanner B hourly at minute 14 and Scanner A Monday/Thursday 16:00 Europe/Ljubljana. Actual current scheduler state must be checked before operational changes; this document does not establish that either job is currently enabled.

- Scanner B: collect permitted new/materially changed observations, consume latest verified ledger read-only, preserve tentative eligible leads, avoid repeated unchanged alerts, file actual coverage even without alerts. No full baseline rescan.
- Scanner A: ordinary and targeted sold evidence, lifecycle follow-up, full-week/provisional reports and forecasts under MARKET-RESEARCH.md. Preserve prior valid references and independent country/condition/evidence series.
- Pin actual verified production engine and private main commit; verify privacy, current manifest, pointer, history and coherent mirrors. Read relevant scanner and private ledger contracts selectively.
- Existing queue worker owns current-state publication. Scheduled agents stage dated reviewed inputs, not direct writes to current ledger/index/history.
- If runtime or connector unavailable, file permitted dated research separately when possible and report limitation; never claim engine execution or delivery without evidence.

## 4. Production hybrid worker contract

Existing production uses private Gs-PCPUMS-Data queue branch ops/reviewed-runtime, immutable compressed Drive objects and guarded private Git publication. Use latest verified production engine and workflow, not historical pinned revisions. No new workflow or schedule. See HYBRID-STORAGE.md and the private ledger contracts.

### Scheduled execution procedure (supersedes legacy prepare_scan publication instructions)

1. Pin private main head and verify privacy, read current ledger, hybrid pointer/history and coherent temporary index/current-run mirrors; use current evidence and existing alert/report policy. Collect permitted new/materially changed observations and reviewed facts. Never manufacture current evidence or override a failed source. Stage dated input/evidence files only on private main under checked expected-head lease; keep all old evidence immutable. If nothing new, file actual coverage/run receipts; do not invent a discovery batch. An empty batch array is allowed for evaluation against changed valuation.
2. Scanner B prepares a dated JSON file under scans/YYYY/MM/DD/ containing schema "reviewed-opportunity-input-v1", pointer_revision (current sealed pointer revision), valuation_manifest_revision (current ledger manifest revision), bridge_request (cutoff, valuation_revision=current snapshot revision, reviews, image_reviews, compact_deferred_cache=true; other approved optional fields), and discovery_batches (actual partial/qualified batches). The worker binds sequential base revisions. Read existing specs/test fixtures; no made-up review, evidence, completion or FX. Only supply a verified dated FX table retrieved before evaluation cutoff; unsupported non-EUR amounts remain pending. Use the existing daily FX cache contract below; no automatic per-listing fetch.
3. Scanner A prepares dated full reviewed market input preserving earlier normalized observations and selections, explicit reviewed corrections, country/condition/evidence tiers, and named source files. Use current verified ledger manifest revision as expected_previous_revision. Report filing remains independent; never invent forecasts or prices.
4. Commit input/evidence only on main using guarded ref update and verify readback. The resulting exact main commit is base_commit. Inspect private ops/reviewed-runtime branch and recent Actions runs; do not replace a queued/in-progress request. Create/replace ONLY ops/request.json on that branch under checked branch lease. Envelope {schema:"pcpums-runtime-queue-v1",base_commit:"<40-char private main sha>",jobs:[{kind:"opportunity",input_path:"<dated input>",evidence_paths:["<dated evidence>"]}]} for B, or {kind:"market",input_path:"<dated market input>",evidence_paths:["<dated evidence>"],expected_previous_revision:"<ledger rev>",expected_snapshot_revision:"<verified snapshot rev if known>"} for A. Optional reviewed_losses/correction_proof only with explicit evidence. Omit unknown expected_snapshot_revision. If combined jobs genuinely required, order opportunity then market; ordinary schedules each use own job. No direct writes to opportunities current state or current ledger from scheduled agents. Queue branch push triggers private verified workflow; it checks base main, performs actual engine work/Drive readback, and atomically publishes under lease. Do not edit workflow or expose secret in scheduled context.
5. Inspect exact triggered run and publication receipt; if pending, record queued status, not completed execution. After completion verify run success, main head, pointer/ledger revisions and source files. If main moved or job failed, preserve last valid state and reconcile from newest main; do not force or overwrite. A pending queue does not block research or plausible lead alerts. Actual schedule output must distinguish independent research from worker execution. No new schedules, no automatic seller contact or financial commitments.

Temporary legacy mirrors are deliberately retained for transition; retiring them requires pointer-only preparation and verified scheduler consumption. Current storage worker still downloads current referenced objects and writes mirrors; not a claim of scalable incremental cloud IO. Source-specific commercial permissions, exhaustive acquisition, representative valuation and profitability remain unresolved.



## 5. Storage, recovery and FX

- Private pointer binds exact operational manifest/history and immutable compressed objects. Verify actual authorized Drive put/get, private permissions, complete restoration and hashes before publication. Preserve old state and immutable objects for rollback.
- Temporary legacy index/current-run mirrors must equal cloud reconstruction; never fall back to mirrors after failed pointer restore. Retire only after pointer-only preparation and verified scheduler consumption. Current cloud IO is not proven scalable incremental IO.
- Existing daily ECB FX cache: ledger/fx/YYYY-MM-DD.json, once per successful UTC cache day. Bind dated table and revision to request; retain last valid on failure and record refresh failure. Never use retrieval after evaluation cutoff or move cutoff to fit rate. Unsupported currencies remain pending; no per-listing FX fetch.
- Keep local raw snapshots separate from reviewed private ledger and public code. No credentials, account/session payloads or unnecessary personal data in Git. Respect existing retention and evidence contracts.
- Guard all publication with exact expected revisions and independent replay; never replace nonempty valid references with failed/empty/regressive unreviewed output. Preserve historical platform tables unless independently verified refresh.
- Merge handoffs deterministically: deduplicate exact events, reject conflicting simultaneous observations, withhold competing selections; replacement requires exact prior selection and independent review proof. Rebind in actual cutoff order without altering chronology.

## 6. Release and verification

- Reproduce defects and test affected interfaces against exact revision; verify real dependencies, actual source receipts and CI. Distinguish fixture, live, replay and scheduled evidence.
- Require end-to-end marketplace delivery and offline resolver linkage, independent valuation integrity, failure recovery and owner approval before production promotion.
- Record exact commits, tests, coverage gaps, unresolved access and next action in CURRENT-TASK.md; historical receipts belong in milestones/history, not appended here.
- No automatic purchases, bids, seller contact, listing publication or financial commitments. No arbitrary TTL, profit threshold or invented review proof.
- [Operational history](OPERATIONS-HISTORY.md) retains exact prior procedures and receipts. Consult relevant sections for compatible detailed safeguards; obsolete bulk acquisition and assignments are not active.
