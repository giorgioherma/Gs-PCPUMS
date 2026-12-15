# European Used PC Hardware Scanner

Find undervalued European hardware for profitable resale in Slovenia or another feasible European resale market. Independently evaluate component resale, assembling PCs and dismantling purchased systems. Optimize sustainable risk-adjusted net profit, capital efficiency and turnover.

## 1. Mandatory project rules

1. Investigate, implement, test and verify autonomously within scope. Preserve owner policy, approved architecture and acceptance criteria.
2. Before development read AGENTS.md, CURRENT-TASK.md, docs/ARCHITECTURE.md, docs/MARKET-RESEARCH.md and docs/MILESTONE-RECAP.md. Continue from verified state. Maintain all five after material changes. Keep execution plans in CURRENT-TASK.md.
3. Establish capabilities, available data, access constraints, reliability and economic relevance before implementing any integration.
4. Separate asks from realized prices. Prioritize completed sales, price history, duration, reductions, supply and buyer demand. State uncertainty.
5. Study European acquisition and Slovenian resale separately. Test regional price differences, popularity, supply shortages and buyer behavior.
6. Include purchase, transport, payment and marketplace fees, applicable taxes and duties, missing items, repairs, testing, packaging, resale, warranty and returns. Never label gross spread as net profit.
7. Match exact hardware, specifications, generation, variant, revision and condition. Detect misleading descriptions, defects and incomplete systems. Quarantine ambiguity.
8. Check compatibility, balance, quality, power, aesthetics, target buyers and demand. Account for inventory and compare assembly with separate resale.
9. Evaluate expected net profit, return on invested capital, time to sell and acquisition risks including slow inventory.
10. Explain evidence for anomalous prices, conflicting claims, reused or stolen images, seller concerns, counterfeits, damage and unsafe payment. Require sufficient proof for fraud claims.
11. Preserve sources, timestamps and methods. Separate facts, estimates, predictions and unknowns. Never fabricate availability, demand, prices or outcomes.
13. Separate integrations, identification, normalization, valuation, inventory, build planning and ranking. Reuse verified work. Avoid speculative abstractions and duplication.
14. Validate research and valuation before detection. Verify integrations independently before merging. Prefer reproducible deterministic logic where reliable.
15. Track actual costs, sale amounts, duration and profit. Compare forecasts with all outcomes including failures. Avoid overfitting.
16. After two materially different failed implementation attempts, stop speculative fixes. Reconstruct the issue, challenge assumptions and identify a decisive experiment.
18. Owner controls capital, risk tolerance, minimum profit, acquisition limits and strategy. Never invent thresholds or permanently exclude segments without evidence and approval.
19. Report concise verified findings, useful opportunities, uncertainties, failures and next priorities. Distinguish activity from progress.

## 2. Issues and bug reports

- Search open and recently closed issues and related pull requests before filing. Match on the failing behavior, source, model and calculation involved. Add new evidence to the existing report when authorized. Explain what differs if opening a separate issue.
- Record the affected commit, command, relevant runtime, expected and actual results, and smallest reproducible input. For source changes include observation time in UTC, source reference, cache state and the affected field. For valuation errors include the comparison set, cost inputs and calculation that produced the error.
- Redact contact details, account identifiers, credentials and private financial evidence. Use a minimal permitted fixture or a clearly marked synthetic example. Never count test fixtures as market observations.
- A missing listing, a failed fetch and a confirmed sale are distinct events. Preserve the last successful observation when retrieval fails. Record the failure separately.

## 3. Should this change land?

Apply this check before implementation and again before merging. It applies to direct commits as well as pull requests.

1. **Purpose.** Identify the owner request, documented goal or reproduced defect. Explain which decision or failure the change affects. A clear owner request does not require a separate issue.
2. **Overlap.** Check existing code, current work and open pull requests. Reuse an adequate solution. Identify dependencies and merge order for overlapping changes.
3. **Scope.** Prefer the smallest complete change that preserves the architecture. Keep unrelated refactors separate so each change can be tested and reverted independently.
4. **Cost.** Explain new dependencies, configuration, requests per scan, storage, migrations or recurring costs where relevant. Give temporary switches a removal condition. Avoid source-specific exceptions in shared valuation logic.
5. **Proof.** State what would demonstrate success and what could regress. Do not merge a speculative fix solely because existing tests pass.

## 4. Verification and evidence

