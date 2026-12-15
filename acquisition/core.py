"""Staging receipts for acquisition. Identity and checkpoints belong to existing engine."""
import copy
import datetime as dt
from email.utils import parsedate_to_datetime
import json
import os
from pathlib import Path
import tempfile

import discovery_index as di
import newest_overlap


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def retry_after(value, epoch):
    """HTTP delta-seconds or HTTP-date; invalid values use ordinary backoff."""
    if not value:
        return 0
    try:
        if value.strip().isdigit():
            return int(value)
        date = parsedate_to_datetime(value)
        if date.tzinfo is None:
            return 0
        return max(0, date.timestamp() - epoch)
    except (ValueError, TypeError, OverflowError):
        return 0


def atomic(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False) as handle:
        temp = handle.name
        try:
            json.dump(value, handle, ensure_ascii=False, indent=2, allow_nan=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        except BaseException:
            os.unlink(temp)
            raise
    os.replace(temp, path)


class Journal:
    """Recoverable page evidence, never a second listing/seen datastore.

    Keep this file and receipts on a PRIVATE staging branch. The engine's
    manifest/index is the only identity/checkpoint authority. A journal may
    span bounded collection sessions, preserving original retrieval times.
    """
    def __init__(self, path, scope, config, manifest_revision):
        self.path = Path(path)
        binding = dict(scope=scope, config=config, manifest_revision=manifest_revision)
        if self.path.exists():
            self.state = json.loads(self.path.read_text())
            body = {k: v for k, v in self.state.items() if k != "revision"}
            if self.state.get("revision") != di.digest(body):
                raise ValueError("Corrupt acquisition journal")
            if self.state["binding"] != binding:
                raise ValueError("Stale journal binding; reconcile against current manifest")
        else:
            self.state = dict(schema="acquisition-page-journal-v1", binding=binding,
                              pages=[], pending=None, terminal=False, errors=[], not_before=0)
            self.save()

    def save(self):
        body = {k: v for k, v in self.state.items() if k != "revision"}
        self.state = di.seal(body)
        atomic(self.path, self.state)

    def append(self, page):
        page = copy.deepcopy(page)
        if self.state["terminal"] or page["request_cursor"] != self.state["pending"]:
            raise ValueError("Noncontiguous page receipt")
        self.state["pages"].append(page)
        # A partial page retains its cursor. Good rows survive; a retry of the
        # same cursor replaces the receipt, never silently skips the gap.
        if page["status"] == "complete":
            self.state.update(pending=page["next_cursor"], terminal=page["exhausted"])
        self.save()

    def retry_partial(self):
        if self.state["pages"] and self.state["pages"][-1]["status"] != "complete":
            return self.state["pages"][-1]
        return None

    def replace_partial(self, page):
        previous = self.retry_partial()
        if previous is None or previous["request_cursor"] != page["request_cursor"]:
            raise ValueError("No matching partial receipt")
        # Preserve evidence from earlier partial attempts as well as retry.
        page = copy.deepcopy(page)
        page["observations"] = previous["observations"] + page["observations"]
        self.state["pages"].pop()
        self.append(page)

    def fail(self, reason):
        self.state["errors"].append(dict(at=now(), cursor=self.state["pending"], reason=reason))
        self.save()


def plan(journal, manifest, get, lookup, cutoff, overlap_pages=1):
    binding = journal.state["binding"]
    if binding["manifest_revision"] != manifest["revision"]:
        raise ValueError("Stale acquisition manifest")
    pages = list(journal.state["pages"])
    if journal.state["errors"] and (not pages or pages[-1]["status"] == "complete") and not journal.state["terminal"]:
        pages.append(dict(scope=binding["scope"], request_cursor=journal.state["pending"],
            next_cursor=None, exhausted=False, status="failed", observations=[],
            proof="acquisition failure receipt sha256:" + di.digest(journal.state["errors"])))
    result = newest_overlap.collect(manifest, get, lookup, binding["scope"],
        binding["config"], pages, cutoff, overlap_pages)
    # This is the existing discovery-batches contract. Worker admission and
    # publication remain opportunity_input/operational_run responsibilities.
    return result
