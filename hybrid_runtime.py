"""Use the published hybrid pointer for real scanner work, without Git publication.

The caller supplies a private checkout and owner-authorized rclone config.
Legacy files are accepted only before migration. If mirrors are still present
after migration, they must match; a failed cloud restore never falls back.
"""
import argparse
import json
from pathlib import Path

from hybrid_operational import verify_pointer, restore_run, stage_next
from hybrid_storage import DirectoryObjects
from market_ledger import file_path, load_bundle, verify_bundle, source_hashes
from operational_run import load_reviewed, verify_run
from rclone_storage import RcloneStorage

POINTER = "opportunities/hybrid-pointer.json"
HISTORY = "opportunities/history.json"
INDEX = "opportunities/discovery-index.json"
CACHE = "opportunities/current-run.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def current(root, store, directory):
    root = Path(root)
    history = read(file_path(root,HISTORY))
    pointer_path = root/POINTER
    if not pointer_path.exists() and not pointer_path.is_symlink():
        # Migration is opt-in. Never use this fallback when a pointer exists.
        old = dict(read(file_path(root,CACHE)),index=read(file_path(root,INDEX)),history=history)
        verify_run(old)
        return old,None
    pointer = read(file_path(root,POINTER))
    verify_pointer(pointer)
    store.download(directory,[pointer])
    run=restore_run(pointer,history,DirectoryObjects(directory).get)
    if (root/INDEX).exists() != (root/CACHE).exists():
        raise ValueError("Incomplete legacy mirror")
    if (root/INDEX).exists():
        if (read(file_path(root,INDEX)) != run["index"]
                or read(file_path(root,CACHE)) != {k:run[k] for k in ("manifest","report","comparisons")}):
            raise ValueError("Legacy mirror and authoritative pointer differ")
    return run,pointer


def stage(root, store, work, request_path, evidence_paths, source_commit, engine_commit,
          expected_pointer_revision):
    """Stage an independently reproduced candidate; caller checks Git ref lease."""
    root,work=Path(root),Path(work)
    if work.resolve().is_relative_to(root.resolve()):
        raise ValueError("Work directory must be outside archive")
    work.mkdir(parents=True,exist_ok=True)
    if any(work.iterdir()):
        raise ValueError("Work directory must be empty")
    previous,pointer=current(root,store,work/"objects")
    if pointer is None or pointer["revision"]!=expected_pointer_revision:
        raise ValueError("Stale or missing published hybrid pointer")
    ledger=load_bundle(root/"ledger/current/markets")
    verify_bundle(ledger,root)
    request,hashes=load_reviewed(root,request_path,evidence_paths)
    objects=DirectoryObjects(work/"objects")
    candidate=stage_next(pointer,previous["history"],ledger,request,source_commit,
                         engine_commit,hashes,objects.put,objects.get,expected_pointer_revision)
    result=restore_run(candidate["pointer"],candidate["history"],objects.get)
    if result["report"]["counts"]["failed"]:
        raise ValueError("Failed reviews cannot replace last valid state")
    stats=store.transfer(work/"objects",work/"readback",[candidate["pointer"]])
    if restore_run(candidate["pointer"],candidate["history"],DirectoryObjects(work/"readback").get)!=result:
        raise ValueError("Cloud readback differs")
    if source_hashes(root,list(hashes))!=hashes:
        raise ValueError("Reviewed inputs changed during stage")
    if read(file_path(root,POINTER))!=pointer or read(file_path(root,HISTORY))!=previous["history"]:
        raise ValueError("Published pointer/history changed during stage")
    return dict(candidate,run=result,verified_remote=stats)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="action",required=True)
    for name in ("recover","stage"):
        p=sub.add_parser(name)
        p.add_argument("archive",type=Path)
        p.add_argument("--config",type=Path,required=True)
        p.add_argument("--work",type=Path,required=True)
        if name=="stage":
            p.add_argument("request")
            p.add_argument("--evidence",nargs="+",required=True)
            p.add_argument("--source-commit",required=True)
            p.add_argument("--engine-commit",required=True)
            p.add_argument("--expected-pointer-revision",required=True)
    a=parser.parse_args()
    store=RcloneStorage(a.config)
    if a.action=="recover":
        run,pointer=current(a.archive,store,a.work)
        output=dict(run=run,pointer=pointer)
    else:
        output=stage(a.archive,store,a.work,a.request,a.evidence,
                     a.source_commit,a.engine_commit,a.expected_pointer_revision)
    print(json.dumps(output,ensure_ascii=False,sort_keys=True))


if __name__=="__main__":
    main()
