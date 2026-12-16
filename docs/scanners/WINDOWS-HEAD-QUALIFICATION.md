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

## Local/cloud comparison protocol

Compare exactly the **same source, route, query and category**, with actual UTC run times, declared user agent, environment, retrieval/robots stage, status and parsed coverage. Browser visibility is context, not proof of permission to automate. A GitHub-run failure and Windows success can indicate environment-dependent access, but must never trigger evasion of a confirmed source denial. Treat HTTP 403, transport reset, unexpected redirect, encoding, robot validation and parser mismatch as separate categories. No collector is automatically enabled by these receipts.

Implementation: `acquisition_head_probe.py`; test contract: `test_acquisition_head_probe.py`. Further Windows runtime, secure app packaging and owner-defined schedules are separate milestones.
