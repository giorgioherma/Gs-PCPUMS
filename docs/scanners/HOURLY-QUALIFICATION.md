# Combined Windows hourly qualification — prepared, not executed (2026-12-16)

## Round 5 and Facebook offline reader integration — 2026-12-17

Implemented 11 additional saved-page readers in `acquisition_browser_round5.py`, integrated into `acquisition_hourly_readers.py`. Actual owner captures reproduced 377 distinct per-source listing identities, 357 numeric asks; 34 focused tests passed using fetched real dependencies, not mocked imports. Full dry preflight: 91 research IDs, 75 active targets, 32 registered heads, 41 saved-page readers, two missing (Tweakers and Skelbiu). 32 test candidates, 25 transport-pending, 18 method-held (16 reader-present + two missing), zero verified recurring jobs. No marketplace requests, access-gate changes, raw capture publication, valuation changes or schedule. See the [remaining work inventory](HOURLY-REMAINING-WORK.md) for exact evidence and next actions. Earlier numbers below are historical.


## Active remaining-work audit — 2026-12-16

See [current remaining-work inventory](HOURLY-REMAINING-WORK.md) for the authoritative counts and source-by-source next steps. Dry preflight reconfirmed 75 targets, 62 assembled readers, 13 missing, 32 registered candidates, 25 transport-pending and 18 method-held. Round 5 archive inspected: ten promising category captures awaiting parser implementation, Tweakers captured retail Pricewatch instead of classifieds. Owner evidence still needed for Tweakers, Skelbiu, Facebook (Prague pilot), and a real Bolha replay. Owner Windows already has parsel; cloud-only dependency error does not require owner installation. Earlier 76-source counts and capture requests below are historical. No live test or schedule performed.


## Owner scope update — 2026-12-16

Zoll-Auktion is owner-deferred for hourly acquisition (no capture, parser, transport or test work); preserve its historical research. Active roster: 75 marketplace IDs, 62 assembled readers (32 registered, 30 saved-page), 13 missing readers, 18 method-held (including missing readers), 25 transport-pending, zero verified recurring jobs. The earlier 76-source snapshots below are historical. The owner supplied Round 5.zip: 11 category captures, all matching remaining missing-reader source IDs; received, not yet validated for extraction. Keep the archive private. Facebook is one source with 109 candidate city scopes across the 27 EU states, Prague pilot first; [city coverage plan](FACEBOOK-CITY-COVERAGE.md). No live city transport, scheduling, or new qualification is claimed.


Parent staging commit: `3ccd70e7cdf1f11978d9f3795896f3405264ebbf`.

P1–P3 available readers are integrated; remaining missing capture inputs are
explicitly blocked, not silently dropped. This checkpoint prepares the P4
combined test without activating any source or changing the approved route
registry. The prior [integration checkpoint](HOURLY-INTEGRATION-STATUS.md)
remains the source of the missing-capture request list.

## Verified local preflight

| Reader / connection status | Count |
|---|---:|
| Target marketplace IDs | 76 |
| Registered diagnostic readers and routes eligible for a local test | 32 |
| Saved-page readers | 30 |
| Missing reader | 14 |
| Transport pending (reader exists, no registered route) | 25 |
| Method hold (5 readers exist; 14 missing) | 19 |
| Verified actual recurring live executions | 0 |

All 32 registered sources passed local route reconstruction. Their pinned
scopes span 32 distinct origins; these are bounded diagnostic heads, not
complete category/site coverage. Eligibility means a **candidate for
Windows-local validation**, not verified live, newest-first, sale evidence or
approval for recurring production operation.

The earlier missing evidence was rechecked: no new listing-bearing captures
for the 14 missing IDs were found in the supplied project files or Library
filename searches. An owner-saved Bolha zip was located and inspected by
archive member names; it comprises 27 compressed sitemap XML files, not
listing-bearing category HTML. Those historical sitemap contents were not
crawled or used. The existing Bolha original category proof remains a
previously documented capture; a fresh actual offline retest still needs
the category HTML. No new reader was counted at this checkpoint.

## Run on the owner's existing Windows checkout

First update to the latest staging commit and inspect the dry preflight:

```powershell
git pull --ff-only origin staging/hwindex-valuation-alarm
.\.venv\Scripts\python.exe acquisition_hourly_scan.py --qualify
```

When ready for the single coordinated live test:

```powershell
.\.venv\Scripts\python.exe acquisition_hourly_scan.py --qualify --run | Tee-Object -FilePath hourly-qualification.jsonl
```

The command is Windows-local only, sequential, and bounded to two combined
cycles, approximately 3600 seconds start-to-start if the first cycle
finishes within an hour. It prints an initial 76-source plan, per-cycle
aggregate status/observation counts and final repeat-positive sources.
Only registered, non-held routes are attempted by default. Offline-only or
missing sources remain in the plan as pending; they are not requested.
Repeated/promoted listing observations intentionally count again. No
inter-hour deduplication, historical paging, scheduler, raw HTML retention,
valuation changes or automatic source activation. The existing registered
transport's robots checks and origin pacing are unchanged.

If a candidate returns an access denial, transport/parse error, partial
response or no parsed cards, that candidate is paused for the remainder of
this qualification run. Continue the other sources; inspect the affected
source before another attempt. The test stops early if no source remains
eligible for a second read. The result field `observed_both_cycles` reports
two positive reads on a candidate, not an automatic production approval.
An optional `--ebay-api` flag opts into the already implemented official
fallback (requires existing local legitimate credentials); do not use it
for direct-first testing.

