"""Revision-bound local accelerator over verified immutable discovery partitions.

Not an authoritative index or a publication mechanism. Builds/refreshed from
the trusted hybrid manifest, reads only changed index shards, and never needs
the full screening report. Returned work is advisory; the authoritative
discovery engine remains responsible for publication and exact chronology.
"""
import json
import sqlite3

import discovery_index as di
import hybrid_storage as hs


def fingerprints(record):
    return {name: [di.digest(f["value"]), f["observed_utc"],
                   sorted(di.digest(x) for x in f["alternatives"])]
            for name, f in record["fields"].items()}


class Lookup:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA cache_size=-8192")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS shards(name TEXT PRIMARY KEY, sha TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS seen(
                key TEXT PRIMARY KEY, source TEXT NOT NULL, url TEXT NOT NULL,
                stable INTEGER NOT NULL, shard TEXT NOT NULL,
                material_revision TEXT NOT NULL, fields TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS seen_url ON seen(source,url);
            CREATE INDEX IF NOT EXISTS seen_shard ON seen(shard);
        """)

    def close(self):
        self.db.close()

    def revision(self):
        row = self.db.execute("SELECT v FROM meta WHERE k='manifest'").fetchone()
        return row[0] if row else None

    def refresh(self, manifest, get, expected_previous_revision):
        """One transaction; verify each changed immutable shard before caching."""
        body = hs.verify_manifest(manifest)
        wanted = {name: obj for name,obj in body["objects"].items()
                  if name.startswith("index/") and name != "index/meta"}
        read = reused = inserted = 0
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if self.revision() != expected_previous_revision:
                raise ValueError("Stale local lookup revision")
            previous = dict(self.db.execute("SELECT name,sha FROM shards"))
            changed = {n for n,obj in wanted.items() if previous.get(n) != obj["sha256"]}
            removed = set(previous)-set(wanted)
            for name in sorted(changed | removed):
                self.db.execute("DELETE FROM seen WHERE shard=?", (name,))
                self.db.execute("DELETE FROM shards WHERE name=?", (name,))
            for name,obj in sorted(wanted.items()):
                if name not in changed:
                    reused += 1
                    continue
                rows = hs.read_object(obj,get)
                if not isinstance(rows,dict):
                    raise ValueError("Invalid discovery partition")
                read += 1
                for key, record in rows.items():
                    if (record.get("key") != key or hs.bucket(key) != name.split("/")[1]
                            or di.material_revision(record) != record.get("material_revision")):
                        raise ValueError("Invalid discovery row")
                    identity = json.loads(key)
                    if (identity[0] != record["source"]
                            or (identity[1]=="id" and identity[2]!=record["listing_id"])
                            or (identity[1]=="url" and (record["listing_id"] is not None
                                                      or identity[2]!=record["url"]))):
                        raise ValueError("Discovery identity mismatch")
                    self.db.execute("INSERT INTO seen VALUES(?,?,?,?,?,?,?)",
                        (key,record["source"],record["url"],int(record["listing_id"] is not None),
                         name,record["material_revision"],json.dumps(fingerprints(record),separators=(",",":"))))
                    inserted += 1
                self.db.execute("INSERT INTO shards VALUES(?,?)",(name,obj["sha256"]))
            if self.db.execute("SELECT count(*) FROM seen").fetchone()[0] != body["record_count"]:
                raise ValueError("Lookup record count mismatch")
            self.db.execute("INSERT OR REPLACE INTO meta VALUES('manifest',?)",(manifest["revision"],))
        return dict(shards_read=read,shards_reused=reused,rows_inserted=inserted)

    def plan(self, observations, expected_revision):
        """Only observed rows queried; known URL ambiguity must remain reviewable.

        Fingerprint differences may conservatively reopen equivalent raw values.
        No decision about sale, availability, profitability, or checkpoint.
        """
        if self.revision() != expected_revision or expected_revision is None:
            raise ValueError("Missing or stale lookup revision")
        output = {}
        for row in observations:
            i = di.identity(row["url"],row.get("listing_id"),row.get("identity_proof"))
            material = row.get("material",{})
            if not isinstance(material,dict) or set(material)-di.MATERIAL:
                raise ValueError("Unknown material fields")
            retrieved = di.utc(row["retrieved_utc"])
            observed = di.utc(row["observed_utc"]) if row.get("observed_utc") else None
            if observed is not None and observed > retrieved:
                raise ValueError("Future discovery evidence")
            stable = self.db.execute("SELECT key FROM seen WHERE source=? AND url=? AND stable=1",
                                     (i["source"],i["url"])).fetchall()
            fallback = json.dumps([i["source"],"url",i["url"]],separators=(",",":"))
            key = i["key"]
            if len(stable)>1 or (i["listing_id"] is not None and stable and stable[0][0]!=key):
                reason = "identity_review"
            elif i["listing_id"] is not None and self.db.execute("SELECT 1 FROM seen WHERE key=?",(fallback,)).fetchone():
                reason = "identity_review"
            else:
                if i["listing_id"] is None and stable:
                    key = stable[0][0]
                known = self.db.execute("SELECT fields FROM seen WHERE key=?",(key,)).fetchone()
                if known is None:
                    reason = "new"
                else:
                    fields = json.loads(known[0])
                    reason = "unchanged"
                    for name,value in material.items():
                        if value is None:
                            continue
                        prior = fields.get(name)
                        if prior is None:
                            reason = "changed"
                            break
                        old = di.utc(prior[1]) if prior[1] else None
                        h = di.digest(value)
                        if observed is not None and (old is None or observed > old):
                            changed = h != prior[0] or bool(prior[2])
                        elif observed is None or old == observed:
                            changed = h != prior[0] and h not in prior[2]
                        else:
                            changed = False
                        if changed:
                            reason = "changed"
                            break
            # Repeated sightings cannot erase earlier evidence of work.
            if key not in output or output[key] == "unchanged":
                output[key] = reason
        return dict(work={k:v for k,v in output.items() if v!="unchanged"},
                    unchanged=sum(v=="unchanged" for v in output.values()),
                    observed_unique=len(output))
