"""Opt-in group diagnostics for the existing disabled EU marketplace head adapters.

This is not a scanner, schedule, source activation or bulk market crawler.
The default operation is offline preflight. Network access requires --run
and an explicit, short list of sources. Every source is individually gated
by acquisition_dispatch.prepare and acquisition_head_probe.execute.
"""
import argparse
import json
from pathlib import Path
import time
from urllib.parse import urlsplit

import acquisition_dispatch as dispatch
import acquisition_head_probe as probe

SCHEMA = "pcpums-head-batch-v1"
MAX_SOURCES = 6
BETWEEN_ORIGINS_SECONDS = 10


def names(raw):
    """Parse an explicit finite source list; never silently expand to all."""
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("Provide explicit comma-separated sources")
    requested = [s.strip() for s in raw.split(",")]
    if (any(not s or s != s.lower() for s in requested)
            or len(requested) > MAX_SOURCES
            or len(set(requested)) != len(requested)):
        raise ValueError("Require one to six unique lowercase source IDs")
    return requested


def preflight(requested):
    """Validate all plans and origins before any network request."""
    if not isinstance(requested, list) or not requested or len(requested) > MAX_SOURCES:
        raise ValueError("Invalid group size")
    if len(set(requested)) != len(requested):
        raise ValueError("Duplicate group source")
    plans = []
    origins = set()
    for source in requested:
        if source not in dispatch.sources():
            raise ValueError("Unregistered or held source")
        plan = dispatch.prepare(source)
        if plan["enabled"] is not False or plan["config"]["qualified"] is not False:
            raise ValueError("Unexpected activation or qualified route")
        entry = urlsplit(plan["entry"])
        if (entry.scheme != "https" or not entry.hostname
                or entry.username or entry.password or entry.fragment):
            raise ValueError("Unsafe diagnostic endpoint")
        origin = (entry.scheme, entry.hostname.lower(), entry.port or 443)
        if origin in origins:
            raise ValueError("One request pair per origin per batch")
        origins.add(origin)
        plans.append({"source": source, "origin": entry.hostname.lower(),
                      "kind": plan["input_kind"], "source_enabled": False,
                      "ordering_qualified": False})
    return plans


def audit(requested, state_dir, run=False, sleeper=time.sleep, identity_audit=False):
    """One deterministic serial pass; failed sources do not abort others."""
    plans = preflight(requested)
    if identity_audit:
        from source_identity_audit import SOURCES
        if any(s not in SOURCES for s in requested):
            raise ValueError("Unsupported identity audit source")
    output = {"schema": SCHEMA, "mode": "one_shot" if run else "dry_run",
              "requested_count": len(plans), "attempted_count": 0,
              "successful_count": 0, "failed_count": 0,
              "ordering_qualified_count": 0, "production_enabled": False,
              "results": []}
    if not run:
        output["results"] = [dict(p, status="ready_to_test") for p in plans]
        return output

    for i, plan in enumerate(plans):
        if i:
            sleeper(BETWEEN_ORIGINS_SECONDS)
        source = plan["source"]
        output["attempted_count"] += 1
        try:
            receipt = probe.execute(source, state_dir, identity_audit=True) if identity_audit else probe.execute(source, state_dir)
            # Do not export any unfiltered source content or state.
            result = {"source": source, "status": "compared" if not receipt.get("initial_head_only") else "initial",
                      "retrieved_utc": receipt["current_utc"],
                      "current_count": receipt["current_count"],
                      "initial_head_only": bool(receipt.get("initial_head_only")),
                      "prior_anchor_seen": receipt.get("prior_nonpromoted_anchor_seen"),
                      "unseen_identities": receipt.get("unseen_identity_count"),
                      "changed_material": receipt.get("material_changed_count"),
                      "changed_prices": receipt.get("price_changed_count"),
                      "ordering_qualified": False, "publication_verified": False}
            if identity_audit:
                result["identity_audit"] = receipt["identity_audit"]
            output["successful_count"] += 1
        except probe.ProbeFailure as ex:
            result = {"source": source, "status": "failed", "stage": ex.stage,
                      "error": ex.kind, "http_status": ex.status,
                      "state_unchanged": True, "ordering_qualified": False}
            output["failed_count"] += 1
        except (ValueError, KeyError, TypeError, UnicodeError, OSError) as ex:
            result = {"source": source, "status": "failed", "stage": "validate_or_store",
                      "error": type(ex).__name__, "state_unchanged": True,
                      "ordering_qualified": False}
            output["failed_count"] += 1
        output["results"].append(result)
    return output


def main(argv=None):
    cli = argparse.ArgumentParser(description="Explicit, finite, one-shot multi-source diagnostics")
    group = cli.add_mutually_exclusive_group(required=True)
    group.add_argument("--list", action="store_true", help="List previously tested partial sources; no requests")
    group.add_argument("--sources", help="Comma-separated source IDs (maximum six)")
    cli.add_argument("--run", action="store_true", help="Make one strictly gated head request per selected source")
    cli.add_argument("--state-dir", type=Path, default=Path.home() / ".pcpums-head-diagnostics")
    cli.add_argument("--identity-audit", action="store_true", help="Aggregate native-ID evidence from existing heads")
    args = cli.parse_args(argv)
    if args.list:
        if args.run:
            cli.error("--list cannot be combined with --run")
        print(json.dumps({"schema": SCHEMA, "sources": list(dispatch.sources()),
                          "source_count": len(dispatch.sources()), "network_requests": 0},
                         ensure_ascii=False, sort_keys=True))
        return 0
    try:
        result = audit(names(args.sources), args.state_dir, run=args.run, identity_audit=args.identity_audit)
    except (ValueError, TypeError) as ex:
        # Fail before any network access; never print potentially sensitive argument values.
        print(json.dumps({"schema": SCHEMA, "status": "preflight_failed",
                          "error": type(ex).__name__, "network_requests": 0,
                          "production_enabled": False}, sort_keys=True))
        return 2
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 2 if result["failed_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
