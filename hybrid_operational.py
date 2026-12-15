"""Stage verified operational runs with immutable bulk-object storage.

The caller must atomically publish pointer and history under the existing
private Git ref lease. This module never changes any repository or Drive file.
"""
import discovery_index as di
import hybrid_storage as storage
import operational_run as ops

SCHEMA = "opportunity-hybrid-v1"


def verify_pointer(pointer):
    body = {k:v for k,v in pointer.items() if k != "revision"}
    if (set(body) != {"schema","previous_pointer_revision","storage","manifest","comparisons"}
            or body["schema"] != SCHEMA or di.digest(body) != pointer.get("revision")):
        raise ValueError("Invalid hybrid operational pointer")
    sm = storage.verify_manifest(body["storage"])
    m = body["manifest"]
    if (m.get("index_revision") != sm["index_revision"]
            or m.get("report_revision") != sm["report_revision"]
            or m.get("comparison_revision") != di.digest(body["comparisons"])):
        raise ValueError("Hybrid pointer does not bind operational run")
    return body


def restore_run(pointer, history, get):
    body = verify_pointer(pointer)
    index, report = storage.restore(body["storage"],get)
    run = dict(index=index, report=report, history=history,
               manifest=body["manifest"], comparisons=body["comparisons"])
    ops.verify_run(run)
    return run


def pack_run(run, put, get, previous=None, expected_pointer_revision=None):
    """Migration with no previous pointer preserves an exact legacy run."""
    ops.verify_run(run)
    if expected_pointer_revision != (previous["revision"] if previous else None):
        raise ValueError("Stale hybrid operational pointer lease")
    old = verify_pointer(previous) if previous else None
    if old and run["manifest"]["previous_run_revision"] != old["manifest"]["revision"]:
        raise ValueError("Operational run does not extend previous pointer")
    manifest, stats = storage.stage(run["index"], run["report"], put, get,
        old["storage"] if old else None, old["storage"]["revision"] if old else None)
    pointer = di.seal(dict(schema=SCHEMA, previous_pointer_revision=expected_pointer_revision,
        storage=manifest, manifest=run["manifest"], comparisons=run["comparisons"]))
    if restore_run(pointer,run["history"],get) != run:
        raise ValueError("Hybrid operational readback differs")
    return pointer, stats


def stage_next(pointer, history, ledger, request, source_commit, engine_commit,
               hashes, put, get, expected_pointer_revision):
    if expected_pointer_revision != pointer["revision"]:
        raise ValueError("Stale hybrid operational pointer lease")
    previous = restore_run(pointer,history,get)
    run = ops.stage_scan(previous["index"],history,ledger,request,source_commit,engine_commit,
                         hashes,previous)
    ops.verify_stage(run,previous["index"],history,ledger,request,source_commit,engine_commit,
                     hashes,previous)
    candidate, stats = pack_run(run,put,get,pointer,expected_pointer_revision)
    return dict(pointer=candidate, history=run["history"], storage_stats=stats)
