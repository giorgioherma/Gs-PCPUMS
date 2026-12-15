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
