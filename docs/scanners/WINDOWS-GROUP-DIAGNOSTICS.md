# Group qualification diagnostics (explicit opt-in)

The installed one-shot `acquisition_head_probe.py` already verifies one source and retains a hashed local head. `acquisition_head_batch.py` wraps that existing code to prepare **up to six explicit, different-origin, previously live-tested partial sources** and produce a single comparison/failure summary. It does not duplicate selectors, fetch detail pages, advance production checkpoints, qualify publication dates, infer sale or activate scheduling. A maximum of six is a diagnostic traffic limit, **not** a resale or permanent marketplace selection policy.

From the repository root in PowerShell, with the same Python environment used for SS.com:

```powershell
.\.venv\Scripts\python.exe acquisition_head_batch.py --list
.\.venv\Scripts\python.exe acquisition_head_batch.py --sources ss-com,bazos-cz
```

These two commands perform **zero HTTP requests**; the second is only a dry-run, displaying the selected origins and parser types. Actual tests require explicit `--run`:

```powershell
.\.venv\Scripts\python.exe acquisition_head_batch.py --sources ss-com,bazos-cz --run
```

One strictly gated current-head request (plus its policy check) per source, sequentially, with existing 15-second within-origin pacing and an additional 10 seconds between sources. **Do not run a batch against sites with unresolved access restrictions;** held/deferred/candidate-only sources are not selectable. No redirects, retries, concurrent requests, URLs supplied by caller, or background timer. Source preparation fails for the entire batch before any request if one name is unknown/held, a source repeats, or two entries share a request origin. Each individual failure is isolated after preflight, classified with stage/status and does not erase the previous valid local head. Local diagnostic files remain in the same `~/.pcpums-head-diagnostics` directory as single-source runs. The stdout summary contains only source IDs, aggregate counts and safe failure classifications; the detailed hashed receipts remain local.

Run the exact same selected group on a later occasion **only when needed** to compare independent observations. Neither an identity newly seen on page one nor its subsequent absence proves the original posting date, a completed transaction or resale economics. Price and promotion semantics still require source-specific qualification. Market-wide deployment and hourly cadence require a separate reviewed contract. See `docs/scanners/WINDOWS-HEAD-QUALIFICATION.md`.

## Local source identity evidence

The owner uses Windows-local marketplace retrieval; GitHub is for code and offline regressions. Suspected cloud-environment blocking is not proof of permission or a universal diagnosis. Respect existing source restrictions. On eligible, previously accessible sources, the optional `--identity-audit` inspects the same response, adds no marketplace requests, and reports aggregate identity-binding counts only. Example from the repository root:

```powershell
.\.venv\Scripts\python.exe acquisition_head_batch.py --sources ss-com,allegro-lokalnie,sweclockers --identity-audit --run
```

Omit any source with a confirmed access denial or unresolved restriction. Preserve the existing local state directory. No native identity is promoted by this diagnostic; no production activation or schedules.