The JSONL qualification file contains only source IDs, statuses, timestamps,
counts and non-secret diagnostic error codes; no item titles, listing URLs,
listing IDs, seller details, raw response bodies or credentials. Share it
with the coordinator for evidence-based fixes. Exit code 0 means at least
one source observed both cycles, 2 means no such source, not a finding of
empty marketplaces. Ctrl+C exits without a fabricated completion receipt.

## Exact roster at preflight

| Source | Reader | Transport |
|---|---|---|
| 2dehands | registered_head | registered_head |
| 2ememain | registered_head | registered_head |
| adverts-ie | missing_reader | access_method_pending |
| alio | saved_page_reader | transport_pending |
| allegro | saved_page_reader | transport_pending |
| allegro-lokalnie | registered_head | registered_head |
| andele-mandele | saved_page_reader | transport_pending |
| annonce | saved_page_reader | transport_pending |
| aukcije-hr | saved_page_reader | transport_pending |
| aukro-cz | saved_page_reader | transport_pending |
| aukro-sk | saved_page_reader | transport_pending |
| bakeca | saved_page_reader | transport_pending |
| bazar-bg | registered_head | registered_head |
| bazar-lu | saved_page_reader | transport_pending |
| bazar-sk | registered_head | registered_head |
| bazaraki | saved_page_reader | transport_pending |
| bazos-cz | registered_head | registered_head |
| bazos-sk | registered_head | registered_head |
| blocket | registered_head | registered_head |
| bolha | saved_page_reader | access_method_pending |
| car-gr | missing_reader | access_method_pending |
| custojusto | registered_head | registered_head |
| dba | registered_head | registered_head |
| donedeal | registered_head | registered_head |
| ebay | saved_page_reader | transport_pending |
| facebook-marketplace | missing_reader | access_method_pending |
| guloggratis | registered_head | registered_head |
| hardverapro | missing_reader | access_method_pending |
| hardwarehalle | registered_head | registered_head |
| hood | registered_head | registered_head |
| huuto | registered_head | registered_head |
| hyperinzerce | registered_head | registered_head |
| index-oglasi | missing_reader | access_method_pending |
| insomnia | saved_page_reader | transport_pending |
| jofogas | saved_page_reader | transport_pending |
| kleinanzeigen | missing_reader | access_method_pending |
| lajumate | registered_head | registered_head |
| leboncoin | missing_reader | access_method_pending |
| lento | registered_head | registered_head |
| luxmaart | saved_page_reader | transport_pending |
| maltapark | saved_page_reader | transport_pending |
| markt-de | missing_reader | access_method_pending |
| marktplaats | registered_head | registered_head |
| milanuncios | saved_page_reader | access_method_pending |
| njuskalo | missing_reader | access_method_pending |
| oglasnik | registered_head | registered_head |
| okazii | registered_head | registered_head |
| okidoki | saved_page_reader | transport_pending |
| olux | registered_head | registered_head |
| olx-bg | registered_head | registered_head |
| olx-pl | registered_head | registered_head |
| olx-pt | registered_head | registered_head |
| olx-ro | registered_head | registered_head |
| osta-ee | saved_page_reader | transport_pending |
| paruvendu | registered_head | registered_head |
| publi24 | saved_page_reader | transport_pending |
| quoka | saved_page_reader | transport_pending |
| salomon | saved_page_reader | transport_pending |
| sbazar | saved_page_reader | transport_pending |
| shpock | saved_page_reader | access_method_pending |
| skelbiu | missing_reader | access_method_pending |
| soov | saved_page_reader | access_method_pending |
| sprzedajemy | registered_head | registered_head |
| ss-com | registered_head | registered_head |
| subito | missing_reader | access_method_pending |
| tori | registered_head | registered_head |
| tweakers | missing_reader | access_method_pending |
| vatera | saved_page_reader | transport_pending |
| vavato | registered_head | registered_head |
| vendora | registered_head | registered_head |
| vinted | saved_page_reader | access_method_pending |
| wallapop-es | saved_page_reader | transport_pending |
| wallapop-it | saved_page_reader | transport_pending |
| wallapop-pt | saved_page_reader | transport_pending |
| willhaben | missing_reader | access_method_pending |

## Regression evidence

- Baseline 471 local tests passed; after this change **478 passed**.
- Seven new tests: full 76-source preflight, independent route-preflight
  errors, mock 32-source two-cycle verification with 64 calls and no held
  sources, partial/no-card/403 isolation, lxml parser error isolation, no
  wait on empty candidates, optional eBay and Windows-only gate.
- No real marketplace requests were issued. Mock counts do not count as
  verified live observations. No change to source enable flags or policy,
  route coverage, measurement data, or scheduling.

## Outstanding owner inputs

1. Run the above bounded qualification command on Windows and return the
   aggregate JSONL evidence.
2. In parallel, provide permitted ordinary saved category HTML for the
   14 missing-reader sources listed in the integration checkpoint; for
   Luxmaart/Andele Mandele provide full listing-bearing rendered categories;
   for Bolha provide a fresh permitted category capture to reverify the port.
   No account cookies, passwords or credentials are requested.
3. On actual evidence only, fix problems, qualify eligible transports and
   then move to P5. Do not schedule before the combined validation.
