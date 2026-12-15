# HWIndex aggregate and lead mode (staging)

The private source file is [source HWIndex/preise.json](https://github.com/giorgioherma/Gs-PCPUMS-Data/blob/main/source%20HWIndex/preise.json). Do not copy the dataset to the public engine repository. This adapter does not download the provider automatically.

In the private runtime, pin the export commit and establish the actual UTC retrieval time, then:

    python3 hwindex.py "/private/data/source HWIndex/preise.json" --observed-utc ACTUAL_RETRIEVAL_UTC > /private/work/hwindex.json

Optional --targets points to a JSON object keyed by exact HWIndex product ID, with each record containing eur (decimal string), basis ("owner" or "observed_fast_sale") and evidence (nonempty source/owner reference). Use only validated owner targets and reviewed evidence. Do not infer sale speed from a percentile.

Pass the normalized object as "hwindex" in the existing Scanner A market input document before running scanners.market. Alternatively, --snapshot attaches to an existing verified snapshot only when its cutoff is at/after the recorded retrieval time. It does not backdate the cutoff or change individual observations. The resulting revision pins the provider and all targets. Bridge reports retain separate German reference context and hwindex_leads; this is a staged candidate queue, not proof of alert delivery or live availability. A first evaluation is not evidence that a listing was newly published. A repeated report suppresses the same material/availability candidate; a delivery ledger still needs integration. Unknown or conflicting condition, variants, bundles and terminal statuses remain separate reviews. No commercial reuse rights are asserted.


## Search-plan export and operational import

Use the same import command with --watchlist (instead of --snapshot) to obtain the per-product query and search limit. It includes all provider rows, including unknown prices/limits. search_ready is only a provisional price signal, not authorization or confirmed hardware/condition. The older catalog recognizer remains primary for generic builds; unsupported standalone CPU/GPU titles have a strict provider whole-name fallback, only with used-category evidence, no extra conflicting material, and no known ambiguous VRAM family.

The existing operational_run.py market command accepts --hwindex-export RELATIVE_PRIVATE_EXPORT_PATH --hwindex-observed-utc ACTUAL_UTC and optionally --hwindex-targets RELATIVE_PRIVATE_TARGETS_PATH. Include these files in --evidence so the manifest binds their bytes. The source date and prior retrieval stay unchanged if an independent market refresh carries the last valid provider block. No new automatic fetch, publication or scheduler.

Owner correction: dynamic 30-day Q1 is the inclusive discovery ceiling. No fixed model price is authorized; optional evidence-based targets are preferences only, never narrower discovery filters. Missing Q1 does not exclude discovery. Q1 hits are provisional review leads, not verified net profit. PCs and bundles retain independent screening.
