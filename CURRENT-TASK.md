# PCPUMS — Rolling task log

Branch: dev/marketplaces_solution
Objective: hourly newest-listing acquisition → complete local snapshots → offline resolution → HWIndex/existing reference screening → alerts.
Owner decision: independent market intelligence retired; old instructions inactive. Production promotion requires owner approval.
Previous log: Git history of CURRENT-TASK.md before this replacement; historical instructions are inactive.

## Active tasks
- **T-05 — Facebook acquisition qualification | IN PROGRESS.** Checkpoint 2026-12-20, implementation f2f29cfcd4eeb2c585ae00d0e2208a4b0cac6257. Owner live RTX run: 27/27 exit 0, 648 records (not unique), zero parser errors, 26/26 native transitions with 24/24 structured/rendered ID agreement, 140.11s total vs earlier 666.33s. Authenticated extra-page probe previously passed 48 structured records. Acceptance remaining: repeated-run reliability, complete snapshot replay and safeguards. Next: incremental history and conditional pagination, then four-keyword orchestration (projected 560.44s before pagination). Do not optimize speed further without evidence of need.
  - Open gaps: native applied centre not independently verified (city_verified=false); NL Maarsen resolved ID differs from final route ID; initial search uses registry ID; coordinate tolerance provisional; 500km validated at keyword start only. Verify route provenance, privacy of authenticated snapshots, CI and failure isolation before promotion. Preserve last valid snapshots. No production changes.
- **T-01 — Marketplace acquisition coverage | IN PROGRESS.** Mandatory Bolha, eBay, Vinted, Wallapop, Facebook; continue other eligible sources. Acceptance: bounded permitted captures, complete delivered fields, last-valid snapshot retention, recorded coverage. Evidence: data/marketplace-coverage-ledger.json (Dec 17 baseline, 38 pass/6 partial of 75); later local results require reconciliation. Bolha owner-tested 26/26 cards/prices. Facebook full single-keyword head sweep locally passed; see T-05 for remaining qualification. Next: reconcile latest local/branch results and continue eBay.
- **T-02 — Offline resolver linkage | OPEN.** Replay snapshots without network; normalize, recognize, classify, use cached FX and existing valuation references, produce alerts. Acceptance: verified end-to-end replay, field preservation and failure isolation. Next: inspect actual interfaces after acquisition coverage.
- **T-03 — Production promotion | WAITING.** Requires completed marketplace integration, verification and owner approval. No schedule change.
- **T-04 — Documentation reconciliation | OPEN.** Check remaining legacy references and historical contract ownership; no revival of retired market research.

## Completed tasks (latest 10 maximum; newest first)
- **D-06 | 2026-12-20 — Rolling log rules.** AGENTS updated and read back; 2b14c91.
- **D-05 | 2026-12-20 — Retire market intelligence.** Active spec deleted; reference-only valuation policy; 3c4185b; documentation only.
- **D-04 | 2026-12-20 — Scanner specifications.** Opportunity, roster and qualification consolidated; verified readback.
- **D-03 | 2026-12-20 — Operations.** Development/production boundaries and recovery consolidated; verified readback.
- **D-02 | 2026-12-20 — Architecture and valuation documentation.** Snapshot-first design consolidated; verified readback.
- **D-01 | 2026-12-20 — Agent rules.** Compact initialization and document ownership established; verified readback.

## Maintenance
Follow AGENTS rule 5. Add agreed tasks before execution; update in place. Move verified completions to top of history with date, result, commit and test/evidence; trim oldest beyond 10. Keep unresolved tasks active. Use Git history for older records; no accumulating archive. Target 50 lines; reconcile concurrent changes before commit.
