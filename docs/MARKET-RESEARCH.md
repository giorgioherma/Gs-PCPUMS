# PCPUMS — Market research and valuation methodology

This document governs valuation evidence, market interpretation and research reporting. Acquisition architecture is defined in [ARCHITECTURE.md](ARCHITECTURE.md); execution in CURRENT-TASK.md; runtime in OPERATIONS.md. Historical research and implementation receipts are preserved in [MARKET-RESEARCH-HISTORY.md](MARKET-RESEARCH-HISTORY.md), not active assignments.

## 1. Independent research and geography

- Scanner A produces reviewed valuation references independently of Scanner B's opportunity selection. Ordinary prospective samples include cheap, ordinary and expensive items; targeted sold research is a separate selection purpose.
- Prioritize Slovenian resale evidence, then Croatia as preferred foreign comparator. Research other EU destinations independently even when Slovenian evidence exists. Never pool countries or transfer selling-time estimates between them.
- Research European acquisition separately from resale. Compare feasible destination-specific exits, transport and costs; missing Slovenian evidence does not disqualify an EU opportunity.
- Record query, source, scope, filters, ordering, depth, UTC observation, cache age, exclusions, failed access and selection purpose. Source-specific access and status semantics require qualification.
- Hourly opportunity snapshots are acquisition evidence, not automatically valuation observations, representative supply or completed sales. Preserve full available listing evidence under the architecture contract; lean screening applies downstream.

## 2. Evidence admission and lifecycle

- Verified paid amount: exact matched item, dated transaction and supported payment amount/basis. Count each transaction once.
- Explicit sold marker without verified payment: reported sale status; retain last supported ask as a separately labelled sold-associated asking reference, never a realized payment.
- Approximate sale evidence: separate provisional path only. Require same-ID active ask, supported fresh chronology, documented current-cycle expiry and confirmed early removal; reservation, competitive price or same-cycle reduction strengthen the prediction. Natural expiry, withdrawal, moderation, relist, cache ambiguity or failed access do not establish sale.
- Active asking prices are separate market context; bids, winning auction reports without settlement proof, alternative configurations and retail/provider aggregates remain distinct.
- Record active, sold, expired, withdrawn, unresolved and failed access separately. Disappearance is not a sale. Failed retrieval preserves prior dated evidence without making it current.
- Publication, retrieval, first sighting and sale dates are distinct. Do not infer publication from collection or exact duration from incomplete timestamps.
- Reconcile native identities, cross-posts, relists and possible duplicates using reviewed evidence. Preserve price revisions; ambiguous repeats cannot inflate independent counts. Multiple options in one PC are not separate stock.
- Preserve direct source links, observation time, raw values, evidence type, admission proof, exact cohort and revision. Unknown is not zero. Do not manufacture payment, availability, demand or confidence.

## 3. Condition and comparable cohorts

- New: verified factory-sealed only. Used: reviewed working used, opened/new-open and refurbished. Preserve original condition, packaging, warranty, accessories and receipt facts; no automatic premium.
- Faulty/damaged/defective excluded from normal valuation classes. Untested, contradictory and unresolved remain pending, not healthy used. Keep their historical evidence.
- Match exact CPU/GPU model, suffix, generation, VRAM and material variants; DDR4/DDR5, RAM capacity, kit configuration and brand remain distinguishable. Use appropriate reviewed PSU, cooler and motherboard specification cohorts.
- Broad chip/specification-group references are provisional screening context, not exact SKU payments. Never allocate whole bundle payment to individual parts without evidence.
- Pool admitted individual samples only within compatible country, condition, cohort, price basis and evidence type; never average prior medians as observations.
- Keep verified paid, sold-associated ask, weighted provisional and active ask series separate. Show sample count, median, quartiles, range, cutoff and singleton/provisional status. No invented fixed discount, class premium or fallback from missing healthy-used evidence.

## 4. HWIndex and opportunity screening

- HWIndex is a separate DE/EUR provider-reported sale aggregate including shipping, not a local resale reference or individual verified payment. Preserve provider date, retrieval time, source digest, sample counts, route statistics and quality.
- Prefer current 30-day median; label historical fallback. Current 30-day Q1 is the owner-approved inclusive standalone discovery ceiling for matched used hardware. Missing Q1 remains reviewable with independent references.
- Q1 is a provisional low-price signal, not verified net profit, selling speed or calibrated liquidity. No fixed per-model target or universal discount; owner targets are preferences, not narrower discovery gates.
- Generic PCs and bundles require separate recognition and partial same-market component subtotal screening. Do not infer inclusion or condition from title alone or compare a whole PC ask with a single component median as final valuation.
- Consume pinned existing valuation references read-only; exclude candidate self-comparisons and aliases. Do not rebuild valuations as a prerequisite to newest-listing acquisition.
- Preserve uncertainty, missing references, price/currency ambiguity and plausible leads for selective review. No permanent exclusion based on preliminary screening.
- Provider reuse rights and production qualification remain separate requirements. Historical provider snapshot counts and verification receipts are in the history file.

