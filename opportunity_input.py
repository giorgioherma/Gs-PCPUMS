"""Prepare an explicitly reviewed discovery request for the existing runtime.

The queue contains only data. Rebind partial batches from the exact published
base; no marketplace retrieval, invented proof or Git mutation.
"""
import copy
import json
from pathlib import Path
import discovery_index as di
from hybrid_operational import verify_pointer
from hybrid_runtime import POINTER,HISTORY,INDEX,CACHE,read
from market_ledger import file_path,load_bundle,verify_bundle,source_hashes
from operational_run import history_revision,verify_run


def prepare(root, document, ledger=None):
    root=Path(root)
    if set(document)!={"schema","pointer_revision","valuation_manifest_revision","bridge_request","discovery_batches"} or document["schema"]!="reviewed-opportunity-input-v1":
        raise ValueError("Invalid reviewed opportunity input")
    pointer=read(file_path(root,POINTER)); verify_pointer(pointer)
    history=read(file_path(root,HISTORY))
    index=read(file_path(root,INDEX))
    previous=dict(read(file_path(root,CACHE)),index=index,history=history)
    verify_run(previous)
    if previous["manifest"]!=pointer["manifest"] or previous["comparisons"]!=pointer["comparisons"]:
        raise ValueError("Legacy mirror differs from authoritative pointer")
    if pointer["revision"]!=document["pointer_revision"]:
        raise ValueError("Stale opportunity input")
    if ledger is None:
        ledger=load_bundle(root/"ledger/current/markets")
    lm=verify_bundle(ledger,root)
    if lm["revision"]!=document["valuation_manifest_revision"]:
        raise ValueError("Stale valuation input")
    bridge=copy.deepcopy(document["bridge_request"])
    if bridge.get("valuation_revision")!=lm["snapshot_revision"]:
        raise ValueError("Reviewed valuation pin differs")
    working=index
    batches=[]
    for raw in document["discovery_batches"]:
        if raw.get("evaluations"):
            raise ValueError("Discovery cannot bypass reviewed evaluation")
        batch=dict(copy.deepcopy(raw),base_revision=working["revision"])
        working=di.advance(working,batch)["index"]
        batches.append(batch)
    return dict(base_index_revision=index["revision"],
                base_history_revision=history_revision(history),
                previous_run_revision=previous["manifest"]["revision"],
                valuation_manifest_revision=lm["revision"],
                bridge_request=bridge,discovery_batches=batches)