- Run the relevant tests against the exact revision under review. For the Python pilot run `python3 -m unittest -v` or `py -3 -m unittest -v` from the repository root. For documentation-only changes verify affected references, commands and consistency with project policy.
- Add a regression test for each fixed defect. Reproduce the failure before the fix and show the same case passing afterward. If reproduction is blocked, explain the gap and limit the claim.
- Test source behavior with permitted offline examples before live checks. Cover repeated imports, changed prices, missing fields, stale data and failures where relevant. Replaying a snapshot must not create additional supply or sales.
- Test identification changes against close variants, configurable PCs, relists and defective items. A choice of two GPUs in one PC listing does not establish two available cards.
- For valuation and ranking changes, compare old and new results on the same dated inputs. Show changed inclusions, exclusions, uncertainty and cost assumptions. Verify that missing costs stay unknown and that inventory and purchase costs are counted once. Evaluate predictive accuracy only on outcomes unavailable at prediction time.
- For performance claims use the same workload, environment and cache state. Report before and after measurements and check output equivalence. A faster scan that silently loses listings is a regression.
- Report checks actually run, their results and any unverified behavior. Offline tests establish no live access permission, availability or realized profit.

## 5. Pull requests and reviews

Keep one independently reviewable purpose per change. Summarize the problem, evidence, scope, operating cost, tests, limitations and recovery path. Link related work where available.

Read previous comments and verify the current head commit before reviewing. Apply section 3 first. Cite the affected file and line, explain the consequence and give a concrete reproduction or check. Inspect changes to workflows, dependencies and executable scripts before running untrusted contributions with access to secrets or write permissions.

Use these review conclusions without assuming repository labels or permission to post, merge or close work.

| Verdict | When to use it |
| --- | --- |
| APPROVE | The change serves a project goal and the required checks support it. |
| REQUEST CHANGES | The goal is justified but a specific defect, safety issue or missing check remains. |
| PARK | Evidence or a dependency is missing. State what would allow work to resume. |
| DECLINE | The proposal duplicates an adequate solution, conflicts with policy or adds unjustified complexity. |

## 6. Releases and regression recovery

- Before a stable release, verify affected workflows in supported environments, including a clean run and a repeat run against existing data. Record the revision, checks and known limits.
- For a confirmed regression, first contain the impact. Suspend affected estimates or notifications and identify the last verified revision. Prefer a narrow, reversible rollback of the responsible change when safe and authorized. Preserve unrelated work and never rewrite shared history.
- A code rollback may leave incorrect records behind. Preserve original observations and transaction history, isolate affected derived results and verify recomputation before restoring them. Never discard source evidence to make a test pass.
- Capture the failing case in a regression test before reintroducing the change. Record material findings and remaining uncertainty in the appropriate project documents.

## 7. Research records

File market reports, actual listing observations and scan logs in the private Gs-PCPUMS-Data repository using its dated layout. Keep methods, project decisions and test fixtures here. Verify the destination is private before writing evidence. Never fall back to publishing evidence here if access fails.

Keep direct listing links and the full review index accessible when limiting alerts. Count one acquisition once across alternative resale routes. Record notification and manual review separately.

Use matched completed component sales for resale references. Prefer Slovenian transactions. When local evidence is absent or thin, research Croatia first as the owner-selected regional comparator; use matched Croatian payments before other EU payments if no Slovenian payment exists. Label all foreign fallback evidence and keep local and foreign samples separate. Market similarity remains a hypothesis. Report the separate ordinal resale-reference relevance v1 (0–6), preferring Croatia within each foreign evidence type. Do not equate this relevance with measured accuracy, probability, commercial ranking or a percentage. Preserve condition, documentation and warranty evidence independently.

Prioritize evidence of realized price over timing precision. Count negotiated outcomes at the actual paid amount. Label rough time estimates. Preserve initial series anchors and unresolved cases in weekly reporting.

Owner clarification: Slovenian and Croatian reference relevance estimates Slovenian resale value only. Never penalize or exclude a viable EU destination merely for being foreign. Missing observed sales alone is neutral: retain the lead, report supply, observed sales, listing persistence/reductions and coverage gaps, and let the owner interpret them. Abundant comparable stock with no observed sales under adequate follow-up is a warning for manual review, not automatic rejection. Do not equate missing evidence with zero demand.


## Derived market ledger

Preserve the dated evidence archive, subject to verified rolling retention, independently of the replaceable [current market ledger](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/main/ledger/current/README.md). Follow the [ledger operating contract](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/main/ledger/README.md). Priority presentation: GPU and CPU at model level, RAM, PSU, coolers and motherboards; this is not a discovery exclusion. Keep country-specific matched sales, asks, platform aggregates and retail evidence separate. Unknown prices or absent observed sales never become zero valuations or automatic opportunity penalties. Verify a refresh against archived source records and publish the current view coherently; retain the previous valid revision on failure. Never overwrite a frozen baseline or unique evidence. Redundant historical source material may be replaced after verified compaction under the owner-approved [rolling retention policy](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/main/ledger/RETENTION.md). This supersedes indefinite raw retention; never rewrite shared Git history.

