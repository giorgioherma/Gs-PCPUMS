# Market Deal Scanner

Slovenian resale research · offline pilot · Python 3.11+ · no dependencies

From this folder on Windows run

    py -3 audit.py
    py -3 -m unittest -v

On Linux use python3 in place of py -3. Pass an optional CSV path to audit.py for a private working copy. Keep the four-row fixture unchanged. See CURRENT-TASK.md for the research plan.

Each CSV row records one observed state in Slovenia. Use a UTC timestamp ending in Z, direct URL, manually reconciled item key, pc or component, configuration and condition. Use pending for unresolved identity, options for alternatives, mixed for mixed condition and identified for a resolved listing description. Identification does not establish authenticity. Assign relists the same key only with evidence. Review changed identities manually.

Use listed for an observed ad, missing for an unexplained disappearance, withdrawn for an explicit withdrawal and reported_sold for an unverified claim. Only verified_sale accepts paid_eur and requires a private evidence reference in proof. Record the final item price separately from ask_eur. Use positive EUR amounts with decimal point or leave unknown amounts blank. Keep personal details and receipts outside the project.

The audit returns latest observations per item. It validates structure and conflicts. It cannot authenticate proof, discover duplicates across URLs automatically, verify availability or estimate resale value.

## Research records

[Private dated archive](https://github.com/giorgioherma/Gs-PCPUMS-Data) · [Research method](docs/MARKET-RESEARCH.md). The bundled CSV is a fixed test fixture. No archive access is required to run the audit.
