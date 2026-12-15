"""Synthetic engineering benchmark; no market observations or production writes."""
import argparse
import gc
import json
import resource
import tempfile
import time
from pathlib import Path

import discovery_index as di
import discovery_bridge as bridge
import hybrid_storage as hs
from test_median_screening import CPU, GPU, market, CUT, LATER, observation
from tracking import utc


def inputs(n):
    v = market(paid=[("si-cpu","SI",100,CPU),("de-cpu","DE",200,CPU),
                     ("hr-gpu","HR",240,GPU),("at-gpu","AT",280,GPU)])
    body = di.verify(di.initialize())
    for i in range(n):
        source = ("bolha", "njuskalo", "willhaben")[i % 3]
        number = 10000000 + i
        url = {"bolha":f"https://www.bolha.com/cpu/a-oglas-{number}",
               "njuskalo":f"https://www.njuskalo.hr/pc-komponente/a-oglas-{number}",
               "willhaben":f"https://www.willhaben.at/iad/kaufen-und-verkaufen/d/a-{number}"}[source]
        slot = i % 20
        if slot < 10:
            material = dict(price=str(200 + i % 100))
        elif slot < 15:
            material = dict(title="MSI RTX 3060 Ti 8GB",category_hint="gpu",price=str(280+i%100))
        elif slot < 17:
            material = dict(price=str(75 + i % 50))
        elif slot == 17:
            material = dict(title="Gaming PC Ryzen 5 5600X RTX 3060 Ti",category_hint="desktop",price="320")
        elif slot == 18:
            material = dict(title="RAM 16GB DDR4",category_hint="ram",price="40")
        else:
            material = dict(title="RTX 3060 Ti faulty",category_hint="gpu",price="50")
        row = observation(url=url, observed=CUT, **material)
        ident = di.identity(url)
        rec = di.new_record(ident)
        di.observe(rec, row, utc(CUT))
        body["records"][ident["key"]] = rec
    body["last_cutoff"] = CUT
    return di.seal(body), v


def scan(index, v, previous=None):
    return bridge.run(index, v, dict(cutoff=CUT, valuation_revision=v["revision"],
                                    reviews={}, compact_deferred_cache=True), previous)


def measure(n, probe=None):
    start = time.perf_counter()
    idx, v = inputs(n)
    t = time.perf_counter()
    report = scan(idx, v)
    screening = time.perf_counter()-t
    assert report["counts"]["failed"] == 0 and report["counts"]["pending"] == n
    assert not report["acknowledgements"]
    store = hs.DirectoryObjects(probe or tempfile.mkdtemp(prefix="pcpums-bench-"))
    t = time.perf_counter()
    manifest, stats = hs.stage(idx, report, store.put, store.get)
    packing = time.perf_counter()-t
    # Compare exact content without retaining two copies of the large corpus.
    expected = idx["revision"], report["revision"]
    counts = report["counts"]
    del idx, report
    gc.collect()
    t = time.perf_counter()
    idx, report = hs.restore(manifest, store.get)
    restored = time.perf_counter()-t
    assert (idx["revision"], report["revision"]) == expected
    t = time.perf_counter()
    again, retry = hs.stage(idx, report, store.put, store.get, manifest, manifest["revision"])
    assert retry["uploaded"] == 0 and again["objects"] == manifest["objects"]
    print("HYBRID_SCALE "+json.dumps(dict(records=n, counts=counts, packed=stats,
        unchanged=retry, screening_seconds=round(screening,3), pack_seconds=round(packing,3),
        restore_seconds=round(restored,3), retry_seconds=round(time.perf_counter()-t,3),
        elapsed_seconds=round(time.perf_counter()-start,3),
        rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        note="synthetic mixed category/model, three sources, actual bridge screening and storage")))
    if probe:
        (Path(probe)/"manifest.json").write_text(json.dumps(manifest),encoding="utf-8")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("records",type=int)
    p.add_argument("--probe",type=Path)
    args = p.parse_args()
    measure(args.records,args.probe)