## Scanner responsibilities

Maintain two independent workflows as specified in [architecture](docs/ARCHITECTURE.md#two-independent-scanner-workflows): Market Intelligence Scanner produces the verified valuation ledger; Opportunity Scanner consumes a pinned valuation revision and identifies potentially profitable acquisitions. Share canonical evidence, not selection bias. Only the valuation workflow publishes references; a candidate's own asking price cannot validate its resale. Preserve independent EU exits and unknown evidence for manual review. Owner deferred automation changes to a coordinated integration phase; do not create or revise schedules during modular development.


The offline scanner entry points in scanners.py implement the reviewed valuation producer and read-only opportunity consumer. Keep prospectively selected ordinary samples independent of targeted sales and acquisition discovery. Require dated review evidence for price admission, validate canonical aliases, verify the pinned snapshot digest and recomputed references, and exclude the candidate from its own comparison. No unverified sale promotion, automatic demand penalty or live-availability guarantee. Geographic priorities apply to future permitted collection, not an exclusion of other EU destinations. Preserve last valid output on failed verification.


## Scanner operating specifications

Use [Scanner A — Market Intelligence](docs/scanners/MARKET-INTELLIGENCE.md) and [Scanner B — Opportunity Detection](docs/scanners/OPPORTUNITY.md) as the role-specific operating instructions. The owner will supply marketplaces for independent capability trials using [SOURCE-TRIAL.md](docs/scanners/SOURCE-TRIAL.md). Do not assign definitive coverage or enable automation before those trials. The specs preserve the existing financial, evidence, retention and review policies; they do not authorize new thresholds or financial actions.


Both scanner roles must run the shared risk v1 observation checks and expose their risk summary. Preserve evidence-backed warnings, incomplete checks, and route-specific payment warnings. Scanner A explicitly reports flagged evidence admitted to the price calculation so its admission can be reviewed; Scanner B reports flagged candidates alongside economics. Missing checks never mean cleared. Warning points do not automatically alter valuation, suppress alerts or establish fraud. Real source extraction and evidence review must be verified per marketplace.


Use two resale reporting fields: Slovenian market with separate Croatian comparison and verified sale counts, and independent EU resale by destination. Report observed price ranges separately from reviewed price/time estimates. Rough timing is acceptable with a stated basis; unknown timing and absence of observed sales remain neutral. Do not pool SI/HR samples or treat Croatia's time estimates as Slovenian timing. No artificial ranking thresholds.


Search component bundles and complete PCs for separate component resale opportunities, including generically titled offers and mixed-condition lots. Distinguish new sealed, new open-box, working used, refurbished, faulty and unknown/untested conditions; retain packaging as a separate attribute. Do not equate box ownership with new condition, a mention with inclusion, or an untested item with working stock. Review the fixed purchase price, included and separately saleable physical units, condition and overlaps before valuation. Price only matched condition cohorts, never substitute working references for defective items. Preserve incomplete leads and explicit unknowns. Keep one acquisition cost and prevent double-counting kits and their children.


Use the owner-selected [source roster](docs/scanners/SOURCE-ROSTER.md). The primary Slovenian targets are Bolha, Vinted and Facebook Marketplace for both scanner roles, subject to independently verified capabilities and permissible access. Slo-Tech remains supplementary/historical unless explicitly added to the roster. A Slovenian-language interface is not Slovenian transaction evidence.


Use the expanded [regional source roster](docs/scanners/SOURCE-ROSTER.md): SI and HR first for resale evidence, eBay for documented settlement-price capability trials, nearby markets for logistics research and broader EU for independent acquisition/resale. Source inclusion is a qualification target only; actual country, native currency/FX, permissions, availability and costs require verification. No region-based profitability assumptions or new financial thresholds.


The regional marketplace roster is the core Opportunity Scanner search set, not a whitelist. Include open-source discovery of third-party public offers within the approved geographic and commercial scope, using permitted access. A credible off-roster lead can be reported after individual evidence review without prior recurring-source qualification. Apply the same canonical identity, condition/inclusion, valuation, landed-cost, fraud-risk and availability checks; unresolved details remain explicit. Qualify new sources before adding recurring collection or an adapter. Do not silently admit deal-selected evidence into Scanner A's ordinary sample or weaken financial/authorization rules.


Maintain a compact opportunity history for all reviewed candidates, not only attractive offers. Preserve original as-of valuation and observation provenance, material price/status changes, separate reference counts, costs, price/time estimates and risk. Historical record-low claims must specify exact comparable cohort, geography, date range and unique peer count; never imply whole-market coverage. Asking-price comparisons, percent below a resale reference and net ROI are distinct. Follow [private history contract](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/main/opportunities/README.md); no unverified backfill or automatic timing claims.


Use broad discovery followed by conservative first-pass triage before detailed opportunity evaluation. Use Scanner A's latest valid pinned valuation, never a manually supplied unsupported receipt estimate. Explicit evidence is required for non-offer exclusions or terminal status. Keep unknown, defective, incomplete, unpriced and unresolved opportunities eligible; a negative SI route must not hide a feasible EU exit. The full reviewed-economic deferral requires complete alternatives, paid evidence and established snapshot freshness. The owner-approved separate preliminary median detail-queue deferral below is reversible and does not establish a final economic outcome. Preserve counts and exclusion reasons privately; audit sampled exclusions. No new fixed financial or freshness threshold is authorized.


Treat category, URL slug, title, structured fields, description, linked manufacturer model references and inspected image readings as separate identity evidence. Reconcile conflicting model, quantity, variant, inclusion and condition claims before exact valuation. A configurable listing requires the selected configuration and bound price; seller's historical new-price breakdown is not a set of independently purchasable items. Product identifiers and box/diagnostic photos are evidence, not proof of authenticity or working condition.


Owner clarification: for initial desktop/bundle screening, prioritize exact CPU model/suffix and GPU chip model/suffix/VRAM; supporting RAM capacity and PSU wattage need not have exact SKU. Use market-derived specification-group estimates for supporting units when available, separately labelled provisional/manual review. Do not invent missing specifications, assume premium PSU quality, infer working condition, or substitute group averages for exact paid evidence. A missing supporting SKU is not grounds to discard a candidate. Preserve exact identity requirements for final component-specific valuation and all safety/compatibility checks.


RAM specification references must separate DDR4 and DDR5 (and other generations) at every capacity, condition and market. Unknown generation remains unpriced unless independently resolved; retain the candidate. All component values, including provisional supporting averages, must derive from dated reviewed Scanner A market evidence. No hardcoded price defaults, predetermined fallback amounts, capacity-based price multipliers or illustrative example prices in operational valuation. Missing evidence is unknown, not zero.


Use the shared price-free hardware catalog in data/hardware_catalog.json and recognition.py for typed model/specification candidates. Extend reviewed catalog rows and source provenance, not per-marketplace model regex lists; generated normalized aliases are lookup hints. Preserve model suffixes, reference VRAM alternatives, source spans, competing claims and unknowns. Catalog identity is not proof of actual installed hardware, included quantity, condition, exact resale SKU or value. Do not select ambiguous VRAM, interpret unbound wattage as PSU, or pool DDR generations. Continue the existing reviewed evidence gates.


Use observed PSU medians within wattage, market, condition and price-basis groups, preserving known quality distinctions. RAM known brands receive brand-specific context; unknown brands receive broad matching DDR-generation/capacity context with possible-lower-value warning and manual review, not a fixed haircut. Cases and coolers without precise models may receive broad conditional researched medians, never assume inclusion or working condition. No fixed component prices or automatic promotion of provisional context into confirmed receipts, net, or alert decisions.


Permit separately reviewed specification-group-only supporting evidence without an exact SKU under the existing Scanner A selection, lifecycle, origin, condition, price-basis and risk review gates. Never invent an exact identity or place these rows in exact reference statistics. Reject stale failed refresh, conflicting or terminal asks, bundle totals and incomplete group specifications. Research-only cached page representations and descriptive sample medians do not establish production admission or permission. Keep the candidate's own identity excluded from both reference paths.


Owner-approved cache refresh cadence: Scanner B attempts permitted fresh discovery and revalidation of actionable/unresolved tracked leads each hourly run; Scanner A refreshes market-reference source data weekly and publishes only a verified revision. Twice-weekly reporting remains distinct from collection. Reuse shared evidence within a run, not stale acquisition state across hourly runs. Record actual source observation/revalidation time separately from retrieval/review/cache time; an old cached response, failed fetch or unknown upstream freshness cannot become a fresh availability or price assertion. Respect source restrictions and rate limits; defer inaccessible checks, report coverage gaps, retain last valid references with their original dates. This cadence is not permission to bypass source restrictions or guarantee all sources update hourly/weekly.


Owner clarification superseding blanket hourly revalidation: establish a broad initial discovery baseline in crucial markets, then scan incrementally for new/unseen offers each hour, including new sources. Do not rescan all known listings or require an hourly recheck of every tracked lead. Reevaluate existing items when a material change is encountered, explicit follow-up is needed or before acquisition. Stable provider IDs are source-namespaced opaque strings; use observed numbering to deduplicate, not guessed enumeration or unverified chronological cutoffs. Distinguish discovered, reviewed and evaluated states. Publicly accessible research evidence is usable with provenance and uncertainty; do not require a fully integrated source or additional project-specific approval for individual public research. Existing terms, rate limits, privacy, access controls and price-evidence distinctions remain mandatory. No source-specific numeric threshold without verified ordering.


Use discovery_index.py as the shared incremental identity/checkpoint bookkeeping layer; no independent marketplace-specific seen lists. Source ID and URL aliases are identity evidence, not proof of physical uniqueness. Complete traversal is scoped and evidenced; partial or failed searches cannot advance the last successful checkpoint. Only an explicit evaluation bound to the current material revision may mark a listing evaluated, excluded or archived. Keep unknown-age disagreements, preserve missing summary fields and reject stale publication bases. The module is offline bookkeeping, not a collection permission or live availability authority.


Use the verified private discovery index as the starting state for subsequent baseline expansion; never reinitialize it over accumulated work. Pending records are not evaluated. Preserve partial/failed scopes, evidence timestamps and source URLs; source identity counts are not complete inventory or physical asset counts.

Scanner A must track explicit sale markers and verified payments separately from ordinary asks and price admission. Reuse lifecycle and sale_tracking; retain historical markers and reactivation, pending/reserved claims, failures and cache provenance. Targeted/unselected observations must not enter prospective ordinary outcome counts. No payment inferred from disappearance, expiry or last ask.

Sale-first research priority: within a matched geography/condition/cohort, verified paid outcomes are the strongest price evidence; explicit sold markers with traceable last asking price are the strongest non-payment price proxy, and sold markers without price are direct reported-disposition evidence. Prefer these over ordinary active asks for qualitative valuation judgment and research effort. Distinguish source-reported sale from verified settlement; sold-associated asks remain historical asks, not actual paid amounts or guaranteed realizable prices. Pending/reserved is weaker; expiry/disappearance/failure is inconclusive. Keep independently selected unsold listings and coverage denominators for liquidity analysis. No inferred negotiation discount, numerical weights, pooled country series, or automatic deal gate.

Use the separate sold_associated projection for reviewed historical ask proxies, never as verified sale price. Require explicit evidence for displayed sold-page ask and authoritative source chronology for pairing earlier active asks. Do not treat retrieval time as cached source observation time. Keep current proxy conflicts, missing admission, reactivated cycles and failure gaps visible; no automatic price or ranking promotion.

Scanner A's resale_reporting_version=2 is a presentation projection of the separately verified sold_associated series, never an additional price-admission or economic-reference path. Preserve legacy snapshots and read the active ownership/merge sequence at the top of CURRENT-TASK.md. Keep reports' paid, pre-marker ask, sold-page displayed ask and active ask series separate.

Owner-authorized approximate sale evidence supersedes earlier prohibitions on all indirect sale inference/price promotion only for the separate provisional path. Preserve lifecycle facts and verified paid references. Explicit sold-page searches are a primary Scanner A task. Use current-cycle expiry with documented evidence, not displayed publication plus default duration. Require source-observed chronology or explicitly verified fresh direct observation, same-ID active ask and confirmed early removal; reservation, reviewed competitive price or same-cycle price reduction strengthen the prediction. Natural expiry, cache ambiguity, retrieval failure, moderation/withdrawal and relist do not establish sale. Preserve unresolved observations and ordinary prospective denominators. Approximate prices may contribute to reviewable provisional economic scenarios; never label them payment, calibrated probability or guaranteed resale. No automatic financial action, price discount or alert threshold. Use approximate_sales as the only provisional weighting projection; initial 4/3/2 weights are uncalibrated ordinal relative weights, not probabilities. Review and retain source evidence and singleton limitations. Keep old paid-reference scores and forecasts separate.

For exact-market ledger publication reuse market_ledger.py and the existing private ledger contract. Require a verified snapshot and source manifest, checked previous manifest and Git ref lease, and exact readback. Reject empty, backwards, corrupt or unreviewed regressive replacements; an unchanged exact retry retains the previous manifest. Reviewed corrections/losses must be explicit. Preserve independent platform series cutoffs and last valid data. Never present a historical materialization as a fresh scan. B3 owns isolated discovery bridge; A owns shared docs, ledger and final integration.

A3 and B3 are integrated; use discovery_bridge.run/apply with market_ledger.verify_bundle and exact revision-bound reviewed inputs. Recognition, cached representations and partial economic review never imply completion. Cache reuse retains actual observation age; independently recompute final acknowledgements before guarded publication. No scheduler readiness claim until actual run filing/readback is verified.

Operational runs use operational_run.py to prepare existing market and opportunity publication candidates. Pin reviewed inputs and source hashes; verify independent replay, previous run/index/history/valuation lease and actual Git ref before coherent publication. A4 owns publication and shared docs, B4 owns dated real evidence staging. Do not equate offline staging with live scheduled execution.

For operational execution follow docs/OPERATIONS.md. A4/B4 are closed. Use current verified private index/history/cache and ledger with guarded coherent publication; retain actual observation age, independent market reports and plausible-lead alert policy. No actual scheduled-execution claim without run evidence.

Owner decision, 2026-12-15: enumerate all accessible relevant category-level listing identities and minimal summary facts before selecting detailed inspection. No arbitrary sample cap for discovery. Separate independent ordinary market/sale sampling. For preliminary review priority select the highest comparable country median (not the smallest price, single highest observation, or fixed SI/HR hierarchy). Within each country prefer admitted verified paid median; otherwise use the separate weighted sale-associated ask median. Keep price evidence type, unique sample count, exact cohort or explicitly provisional model/VRAM/condition bracket, and valuation revision. Never blend countries or paid/provisional prices. A clear standalone offer with comparable median and ask at/above it may be temporarily deferred from detail inspection; retain canonical ID and screening identifier bound to material and valuation revisions. Price/configuration/valuation changes reopen it. Unknown, contradictory, multiple-unit, alternative-price, missing-reference and generic desktop offers stay reviewable. Same-country partial CPU/GPU medians may prioritize whole PCs, never establish full receipts or justify deferring incomplete systems. Independent feasible exit review, all costs, actual payment evidence, risk, ordinary research and final economic admission unchanged. No permanent economic exclusion from this preliminary heuristic.


## Bulk acquisition discipline

Qualify marketplace collection methods once and reuse them, rechecking on material behavior change or failure. Initial discovery is bulk enumeration of accessible relevant listings, not individual manual validation: automatically parse/deduplicate compact rows and preserve unknown fields. Detailed verification is reserved for valuation evidence, materially ambiguous or promising candidates and actionable claims. Record actual pagination and coverage, respect source restrictions, and never represent synthetic fixtures, displayed totals or search excerpts as collected inventory. See current execution plan in CURRENT-TASK.md.




## HWIndex-first valuation and new-listing alarm — owner redesign, 2026-12-15

Staging implementation, not production cutover. Use the private source HWIndex/preise.json snapshot (provider date 2026-12-15; existing CSV independently counted 1,881 entries, 1,784 historical medians, 711 recent medians). Keep country=DE, currency=EUR, provider-reported sale aggregate including shipping, source date, retrieval time, source SHA256, sample counts, all sale route statistics and quality. Do not treat aggregated records as individual observations or mix them with independently verified payments. Prefer 30-day median, label historical fallback. Lower quartile is an initial low-price proxy, not a fast-selling threshold; only explicit owner targets or verified lifecycle research can establish such thresholds. No universal discount or inferred liquidity. Owner clarified the model is Ryzen 7 5800X3D and the example price is illustrative, not a configured target.

The existing recognition and detail bridge now accept an optional HWIndex aggregate in a versioned market snapshot; the aggregate is separate from local/foreign evidence and is only a provisional opportunity-screen input. Prioritize review of a matched used model at or below dynamic Q1 and generic PCs whose identified GPU or same-market CPU/GPU partial subtotal exceeds the ask. Never claim component inclusion or condition from titles, actual realized net or local resale value. Emit compact direct-link lead candidates with explicit availability state, suppress identical material/availability on a repeated report, distinguish first evaluation from newly seen. Existing independent local valuation, economics, lifecycle, FX, recognition, provenance, source restrictions and immutable historical evidence remain; no wholesale deletion or schedule change. Full catalogue import is not a prerequisite for native new-listing discovery. Avoid initial bulk inventory census as a dependency for alarms; source collection remains separate and qualified. Next: verify offline tests against exact branch, private real export replay and old/new bridge comparison, provider reuse terms, live source freshness/availability, persistent alert delivery and guarded publication. No verified time-to-sale from HWIndex aggregate alone. Commercial reuse rights and production activation remain unresolved.


Owner correction (2026-12-15): use each current HWIndex 30-day Q1 as the inclusive standalone discovery ceiling. No fixed per-model target, including the illustrative Ryzen 7 5800X3D price, is authorized. Optional explicitly evidenced targets are preferences only and cannot narrow discovery. Missing Q1 remains reviewable with independent references; whole PCs and bundles retain separate screening. Q1 hits are provisional review leads, not verified net profit or evidence of rapid sale. Independent local and EU resale evidence remains separate. Implementation staged in 8b133d15; new regression tests added, execution pending. Production and schedules unchanged.


Owner correction (2026-12-15): no initial historical baseline phase for opportunity detection. Start prospective discovery from the current newest feed immediately; persist only operational checkpoints, not a census. The explicit qualified start_from_head mode consumes the first complete head page and establishes a prospective cursor, not historical coverage. First-seen records are not proof of new publication; preserve reliable original publication timestamps where supplied. Qualified subsequent polls use the prior anchor and bounded overlap; failed/partial runs preserve the previous checkpoint. A changed/incompatible checkpoint configuration requires reconciliation, not silent reset. Source-specific qualification must substantiate the bounded overlap assumptions. This is staged implementation f5a50084, not actual source enablement or evidence of complete coverage. Regression tests added, not yet executed. Existing historical evidence and independent sale research remain intact.


## EU-27 prospective discovery expansion (2026-12-15)

Owner approved EU-first expansion: 91 candidate source/storefront entries across all 27 member states plus shared EU platforms (82 family groups). Machine-readable registry: `data/eu_source_roster.json`. This is a target roster, not a live coverage count. Retain prior restrictions and deferrals; all new configurations disabled until their actual discovery route is tested. For each source establish newest ordering, relevant hardware scopes, stable ID, next-page mechanism and minimal source configuration. Start from the current head; no historical baseline. Reuse shared adapters and existing checkpoints. Keep non-EU import routes out of this phase, verify actual EU dispatch and customs status, and retain landed costs. No new financial thresholds, production or scheduler changes. Some candidate names and hardware relevance still need confirmation.


## Parallel EU search and newest-first qualification — owner deployment 2026-12-15

The owner approved 10 independent work packages for the 91-source roster. See [EU newest-first work packages](docs/scanners/EU-NEWEST-WORK-PACKAGES.md) (repository-relative path). A1–A9 are dispatched by the owner; A10 is reserved for the coordinating agent, who owns shared registry integration and CI. Exactly 91 unique source IDs allocated; each platform family remains within one package. Record verified search and newest sort controls together; no historical baseline, no automatic source activation or production/schedule changes. Work package assignment is verified against the frozen roster; research and live trials remain pending.


2026-12-15 · Owner expanded the 10-package assignment to integration-ready source profiles in one research pass. The shared work-package contract now covers verified hardware categories/search/sort, request and card extraction mappings, stable identities and pagination, multilingual keywords/price/condition normalization, minimal detail extraction and risk field availability, alternative permitted routes, source evidence and reproducible trial receipts with independent readiness fields. No historical census, bulk sale collection, generic permission audit, arbitrary buy/fraud thresholds or production activation. Preserve assignments and previous source restrictions. Research agents provide profiles; coordinator merges and verifies shared scanner. Documentation change only; actual source trials remain pending.


2026-12-15 · Structural discovery refinement: capture semantic markup and card/detail coverage, conditional HTTP cache support, valid-empty versus error/challenge markers, parser drift fixtures, native delivery and listing-change semantics during the same permitted source inspection. Optional evidence only; no extra crawl, seller dossier, data acquisition or automatic enablement. Section E in EU-NEWEST-WORK-PACKAGES.md defines the additive fields. No change to source assignments or core acceptance.


2026-12-15 · Owner simplification supersedes the earlier expanded source-research checklist (including mandatory A–E and optional transport/change diagnostics): follow the Final lean research contract in EU-NEWEST-WORK-PACKAGES.md. Keep the 91-source allocation unchanged. Investigate page structure, not data. Require only search/sort, identity/card mappings, pagination, local language/currency, minimal detail fields, actual access limitations and evidence. Record obvious alternative feeds or change signals opportunistically; no separate advanced diagnostics or additional mandatory investigations. Existing completed evidence remains valid. Coordinator handles shared engine, CI and repeat-poll verification. No source activation or production changes.


## EU structural handoff integration — 2026-12-15

A1–A9 reported 81/81 profiles, A10 completed remaining 10/10 at private commit 5dc3ef56d208ae7fcb36ebd04b137bfc9a6559a0 (9 partial, Vatera blocked by explicit robot-verification page, all disabled). All 91 assigned source IDs now have reported research handoffs, not operational qualification. Common execution-environment DNS failure prevented fresh raw markup; reused previously verified Bazos/Bug.hr mappings are not proof of chronological polling. Coordinator created isolated private `dev/eu-newest-integration` commit 4080f05b4f70c46012beb7bae60a34ff2592a9a6, pinning all ten handoff commits, exact engine 8a474ae0, checking roster coverage/identity and disabled status, and running one previously tested Bazos GPU category head per country (current robots, no follow-up pages, aggregate receipts only). CI run 49633745674 triggered; result pending at this documentation checkpoint. No baseline, new collection schedules or production changes. New evidence: Markt.de terms https://www.markt.de/nutzungsbedingungen.htm and Car.gr terms https://www.car.gr/information/terms?lang=en section 8 explicitly restrict automated collection; hold those methods unless permitted. Existing restrictions remain. Next: review CI result and consolidated private registry, prioritize supported feeds and permitted structural probes, verify generic card parser against actual raw markup and prospective polling before operational activation. No inferred selectors, blanket enablement, or repeated agent research.


## EU structural integration — verified 2026-12-15

Private CI 49633745674, job 152861628013 GREEN. Exact pinned handoff JSON validated against all 91 frozen source IDs across ten agents; all profiles remain disabled. Consolidated registry and receipts published/read back at private `dev/eu-newest-integration` commit 71362ebc03fb749ea2c8e6b05a902eb1201475e4, `research/eu-newest/2026-12-15/integration/consolidated/`. Research status: 7 verified search/sort at reported evidence level, 67 partial, 9 blocked, 7 deferred, 1 unavailable; 16 explicit method holds (including original roster restrictions and newly documented Markt.de/Car.gr terms). This does not imply other routes are approved. Operational ordering qualified 0, enabled 0. Existing Bazos parser fixture passed; current robots-checked GPU head requests for CZ/SK both HTTP 200: 40/40 card rows and distinct IDs each, 0 unparsed; 0 unpriced CZ, 2 unpriced SK preserved. One page per source; no next page traversal, retained listing records, inventory census or new operational checkpoint. Direct network access on CI is established for these two routes only; current publication ordering and detail extraction remain unverified. Next prioritize RSS/native new-ad semantics and shared generic extraction on permitted sources, with minimal current-head tests and no baseline. Do not equate aggregate parser coverage with price correctness or chronological polling qualification. No production or scheduler change.


## Approximate hardware model discovery — verified 2026-12-15

Owner requested tolerant recognition of missing model prefixes/letters/suffixes and close spellings, to avoid losing promising listings. Staged implementation ed8871ed, corrected cd7a2e42: HWIndex-derived candidate index by intact model digits and mainstream CPU/GPU family/suffix; one character edit or adjacent transposition permitted in textual family/suffix only, missing prefix/suffix review; preserve variants and ambiguous memory. Valid explicit models never automatically inherit another SKU's value. Approximate candidates have `valuation_authorized=false`, `exact_model_unverified=true`; Q1 hits can prioritize verification with `exact_model_verification_required`, not assert resale price or profit. Keep exact PC components independent; do not aggregate approximate models as confirmed units. Synthetic regression includes 5800 X3D, 5800X3, RXT 4090, RTX 4070 T, 9070XT, bare 5800, valid cheaper variants, different model digits, mobile/faulty text and repeat suppression. Initial private verification pin mismatch and subsequent existing approximate-sale index import collision were corrected; full CI run 49640437792, job 152885568326 GREEN, 256/256 tests, real 1881-row HWIndex export/CSV replay and registry integrity pass. No marketplace requests or real alerts in this CI. Approximate matching covers mainstream CPU/GPU signatures, not exhaustive product-name repair. Source profiles contain local keywords in 90/91 cases; normalization and actual marketplace request wiring remain separate work. All 91 sources stay in coverage scope; lightweight current-head discovery only, respect actual method restrictions, no historical census or production/schedule changes.


## EU source configuration and multilingual discovery — verified 2026-12-15

Staged 7af2a7f8 links all 91 research source IDs to `data/eu_source_config.json`, a compact derived configuration pinned to private consolidated evidence 71362ebc03fb749ea2c8e6b05a902eb1201475e4. Coverage: 91 sources, 86 with search references (212 total), 90 with vocabulary (1,967 source/group term entries including repetitions); Facebook has no source-specific vocabulary. `eu_sources.py` validates exact roster coverage, preserves family/country, source research status, native currency hints, newest method and source-specific method holds, exposes all 91 in the prospective head-start plan; search references are observed/research candidates, not an automatic request list. The existing `discovery.review` uses source-scoped keyword matches and explicitly mapped hardware/desktop/condition hints; mixed/unmapped vocabulary remains neutral, unknown terms and sources are never excluded. Existing source identity namespaces and exact-model valuation authority remain unchanged. Bridge implementation revision includes configuration/code so stale recognition caches cannot survive changes. Private CI 49642829265 job 152894104306 GREEN: 258/258 tests plus real 1,881-row HWIndex export/CSV replay, all 91 IDs and 27 countries validated. No live marketplace requests in this CI. No source is operationally enabled; no historical collection or scheduler changes. Next engineering task: connect verified current-head adapters (first Bazos family with existing parser), establish supported ordering/promotion semantics, normalize parser outputs through the existing FX/identity/checkpoint pipeline, and verify prospective end-to-end before expanding live source families. Configuration URLs and raw selectors not yet verified remain research references; all 91 stay in coverage scope, no blanket source exclusion.