## 5. Demand, liquidity and economic interpretation

- Report reviewed active supply, confirmed payments, sold markers without amounts, cuts, exposure, expired/withdrawn/unresolved records and follow-up coverage for each comparable cohort.
- No observed sales alone is neutral. Abundant comparable supply with no observed outcomes under adequate coverage, prolonged exposure or reductions is a warning, not automatic rejection. Small supply does not establish shortage.
- Report known payment amounts over independently confirmed sales and missing follow-up over tracked cohort. Neither ratio alone measures demand. Keep ordinary sample denominators separate from targeted sold research.
- Estimate quick/typical/patient price and time only with supporting matched evidence. No automatic time assumptions, discounts or sale probabilities. Preserve unsuccessful outcomes and assess forecast errors.
- Compare component resale, complete-system assembly/resale and part-out independently. Include all relevant landed/resale costs, inventory opportunity cost, return/warranty exposure and time to recover capital. Unknown material inputs block confirmed net estimates.
- Risk warnings require evidence and reasons; distinguish defects from fraud. Missing checks are incomplete, not proof of safety. Keep risk indicators separate from valuation and owner thresholds.
- Review ordinary and opportunity samples for false alarms and missed deals. Track realized payments, expenses, losses, returns and unsold stock for calibration.

## 6. Research reporting and retention

- Existing twice-weekly research contract: Monday preceding Monday–Sunday; Thursday Monday–Wednesday compared with previous Monday–Wednesday. UTC measurement, exclusive 00:00 UTC issue-day cutoff; delivery Europe/Ljubljana 16:00. Thursday provisional and overlaps Monday; never add editions. Keep first comparable complete week fixed.
- Show coverage, independent cohort counts, paid and separate asking statistics, price reductions, outcomes, missing follow-up and changes against previous comparable and fixed baseline windows. Late confirmations remain separate from original cutoff.
- Present SI with HR comparator, then independent EU destinations. Show source/evidence level and strongest n; existing ordinal reference relevance is not measured accuracy.
- Maintain compact current ledger and detailed GPU, CPU, RAM, PSU, cooler and motherboard tables; exact GPU/CPU variants prioritized. Show complete PCs and flagship opportunities separately. Keep retail and platform aggregates separate.
- Compare matched price/time forecasts against later outcomes, including failures; do not enable scoring merely because time elapsed. Review coverage, duplicate errors and forecast quality after comparable complete windows.
- Preserve dated source evidence, weekly trend points, important changes and verified transactions under existing rolling retention. Keep last valid reference on failed refresh; label stale data. Do not rewrite historical verified snapshots or hashes.
- Private [current ledger](https://github.com/giorgioherma/Gs-PCPUMS-Data/tree/main/ledger/current), [ledger contract](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/main/ledger/README.md), [retention](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/main/ledger/RETENTION.md) and [sales evidence](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/main/sales/README.md) remain authoritative for data artifacts.

## 7. Source qualification and historical evidence

- Use [SOURCE-TRIAL.md](scanners/SOURCE-TRIAL.md) and [Market Intelligence specification](scanners/MARKET-INTELLIGENCE.md). Verify access, price/status semantics, scope, ordinary samples and sold evidence independently of opportunity transport.
- Bolha/Slo-Tech and Njuškalo/Bug.hr are established research references, not proof of automated access permission or closed-price feeds. Expiry/deletion and seller sold markers do not establish settlement. Source-specific historical links and trials remain in the history file.
- Category and multilingual searches supplement exact-model searches; inspect delivered descriptions/specs and permitted images selectively. Attribute incremental recognition to actual inspected channels, not image references alone.
- Preserve actual source limitations, unqualified scopes and failed access; never infer zero inventory from blocked or empty parser results.
- [Historical research](MARKET-RESEARCH-HISTORY.md) retains exact prior text, source receipts, pilot counts and superseded instructions. Consult relevant sections only; current owner policy and this methodology govern. No new research, valuation rebuild, scheduling or production activation is authorized by this consolidation.
