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

## Optional direct-link preview for manual buyer review

After an initial successful head has been saved, run the **same pinned source and state directory** with `--show-candidates` on a later manual invocation:

```powershell
.\.venv\Scripts\python.exe acquisition_head_probe.py --source ss-com --show-candidates
```

This still makes one gated current-head request and one robots check, not a bulk traversal, extra detail fetch or background job. The flag additionally prints up to 25 previously unseen, **non-promoted** first-sighting candidate direct links, redacted/truncated titles and any parser-observed asks **in local stdout only**. The aggregate output includes total, promoted-excluded count and an explicit truncation indicator. Every candidate distinguishes first sighting **before** the earlier anchor, an out-of-boundary/reordered row **after** it, or a head with **no** prior anchor. Prices are only unverified asks unless the existing source adapter separately establishes their extraction; there is no resale assessment or original-publication/availability claim.

The candidate links, titles and ask figures are **not written** to the JSON head snapshot, diagnostic receipt, GitHub archive or production index. The normal invocation and grouped diagnostics remain aggregate-only. Do not copy direct-link stdout into a shared issue or public commit; review it locally. The initial head deliberately prints no candidate links; there is no qualified prior boundary. A previously completed comparison cannot be reconstructed into links from saved hashes and aggregate receipts: the six identities reported in the 15:39:39 UTC owner SS.com receipt cannot be recovered from those files alone. Later runs may detect additional newcomers, but will not re-emit unchanged earlier first sightings.

This 25-link output limit protects local logs; it is **not** a market exclusion or financial threshold. Every displayed direct URL remains subject to manual confirmation of condition, availability, publication/renewal, shipping and actual economic feasibility. No schedule or source is enabled by the flag.

## Local/cloud comparison protocol

Compare exactly the **same source, route, query and category**, with actual UTC run times, declared user agent, environment, retrieval/robots stage, status and parsed coverage. Browser visibility is context, not proof of permission to automate. A GitHub-run failure and Windows success can indicate environment-dependent access, but must never trigger evasion of a confirmed source denial. Treat HTTP 403, transport reset, unexpected redirect, encoding, robot validation and parser mismatch as separate categories. No collector is automatically enabled by these receipts.

Implementation: `acquisition_head_probe.py`; test contract: `test_acquisition_head_probe.py`. Further Windows runtime, secure app packaging and owner-defined schedules are separate milestones.
