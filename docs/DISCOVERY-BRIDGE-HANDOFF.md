# B3 — discovery evaluation bridge handoff

Status: implementation and isolated actual-index replay passed. Ready for primary-agent integration; no merge, schedule change, production index or ledger write, shared source/document edits, or new marketplace collection.

## Revisions and verification

- Engine implementation branch: `dev/discovery-evaluation-bridge`, tested source `51ebf828cb785fce7d9e9c797a55fecf08825c36`, based on `5e229956e4969e7f552bda27f87b029c13168f05` (160 tests).
- Private frozen input: `a95fd3a78e07495a44aeadbb02a7f7a734ce8e1e`; index revision `0e570e13ee2d68adddf0862a872b47a2f2055ba6b14bdb656b06a8d80d9d5c4f`.
- Existing verified Scanner A snapshot revision `61584eeb723d48eaf6d386717ef235ed5d403a2644ab5225d9de1d1258731fd1`. Reproduced the exact existing B2 reviewed archive/overlay result using Scanner A and verified its digest; two provisional singleton references, zero paid references. No new valuation system or admission.
- [Private isolated CI run 49419545472](https://github.com/giorgioherma/Gs-PCPUMS-Data/actions/runs/49419545472), job 152116020679, workflow commit `a0045ae9882b4d3b971013fe5f32ea78f1e6c92f`. Reused the existing verification workflow path on separate private branch `dev/private-discovery-bridge-verify`, not A's verification branch or production. 172/172 full engine tests passed (12 B3 tests).
- Latest engine main at final check `666dbe2edfcfd426065695bc0878355f25ea97a8`; only primary ledger module/tests and shared docs changed relative to B3 base. No shared implementation overlap. Latest private main `c4392bc9dc65d3036b74c0c887d3b77d5a804062` retains byte-identical production discovery index blob `951df74b5acf51b9ff64c454b2f57613adf478e2`. No B3 private main writes.

## Interface

`discovery_bridge.run(index, snapshot, document, previous=None)` returns a sealed report: recognition results, triage decisions, optional actual Scanner B opportunity results, unresolved gaps, exact staged acknowledgements, pending keys, revaluation keys and counters. It is pure and offline. `snapshot` is the existing verified scanner-market-v1 or None; a requested missing, mismatched, corrupt or future snapshot fails validation. No age limit is invented; absent caller-approved max_valuation_age_seconds does not establish freshness. No unsupported economic completion. Cache hits retain original evaluation time and age; they are not refreshed observations.

`discovery_bridge.apply(index, snapshot, document, report)` returns a disposable staged index. It independently recomputes proposed final results from the reviewed inputs, checks the exact base index, material, valuation, request, catalog and implementation revisions, rejects stale/forged/duplicate acknowledgements, and uses discovery_index.advance for the existing state transition contract. Source traversal checkpoints and last discovery cutoff are restored unchanged because a review is not a marketplace scan. Empty acknowledgements leave the index identical. Caller owns guarded publication; do not overwrite production from this branch.

Request shape: `cutoff` (UTC Z), `valuation_revision` (exact snapshot digest or null), optional explicit nonnegative `max_valuation_age_seconds` and `max_acquisition_age_seconds` (no hardcoded TTL), optional `reviews` and `image_reviews` mappings keyed by canonical discovery key. For each review supply exact `material_revision`, `proof`, `facts` (reviewed status/offer/price/origin/kind/evidence; exact reviewed MATCH cohort and match_proof for direct routes; source_observed_utc/source_time_proof or live_status_proof for status chronology; fixed-price proof, native amount/currency and conversion proof for non-EUR), and where applicable `resolutions` for conflicting fields, existing Scanner B `candidate` routes/contents/risk, and explicit `completion_proof`. Do not invent any of these fields from recognition. Review changed material through the index first; stale overlays fail safely. For reviewed image evidence supply exact material_revision, proof, indexed evidence reference, photos with original indexed URL, state read/unreadable, kind, region and reading as applicable. URLs alone never count as inspections.

CLI:
```sh
python discovery_bridge.py index.json request.json --valuation scanner-market-v1.json > staged-review.json
python discovery_bridge.py index.json request.json --valuation scanner-market-v1.json --previous staged-review.json > repeat-review.json
python discovery_bridge.py index.json request.json --valuation scanner-market-v1.json --apply-report staged-review.json > staged-index.json
python -m unittest -v
```

Successful unchanged pending work is reused when material, review, valuation, policy/freshness class and executable content match. Recognition may be reused across valuation-only changes. Failed attempts are not cached as successes. Completed evaluated records with a changed/missing/stale valuation are surfaced for revaluation; without new reviewed evidence their prior acknowledgement remains historical in the index, not a current economic evaluation. Archive/exclude requires reviewed proof and explicit completion; terminal/excluded reviews do not reopen solely because market valuation changes. Known shared physical acquisition aliases are held for reconciliation; uncertain identities, conflicts, non-EUR conversion gaps, unknown conditions, partial inventories, missing costs/access and missing references remain reviewable. Existing opportunity engine self-exclusion and approximate/paid separation are preserved. A cache digest detects accidental alteration; it is not an authentication signature, and a cached report is never independent authority for a final acknowledgement.

## Actual replay coverage

| Metric | Count |
|---|---:|
| Original index records / stable IDs | 168 / 166 |
| Indexed text / title / description records | 109 / 109 / 55 |
| Empty material records | 59 |
| Records with model-shaped claims | 58 |
| Records with compatible catalog IDs | 42 |
| Records with at least one catalog_candidate | 37 |
| Records with specification claims | 41 |
| Non-title fields add compatible catalog IDs | 8 |
| Archived reviewed images / distinct ads | 10 / 7 |
| Photo readings add compatible catalog IDs beyond other fields | 0 |
| Recognition warnings / material conflict records | 2 / 9 |
| Explicit indexed price-alternative conflicts | 0 |
| Archived status review overlays | 34 |
| Retained / pending / failed / actual economically evaluated | 168 / 168 / 0 / 0 |

Counts are recognition claims and catalog coverage, not verified included hardware, physical inventory, source recall, precision or working condition. Photo readings came from previously archived direct inspections; no new images inspected. They remain useful context even without incremental catalog IDs. Empty material and URL-only records are not silently discarded; no slug-based model inference. Existing source observations have no verified fresh acquisition chronology or complete reviewed route input. No owner-approved valuation age limit was supplied for actual replay. Thus all real leads stay pending; no economically actionable real acquisition or false completion claimed.

| Execution check | Result |
|---|---|
| Initial pass | 168 recognition and triage work executions, zero failures |
| Exact repeat | 168 cache hits, zero recognition and triage reruns |
| One synthetic material change in disposable index | 1 recognition/work execution, 167 reused |
| Injected recognition failure | 1 failed, 168 pending; retry 1 run / 167 reused |
| Stale acknowledgement base, resealed corrupted valuation | Rejected |
| Original private index | Verified unchanged |
| Synthetic reviewed acquisition with actual pinned market reference | Existing triage and opportunity path executed; separate provisional net, no paid-price promotion; exact acknowledgement staged/applied on disposable fixture |

The actual-reference economic test uses a deliberately synthetic acquisition, zero fixture costs and explicit fixture freshness policy. It is not a real listing, price, recommendation or market admission. Synthetic tests additionally cover price ambiguity, unknown condition, incomplete costs, image revision binding, unavailable/stale valuation, aliases/self-exclusion, stale/forged acknowledgement, failure and retry. Runtime observed in one CI replay is not a production performance benchmark.

## Primary-agent integration

1. Review the two executable files and this standalone handoff. Reconcile against current engine main; no shared source modifications are needed by B3.
2. Use the existing A3 validated ledger snapshot and immutable revision, with caller-approved freshness policy. Provide actual revision-bound reviewed offer facts and optional reviewed image evidence. Reuse last verified staged report for incremental execution; do not pass stale review overlays as new evidence.
3. For final acknowledgements use apply on a disposable index, compare checkpoint preservation and pending counts, then perform A's guarded publication/readback. Do not equate recognition with lifecycle ingestion or mark pending records evaluated.
4. Run integrated current-engine regressions and actual archive/index replay before operational wiring. Real economically evaluated acquisition count remains zero until reviewed current acquisition evidence and matched route inputs exist.

## Machine-readable replay summary

```json
{
  "changed": {
    "failed": 0,
    "needs_revaluation": 0,
    "pending": 168,
    "recognition_reused": 167,
    "recognition_run": 1,
    "reviewed_opportunities": 0,
    "skipped_final": 0,
    "staged_final": 0,
    "total_records": 168,
    "work_reused": 167,
    "work_run": 1
  },
  "description_records": 55,
  "empty_material_records": 59,
  "first": {
    "failed": 0,
    "needs_revaluation": 0,
    "pending": 168,
    "recognition_reused": 0,
    "recognition_run": 168,
    "reviewed_opportunities": 0,
    "skipped_final": 0,
    "staged_final": 0,
    "total_records": 168,
    "work_reused": 0,
    "work_run": 168
  },
  "first_wall_seconds": 0.043,
  "incremental_non_title_ids": 8,
  "incremental_photo_ids": 0,
  "index_revision": "0e570e13ee2d68adddf0862a872b47a2f2055ba6b14bdb656b06a8d80d9d5c4f",
  "indexed_text_records": 109,
  "inspected_image_records": 7,
  "inspected_images": 10,
  "original_records": 168,
  "records_with_catalog_candidate": 37,
  "records_with_compatible_catalog_ids": 42,
  "records_with_material_conflicts": 9,
  "records_with_model_claims": 58,
  "records_with_price_conflicts": 0,
  "records_with_recognition_warnings": 2,
  "records_with_specification_claims": 41,
  "repeat": {
    "failed": 0,
    "needs_revaluation": 0,
    "pending": 168,
    "recognition_reused": 168,
    "recognition_run": 0,
    "reviewed_opportunities": 0,
    "skipped_final": 0,
    "staged_final": 0,
    "total_records": 168,
    "work_reused": 168,
    "work_run": 0
  },
  "resealed_valuation_rejected": true,
  "retry": {
    "failed": 0,
    "needs_revaluation": 0,
    "pending": 168,
    "recognition_reused": 167,
    "recognition_run": 1,
    "reviewed_opportunities": 0,
    "skipped_final": 0,
    "staged_final": 0,
    "total_records": 168,
    "work_reused": 167,
    "work_run": 1
  },
  "reviewed_status_overlays": 34,
  "snapshot_revision": "61584eeb723d48eaf6d386717ef235ed5d403a2644ab5225d9de1d1258731fd1",
  "stable_ids": 166,
  "stale_rejected": true,
  "synthetic_provisional_net_eur": "69",
  "synthetic_real_reference_route": true,
  "synthetic_reference_sku": "AMD Ryzen 5 3600",
  "title_records": 109,
  "triage_counts": {
    "retain": 168
  },
  "unchanged_production_index": true
}
```
