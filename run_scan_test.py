"""One-pass, 91-source diagnostic report for the pinned scanner snapshot.

Dry by default. Windows --run attempts only existing eligible transports,
with the existing scanner access gates and pacing. Never schedules anything.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path
import acquisition_hourly_scan as scanner

SCHEMA = "pcpums-single-pass-v3"


def test_report(run=False, output=Path("scan-test-report.json"), captures=None):
    captures = captures or {}
    plan = scanner.qualification_plan()
    rows = []
    for item in plan["sources"] + plan["excluded_sources"]:
        eligible = item["eligible_for_test"]
        rows.append(dict(source=item["source"], reader=item["reader"],
                         route_count=item.get("route_count",1 if eligible else 0),
                         public_routes=item.get("public_routes",{}),
                         access_gate=item.get("access_gate"),
                         transport=item["transport"], eligible_for_test=eligible,
                         capture_available=item["source"] in captures, attempted=False,
                         status="eligible_not_run" if eligible else item["transport"]))
    report = dict(schema=SCHEMA, at_utc=scanner.stamp(),
                  mode="single_pass" if run else "capture_only" if captures else "dry_preflight",
                  production_enabled=False, scheduling_enabled=False,
                  research_count=plan["research_count"], target_count=plan["target_count"],
                  reader_counts=plan["reader_counts"], results=rows,
                  completed=False)
    def save():
        report["attempted_count"] = sum(r["attempted"] for r in rows)
        report["status_counts"] = dict(Counter(r["status"] for r in rows))
        report["observed_count"] = sum(r["status"] == "observed" for r in rows)
        report["capture_observed_count"] = sum(r["status"] in ("capture_observed","capture_partial") for r in rows)
        report["finished_at_utc"] = scanner.stamp()
        output.parent.mkdir(parents=True, exist_ok=True)
        tmp = output.with_suffix(output.suffix+".tmp")
        tmp.write_text(json.dumps(report,indent=2,ensure_ascii=True)+"\n",encoding="utf-8")
        tmp.replace(output)
    save()
    paused=set()
    try:
        if run or captures:
            for i, item in enumerate(rows,1):
                if not (run and item["eligible_for_test"] or item["capture_available"]):
                    continue
                source=item["source"]
                item.update(attempted=True,status="in_progress")
                save()
                print(f"[{i}/{len(rows)}] {source}: checking",flush=True)
                try:
                    receipt=next(scanner.cycle([source],None,paused,captures))
                    item.update(scanner.aggregate_receipt(receipt))
                except KeyboardInterrupt:
                    item["status"]="interrupted"
                    raise
                except Exception as exc:
                    item.update(status="failed",stage="unexpected",error=type(exc).__name__)
                save()
                print(f"  {item['status']} ({item.get('listing_count',0)} listings)",flush=True)
        report["completed"]=True
    except KeyboardInterrupt:
        print("Interrupted; partial report saved.",flush=True)
    finally:
        save()
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run",action="store_true",help="Attempt eligible sources once (Windows only)")
    parser.add_argument("--output",type=Path,default=Path("scan-test-report.json"))
    parser.add_argument("--capture-manifest",help="Optional owner-supplied local input; no access gates changed")
    args=parser.parse_args()
    if args.run and sys.platform!="win32":
        parser.error("Live diagnostic execution is Windows-local only.")
    from acquisition_capture_transport import manifest
    try:
        captures=manifest(args.capture_manifest) if args.capture_manifest else None
    except (OSError,ValueError,TypeError,KeyError) as ex:
        parser.error("Invalid capture manifest: "+type(ex).__name__)
    report=test_report(args.run,args.output,captures)
    print(json.dumps({k:v for k,v in report.items() if k!="results"},indent=2))
    print("Report: "+str(args.output.resolve()),flush=True)
    return 0 if report["completed"] else 130

if __name__=="__main__":
    raise SystemExit(main())
