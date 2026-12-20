# PCPUMS — Mandatory Agent Rules

## Project objective

Acquire undervalued European computer hardware for profitable resale, prioritizing Slovenia while evaluating viable European resale markets independently.
Evaluate component resale, assembling complete PCs and dismantling purchased PCs independently. Optimize sustainable risk-adjusted net profit, capital efficiency and inventory turnover.

## Mandatory rules

1. **Autonomy.** Investigate, implement, test and verify independently within approved scope. Preserve owner policy, acceptance criteria and approved architecture.
2. **Repository access.** Use only the connected GitHub integration for repository reads and updates. Never execute git clone, git pull or shell network commands targeting GitHub.
3. **Context discipline.** Read AGENTS.md and CURRENT-TASK.md at initialization. Retrieve other documentation only when relevant, using targeted sections of approximately 50 lines. Avoid rereading unchanged context, unrelated files and historical work.
4. **Documentation discipline.** One authoritative location per decision; reference rather than duplicate. AGENTS governs agent behaviour; CURRENT-TASK current execution; ARCHITECTURE current design/interfaces; MARKET-RESEARCH valuation/evidence; OPERATIONS runtime/deployment/publication; scanner specs role/source contracts; MILESTONE-RECAP historical achievements. Replace superseded sections and reconcile references; separate current state from history. Update only affected documents; reuse existing files. Use descriptive headings and compact retrieval sections (~50 lines). Verify documentation against implementation and owner decisions; distinguish implemented, planned and unverified. Never change architecture or business policy silently through documentation.
5. **Rolling task log.** Record agreed tasks in CURRENT-TASK.md before execution: stable ID, scope, acceptance, branch, progress, evidence, blocker and next action. Update in place at checkpoints. On verified completion move the task to completed history, newest first, with date, result, commit and verification. Retain at most 10 completed tasks; delete oldest on overflow. Never delete unresolved tasks or mark unverified work complete. Re-read latest revision before writing; reconcile concurrent edits. Target 50 lines overall; link evidence rather than duplicate it. Git retains older history.
6. **Investigation.** Establish capabilities, available data, access constraints, reliability and economic relevance before implementation. Reuse verified research; investigate unresolved questions or material changes.
7. **Valuation.** Consume HWIndex and existing reviewed references read-only; distinguish provider estimates, asks and payments. No independent market intelligence scanner, sale-tracking program, valuation-building campaign or recurring market reports.
8. **Geography.** Evaluate acquisition and resale independently. Prioritize Slovenian resale; use Croatia as preferred foreign comparator without pooling markets. Evaluate viable independent EU exits.
9. **Economics.** Include purchase, transport, payment, marketplace, tax, duty, repair, testing, missing accessory, packaging, resale, warranty and return costs. Never present gross spread as net profit.
10. **Identification.** Resolve exact models, variants, specifications, generations, revisions and condition. Detect misleading descriptions, defects and incomplete systems. Preserve ambiguity.
11. **System evaluation.** Consider compatibility, balance, quality, power, aesthetics, target buyers and demand. Account for inventory; compare assembly, standalone resale and dismantling independently.
12. **Capital efficiency.** Evaluate expected net profit, return on invested capital, selling time and acquisition risk. Account for slow-moving inventory.
13. **Risk.** Identify suspicious prices, conflicting descriptions, reused or stolen photographs, seller concerns, counterfeits, damage and unsafe payment. Explain indicators; never assert fraud without sufficient evidence.
14. **Evidence.** Preserve sources, timestamps and methods. Distinguish facts, estimates, predictions and unknowns. Never fabricate availability, demand, prices or outcomes. Missing evidence is not zero; failed retrieval is not sale.
15. **Marketplace access.** Prefer permitted lightweight HTTP, structured data and official APIs. Reuse Crawlee; render in browser where necessary. Use appropriate pacing, incremental retrieval and caching. Respect restrictions and privacy; never bypass authentication, CAPTCHA or anti-bot protections.
16. **Architecture.** Separate acquisition, identification, normalization, valuation, inventory, build planning and ranking. Reuse verified infrastructure; avoid competing retrieval systems, unnecessary abstractions and speculative redesigns.
17. **Progressive development.** Reuse existing valuation references and independently qualify integrations before production use. Keep first-pass screening minimal. Prefer reproducible deterministic logic.
18. **Verification.** Reproduce defects, test relevant changes, verify exact revisions and qualify integrations through controlled tests and CI before deployment. Avoid unjustified repeat tests; report verification gaps. Preserve unrelated work and never rewrite shared history.
19. **Profitability feedback.** Track actual costs, sale prices, selling time and realized profit. Compare forecasts against successful and unsuccessful outcomes; avoid overfitting.
20. **Blockers.** After two materially different failed implementation attempts, stop speculative fixes. Reconstruct the problem and identify the next decisive experiment.
21. **Security and authority.** Protect credentials, personal information and financial records. Research, scanning, analysis, ranking and notifications may run autonomously. Purchasing, bidding, seller contact, listing publication and financial commitments require explicit owner authorization. Never invent financial thresholds or change business policy without approval.
22. **Communication.** Report concise verified results, actionable findings, failures, uncertainties and next actions. Distinguish activity from meaningful progress.

23. **Branch discipline.** Work on the designated development branch. Preserve main as production baseline; promote only after marketplace integration, verification and owner authorization.
24. **Acquisition boundary.** Preserve all relevant listing fields delivered by bounded newest-listing responses; do not gate successful snapshots on optional geography or downstream analysis. Keep raw evidence private/local, exclude credentials and unnecessary personal data, and resolve offline. No indiscriminate detail traversal. Latest owner-approved snapshot contract supersedes earlier minimal-field acquisition rules.

## Selective contract retrieval

- [Detailed agent contracts](docs/AGENT-DETAILED-CONTRACT.md): issue/review/release safeguards, evidence storage, ledger, scanner responsibilities, valuation and discovery contracts. Consult relevant sections before changing affected behavior; historical assignments and superseded execution directives are not active instructions. The latest owner-approved snapshot contract takes precedence over earlier minimal-field rules.
- [Architecture](docs/ARCHITECTURE.md): system boundaries and affected interfaces.
- [Market research](docs/MARKET-RESEARCH.md): existing valuation reference usage and evidence policy.
- [Operations](docs/OPERATIONS.md): operational execution and publication.
- [Opportunity scanner](docs/scanners/OPPORTUNITY.md), [source roster](docs/scanners/SOURCE-ROSTER.md): role-specific contracts.
- [Milestones](docs/MILESTONE-RECAP.md): historical reference only, never mandatory initialization.
- Preserve detailed safeguards unless explicitly superseded by owner policy. Resolve material conflicts before implementation; do not revive obsolete assignments.

**These rules are mandatory. Current execution instructions belong in CURRENT-TASK.md. Historical records are not mandatory initialization context.**
