# SS.com Latvian `today/sell` original-publication qualification

As of **2026-12-16**, this source remains `live_tested_partial`: a successful Windows-local comparison demonstrates incremental **first sightings**, not chronologically proven new publications or sale opportunities.

## Observed owner Windows receipt (private)

The owner manually repeated the pinned `acquisition_head_probe.py --source ss-com` route at **14:23:29Z** and **15:39:39Z** on 16 December 2026 using retained local state. The first head contained **32** parsed identity hashes, the second **38**; six were unseen and all preceded the previous recognized nonpromoted head anchor. None of the previous identities disappeared, and no shared relative-order, displayed ask, material or promotion change was detected. These are aggregate program outputs, not independently retrieved listing URLs or a verified local commit. The user had earlier run the same source at **14:22:26Z** with an unchanged 32/32 head at 14:23:29Z.

Private evidence: [owner receipts](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/d7ca98d6f65875c1a01ccba72f53629c63a938ae/research/eu-newest/2026-12-16/integration/windows-head/README.md).

## Official SS.com statements inspected 2026-12-16

- [Editing a listing](https://www.ss.com/lv/feedback/7.html): the site's published FAQ states that text/required fields cannot be edited after publication, but that a seller may delete an advertisement, edit and publish it again. Therefore a later first-seen URL need not prove a distinct physical item or original creation during the polling interval. The site does not say whether every repost is assigned a new stable URL; that remains unknown.
- [SS.com API page](https://www.ss.com/lv/api/): presents a selected-category advertisement **embedding** feature, with code for displaying an SS.com section on an external website, rather than a documented JSON data feed. The visible page alone does not establish a read API, permitted scanner access, posting-date field, endpoint stability or licensing for this project.

These are official documentation statements, not test-run measurements. They do not prove that any of the six observed newcomers were reposts. The `today/sell` route label and stable overlap support targeted discovery, **not** chronological qualification.

## Acceptance gate

Keep the source disabled pending: verify native original posting versus bump/republication semantics on a minimal ordinary first-seen example; distinguish promoted positions from chronological heads; verify price visibility and currency on candidates; verify stable routing and identity across later independent head comparisons; document source access terms and rate expectations. Never infer a completed sale from disappearance, or net profitability from a displayed EUR ask. No additional HTTP request was performed to create this research note.

Existing staging architecture: `acquisition_c08_ss.py` (structural adapter), `acquisition_dispatch.py` (disabled profile), `acquisition_head_probe.py` (single head), and its optional stdout-only `--show-candidates` flag. The preview prints direct links for *future* first sightings only and does not persist seller material, URLs, titles or asks in diagnostics. The earlier six cannot be reconstructed offline from aggregate hashes.
