# PCPUMS — Rolling task log

Branch: dev/marketplaces_solution
Objective: hourly newest-listing acquisition → complete local snapshots → offline resolution → HWIndex/existing reference screening → alerts.
Owner decision: independent market intelligence retired; old instructions inactive. Production promotion requires owner approval.
Previous log: Git history of CURRENT-TASK.md before this replacement; historical instructions are inactive.

## Active tasks
- **T-05 — Facebook performance | IN PROGRESS.** Shared browser/context, native city switching and structured response extraction; owner verified AT→BE 24/24, full batch blocked by login overlay. One-scroll probe confirmed movement and has_next_page=true but no extra response. Owner approved persistent manual-login profile outside repo. Acceptance: authenticated reuse, bounded extra batch, complete snapshots, multi-city timing and access safeguards. Next: implement login/profile modes and owner live-test; incremental history follows qualification.
- **T-01 — Marketplace acquisition coverage | IN PROGRESS.** Mandatory Bolha, eBay, Vinted, Wallapop, Facebook; continue other eligible sources. Acceptance: bounded permitted captures, complete delivered fields, last-valid snapshot retention, recorded coverage. Evidence: data/marketplace-coverage-ledger.json (Dec 17 baseline, 38 pass/6 partial of 75); later local results require reconciliation. Bolha owner-tested 26/26 cards/prices. Facebook owner-reported 24/head, 500 km, first version bounded head; verify current code/receipts before claiming completion. Next: reconcile latest local/branch results and continue eBay.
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
