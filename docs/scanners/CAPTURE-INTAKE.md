# Single-pass scanner and explicit local capture intake

Run `python run_scan_test.py` to audit all 91 research IDs without network activity.
On Windows, `python run_scan_test.py --run` attempts the eligible head diagnostics once.
No schedule is created. The JSON receipt is updated atomically after each attempt.

For local owner HTML, create a JSON manifest. Example (replace the sample date
with the actual capture time and paths with your files):

```json
{
  "bolha": {
    "file": "captures/bolha.htm",
    "captured_at_utc": "2026-12-17T01:00:00Z"
  },
  "ebay": [
    {
      "file": "captures/ebay-de.htm",
      "captured_at_utc": "2026-12-17T01:00:00Z",
      "route": "de-components"
    },
    {
      "file": "captures/ebay-pl-auctions.htm",
      "captured_at_utc": "2026-12-17T01:00:00Z",
      "route": "pl-auctions"
    }
  ]
}
```

Run `python run_scan_test.py --capture-manifest captures.json` for capture-only
testing, or combine with `--run` on Windows for one live-or-capture pass.
A supplied capture replaces the network attempt for its source. Use
`python acquisition_hourly_scan.py --capture-manifest captures.json` for the
capture-only aggregation. These inputs are not live-qualified or automatically
scheduled. The user must supply the actual capture times, especially for auctions.

eBay keys: de/fr/it/es/pl each with -components, -desktops, or -auctions.
Only DE and PL auction HTML was supplied; the other three auction variants
remain unverified. No shipping filters or automatic bids. Normal display price
is kept separately from a verified fixed ask. Auction price is a current bid,
not a final transaction or profit. Unknown end times never enter the
ending-within-one-hour output. PL relative countdowns require a capture younger
than 60 seconds and conservatively bounded remaining time.

Do not distribute captures containing private account data or credentials.
Share the aggregate JSON receipt rather than HTML or HAR.

### Expanded one-pass route inventory
The default dry report now includes all 75 active sources' configured route URLs
and access gates. The Windows --run mode has 56 candidates, of which 24 are
one-shot strict-policy diagnostics. The 18 method-held sources and eBay's
separate API gate remain visible without an unauthorized page request.
Fresh HTTP denials, policy disallowance, shell responses and parser failures
are distinct from successful observations. No additional automatic retries.
