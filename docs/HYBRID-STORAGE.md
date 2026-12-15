# Hybrid storage — staged implementation

Owner approved using 10 GB available Google Drive capacity for bulk data, retaining GitHub as engine and private publication-manifest/report authority. No financial or screening policy change.

## Contract

- Private Drive immutable gzip JSON objects; partition by marketplace hash and stable canonical identity hash (64 buckets per source initially). No mutable Drive "current" pointer. A private Git ref/manifest lease is the only commit point; upload changed objects, exact readback, reconstruct and verify logical state, independently replay, then compare-and-swap Git ref. Interrupted uploads are unreferenced objects, never a partial live snapshot.
- Preserve discovery-index-v1 and discovery-bridge-v1 logical revisions. Keep prior logical manifests for recovery. No deletion until verified reachability and owner-approved retention.
- Optional `compact_deferred_cache: true` in bridge request: only unreviewed summary deferrals omit detailed recognition data. Retain decision, evidence-bearing detail_screen, material/valuation/work revisions and timestamps. Exact work lease skips recognition and median screen; changed material, valuation, freshness, catalog, alias, overlay or image review recomputes. Detailed candidates and reviewed rows retain full results. Default remains existing full report pending consumer verification.
- Initial partition adapter still materializes entire logical state, groups and hashes every shard. Changed-object transfer is incremental, not yet bounded-memory processing. Measure full 100k/300k workload; do not infer capacity from compression or fixture results.
- Drive binary upload requires a connector file reference; no conditional binary update exposed. Use immutable uploads, verified digest and private Git pointer. Actual file transfer from engine runtime to Drive and scheduled access require a decisive end-to-end test before cutover.

## Stage and rollback

`hybrid_storage.stage` and `restore` accept a put/get transport. DirectoryObjects is an offline reference, not a live Drive integration. Stage under isolated branch; verify exact reconstructed index/report and old manifest recovery. Existing production readers, data, schedules, and Agent 2 staging untouched. Production migration requires private manifest schema/transport integration with operational_run and real baseline replay, including Agent 2 immutable handoff; do not use partial migration as production.

No quota enforcement or automatic cleanup has been implemented. Folder IDs and operational locator manifests belong in private data, not public engine.

## Implemented transport and operational pointer

DriveObjects uses documented Drive v3 resumable create and files.get alt=media, authenticated by a caller-managed token provider; verifies folder and object privacy, parent, length, available provider checksum and exact content. No OAuth secrets or folder IDs in public code. See https://developers.google.com/workspace/drive/api/guides/manage-uploads and https://developers.google.com/workspace/drive/api/guides/manage-downloads. hybrid_operational.pack_run/restore_run/stage_next bind the compressed object manifest to the existing complete run manifest, history and comparisons, perform independent staged replay and check exact readback. The caller still owns atomic private Git ref publication. CI 49437337123 passed 206/206; REST calls tested with mock response only. Live file handoff failed twice through the connector; no production pointer exists. Decisive next experiment: run authenticated DriveObjects.put/get from the intended runner using owner-authorized OAuth, then test scheduled consumption. Do not paste credentials into chat or commit them. No production migration until that succeeds.


**Verified private migration/replay:** CI 49437538999, passed all 206 tests and exact legacy restoration. 180 records, 266,492 compressed bytes across 278 objects. Agent 2 immutable handoff replayed to 200 records, 21 admitted provisional sale-associated rows, zero failed screen work, zero final acknowledgements, zero deferrals, 200 pending. The 200-record staged run contained 323,532 bytes across 314 objects, 178 changed and 136 reused. Previous exact run restored unchanged. No production publication or live Drive transfer. The fixed 64 buckets per source create too many tiny objects at pilot scale; before live publication use measured small-source coalescing/adaptive partitioning without changing canonical identities or logical revisions. Mixed 100k storage and screening CI step completed successfully; 300k step in progress at checkpoint. These are engineering fixtures, not acquisition coverage.
