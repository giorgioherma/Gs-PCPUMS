# One-shot Windows head qualification diagnostics (staging only)

This **read-only, explicitly invoked** diagnostic runs one existing `acquisition_dispatch` current-head plan. It does **not** create an hourly schedule, qualify a source's publication order, advance the authoritative discovery index, send alerts, retain raw HTML, authenticate, or run the opportunity worker. Only already-live-tested partial sources accepted by `acquisition_dispatch.prepare` may be inspected; held/deferred/fixture-only routes fail before network access.

## Usage (Windows, repository root)

After a clean checkout and installing the already documented optional selector dependency (`parsel==1.10.0`), use:

```powershell
py -3 acquisition_head_probe.py --source ss-com
```

Later, from the **same computer and user account**, run the identical command again. The default local state directory is `~/.pcpums-head-diagnostics`, outside the Git checkout. An optional `--state-dir` overrides it. Each invocation checks `robots.txt` before a single current-head request; it makes no subsequent pages or details, identifies itself truthfully, enforces at least 15 seconds between same-origin requests, never follows redirects or retries, and stops on denials, challenges, content-type and parsing failures. A missing robots file (HTTP 404) is handled separately from denied/failed retrievals. It never uses an alternate network to work around an explicit access restriction.

A successful first run saves hashed source/identity/material fingerprints, order, promotion flags, price-known flags and minimal timestamps. The next valid run compares them, reporting unseen and missing-from-head **identities**, material and price differences, promotion and order changes, and potential late/reordered identities. No raw titles, URLs, seller data, photos or body content are retained; only a content digest is saved. Neither a missing head row nor an unseen head ID establishes a sale, an original posting timestamp, complete coverage or a profitable offer.

The script preserves last-good state when a request fails, a previous file is corrupt, a route changes, or a parser returns no rows. JSON receipts are aggregate-only. The tool is an investigation aid, not source activation. Source-specific actual publication/renewal behavior, stable overlap after a distinct later run, newest sort, body visibility and accepted price semantics must still be independently verified before a production checkpoint can advance.

## Source-scoped first-sighting history and buyer review

The diagnostic retains a cumulative, compact **hashed set of every identity observed from the current source scope**, not only the immediately prior head. Earlier local state created before this change is upgraded without erasing its previous head; older identities outside that snapshot cannot be retrospectively recovered. A known ID that disappears from page one and later returns counts as `reappeared_identity_count`, not another first sighting. The script keeps the prior hashed head, material fingerprints and cumulative hashes only. It never writes raw page text, seller fields, URLs or ask amounts to persisted diagnostics.

Run the same one-shot command with `--show-candidates` to print **all newly detected** direct links, redacted titles and current parser-observed asks for manual buyer filtering:

```powershell
.\\.venv\\Scripts\\python.exe acquisition_head_probe.py --source ss-com --show-candidates
```

Unlike the earlier bounded preview, there is **no default count limit and no first-seen chronology/promotion exclusion**: initial head first sightings, later-before-anchor, after-anchor/reordered and promoted cards are eligible. Each result includes `identity_relation`, `promoted_on_head`, `first_seen_in_source_scope` and `screening_candidate`. An unknown ask is `unverified`; it is not guessed from a previous observation. A candidate is first seen by *our* scanner, not necessarily newly posted or active. Filtering, rather than original posting date, determines whether further detail review or alert is worthwhile.

Candidate URLs, truncated/redacted titles, and parser-observed asks appear **only in local stdout**. They are never added to persisted JSON snapshots, aggregate receipts, private historical research or public commits. Do not paste raw candidate stdout into public issues. No additional requests are made by displaying candidates, and this option does not contact sellers, notify, fetch detail pages or activate any source. Because the old 15:39Z SS.com receipt contained only hashes, its six candidates cannot be reconstructed offline from that receipt; future first-sighting results will be shown when selected.

**Current scope limitation:** this examines only the source adapter's pinned current-head page/feed, not every marketplace category or hidden/off-page listing. An identity not seen because it was outside that scope cannot be declared absent from the market. Hourly scheduling and producer-to-valuation-filter integration remain separate owner-reviewed changes.

## Local/cloud comparison protocol

Compare exactly the **same source, route, query and category**, with actual UTC run times, declared user agent, environment, retrieval/robots stage, status and parsed coverage. Browser visibility is context, not proof of permission to automate. A GitHub-run failure and Windows success can indicate environment-dependent access, but must never trigger evasion of a confirmed source denial. Treat HTTP 403, transport reset, unexpected redirect, encoding, robot validation and parser mismatch as separate categories. No collector is automatically enabled by these receipts.

Implementation: `acquisition_head_probe.py`; test contract: `test_acquisition_head_probe.py`. Further Windows runtime, secure app packaging and owner-defined schedules are separate milestones.

## Local source identity evidence

The owner uses Windows-local marketplace retrieval; GitHub is for code and offline regressions. Suspected cloud-environment blocking is not proof of permission or a universal diagnosis. Respect existing source restrictions. On eligible, previously accessible sources, the optional `--identity-audit` inspects the same response, adds no marketplace requests, and reports aggregate identity-binding counts only. Example from the repository root:

```powershell
.\.venv\Scripts\python.exe acquisition_head_batch.py --sources ss-com,allegro-lokalnie,sweclockers --identity-audit --run
```

Omit any source with a confirmed access denial or unresolved restriction. Preserve the existing local state directory. No native identity is promoted by this diagnostic; no production activation or schedules.
