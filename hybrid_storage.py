"""Content-addressed physical storage for existing discovery/bridge state.

Drive objects are immutable; the private Git ref is the sole publication lease.
The caller supplies put(bytes, digest)->locator and get(locator)->bytes.
This module does not authenticate, publish, delete or change screening policy.
"""
import gzip
import hashlib
import json
from pathlib import Path
import re

import discovery_index as di
import discovery_bridge as bridge

SCHEMA = "hybrid-storage-v1"
BUCKETS = 64
MAX_OBJECT_BYTES = 16 * 1024 * 1024


def encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def bucket(key):
    source, kind, identity = json.loads(key)
    if not all(isinstance(v, str) and v for v in (source, kind, identity)):
        raise ValueError("Invalid discovery key")
    if kind not in {"id", "url"}:
        raise ValueError("Invalid discovery key kind")
    # Hash source for safe portable object names; full key remains in each row.
    return sha(source.encode())[:16] + "-" + format(int(sha(key.encode())[:2], 16) % BUCKETS, "02x")


def verify_manifest(manifest):
    body = {k: v for k, v in manifest.items() if k != "revision"}
    if (set(body) != {"schema", "parent_revision", "index_revision", "report_revision",
                     "objects", "record_count", "result_count"}
            or body["schema"] != SCHEMA or di.digest(body) != manifest.get("revision")):
        raise ValueError("Invalid hybrid manifest")
    for name, item in body["objects"].items():
        if (not re.fullmatch(r"(?:index|report)/(?:meta|[0-9a-f]{16}-[0-9a-f]{2})", name)
                or set(item) != {"sha256", "size", "locator"}
                or not re.fullmatch(r"[0-9a-f]{64}", item["sha256"])
                or type(item["size"]) is not int or not 0 < item["size"] <= MAX_OBJECT_BYTES
                or not isinstance(item["locator"], str) or not item["locator"]):
            raise ValueError("Invalid hybrid object descriptor")
    if "index/meta" not in body["objects"] or "report/meta" not in body["objects"]:
        raise ValueError("Missing state metadata")
    return body


def _groups(rows):
    groups = {}
    for key, row in rows.items():
        groups.setdefault(bucket(key), {})[key] = row
    return groups


def stage(index, report, put, get, previous=None, expected_previous_revision=None):
    """Stage only new compressed blobs. Never mutate the prior manifest.

    Logical v1 revisions remain exact; this initial implementation still
    materializes the full logical index/report and hashes all shards.
    """
    di.verify(index)
    bridge.verify_report(report)
    old = verify_manifest(previous) if previous is not None else None
    if expected_previous_revision != (previous["revision"] if previous else None):
        raise ValueError("Stale hybrid publication lease")
    objects = {}
    uploaded = reused = uploaded_bytes = 0

    def add(name, value):
        nonlocal uploaded, reused, uploaded_bytes
        raw = gzip.compress(encode(value), mtime=0)
        if len(raw) > MAX_OBJECT_BYTES:
            raise ValueError("Partition exceeds bounded object size")
        h = sha(raw)
        prior = old["objects"].get(name) if old else None
        if prior and prior["sha256"] == h and prior["size"] == len(raw):
            objects[name] = dict(prior)
            reused += 1
            return
        locator = put(raw, h)
        if not isinstance(locator, str) or not locator or get(locator) != raw:
            raise ValueError("Object upload readback mismatch")
        objects[name] = dict(sha256=h, size=len(raw), locator=locator)
        uploaded += 1
        uploaded_bytes += len(raw)

    for label, doc, rows in (("index", index, "records"), ("report", report, "results")):
        add(label + "/meta", {k: v for k, v in doc.items() if k != rows})
        for name, contents in sorted(_groups(doc[rows]).items()):
            add(label + "/" + name, contents)
    manifest = di.seal(dict(schema=SCHEMA, parent_revision=expected_previous_revision,
        index_revision=index["revision"], report_revision=report["revision"], objects=objects,
        record_count=len(index["records"]), result_count=len(report["results"])))
    return manifest, dict(uploaded=uploaded, reused=reused, uploaded_bytes=uploaded_bytes,
                          total_bytes=sum(o["size"] for o in objects.values()))


def read_object(descriptor, get):
    raw = get(descriptor["locator"])
    if not isinstance(raw, bytes) or len(raw) != descriptor["size"] or sha(raw) != descriptor["sha256"]:
        raise ValueError("Corrupt or missing hybrid object")
    return json.loads(gzip.decompress(raw))


def restore(manifest, get):
    """Read all objects by explicit locator; reject corrupt or misplaced rows."""
    m = verify_manifest(manifest)
    documents = {}
    for label, rowfield, revision, count in (
            ("index", "records", "index_revision", "record_count"),
            ("report", "results", "report_revision", "result_count")):
        doc = read_object(m["objects"][label + "/meta"], get)
        if rowfield in doc:
            raise ValueError("Unexpected rows in metadata")
        rows = {}
        for name, descriptor in m["objects"].items():
            if not name.startswith(label + "/") or name.endswith("/meta"):
                continue
            shard = read_object(descriptor, get)
            if not isinstance(shard, dict):
                raise ValueError("Invalid shard")
            for key, value in shard.items():
                if key in rows or bucket(key) != name.split("/")[1] or value.get("key") != key:
                    raise ValueError("Duplicate or misplaced row")
                rows[key] = value
        doc[rowfield] = rows
        if len(rows) != m[count] or doc.get("revision") != m[revision]:
            raise ValueError("Hybrid logical state mismatch")
        documents[label] = doc
    di.verify(documents["index"])
    bridge.verify_report(documents["report"])
    return documents["index"], documents["report"]


class DirectoryObjects:
    """Offline reference backend; Drive transport must meet the same contract."""
    def __init__(self, path):
        self.path = Path(path)
        self.path.mkdir(parents=True, exist_ok=True)

    def put(self, raw, digest):
        if sha(raw) != digest:
            raise ValueError("Invalid object digest")
        path = self.path / digest
        try:
            with path.open("xb") as f:
                f.write(raw)
        except FileExistsError:
            pass
        if self.get(digest) != raw:
            raise ValueError("Existing object differs; do not overwrite")
        return digest

    def get(self, locator):
        if not re.fullmatch(r"[0-9a-f]{64}", locator):
            raise ValueError("Invalid local object locator")
        return (self.path / locator).read_bytes()
