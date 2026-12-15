"""Bulk transfer of verified immutable hybrid objects through owner-authorized rclone.

DirectoryObjects remains the local staging backend. No publication, sync,
deletion, shared-link creation, or marketplace access. Remote bytes are
independently downloaded and checked before any caller can publish a pointer.
"""
import configparser
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import urlencode

from drive_objects import DriveObjects, private, file_id, API, FIELDS
from hybrid_storage import DirectoryObjects, sha, verify_manifest, MAX_OBJECT_BYTES
from hybrid_operational import verify_pointer, restore_run

ROOT = "pcpums:Gs-PCPUMS-Storage"
HEX = re.compile(r"[0-9a-f]{64}")


def descriptors(pointers):
    """Deduplicate by immutable digest and require portable local locators."""
    result = {}
    for pointer in pointers:
        verify_pointer(pointer)
        for obj in verify_manifest(pointer["storage"])["objects"].values():
            h = obj["sha256"]
            if obj["locator"] != h or (h in result and result[h] != obj["size"]):
                raise ValueError("Invalid portable hybrid locator")
            result[h] = obj["size"]
    if not result:
        raise ValueError("No verified objects")
    return result


def verify_files(path, expected):
    for h, n in expected.items():
        p = Path(path) / h
        if not HEX.fullmatch(h) or not 0 < n <= MAX_OBJECT_BYTES:
            raise ValueError("Invalid expected object")
        if not p.is_file() or p.is_symlink() or p.stat().st_size != n or sha(p.read_bytes()) != h:
            raise ValueError("Missing or corrupt local object")


class RcloneStorage:
    def __init__(self, config, folder="staging/engine-v1/objects", runner=subprocess.run):
        self.config = Path(config).resolve(strict=True)
        if not re.fullmatch(r"(?:[a-zA-Z0-9_-]+/)*[a-zA-Z0-9_-]+", folder):
            raise ValueError("Invalid storage subfolder")
        self.remote = ROOT + "/" + folder
        self.runner = runner

    def _run(self, *args):
        env = {k:v for k,v in os.environ.items()
               if not k.startswith("RCLONE_") and k != "PCPUMS_RCLONE_CONFIG"}
        p = self.runner(["rclone","--config",str(self.config),*map(str,args)],
                        check=False, capture_output=True, timeout=600, env=env)
        if p.returncode:
            # Do not expose subprocess diagnostics: they may contain private paths.
            raise RuntimeError("rclone operation failed: " + str(args[0]) + " (" + str(p.returncode) + ")")
        return p.stdout

    def _token(self):
        p = configparser.ConfigParser(interpolation=None)
        p.read(self.config)
        c = p["pcpums"]
        if c.get("type") != "drive" or c.get("scope") != "drive.file" or not c.get("client_id"):
            raise ValueError("Expected restricted custom Drive remote")
        return json.loads(c["token"])["access_token"]

    def _folder(self, path):
        # Older rclone Drive --stat treats a named folder as a root and may
        # omit its ID. Listing its parent yields actual directory entries.
        remote, relative = path.split(":",1)
        parent, _, name = relative.rpartition("/")
        if not name or remote != "pcpums":
            raise ValueError("Expected named Drive folder")
        entries = json.loads(self._run("lsjson",remote+":"+parent,"--dirs-only","--max-depth","1"))
        matches = [e for e in entries if e.get("Name") == name and e.get("IsDir") is True]
        if len(matches) != 1:
            raise ValueError("Drive folder missing or ambiguous")
        return file_id(matches[0].get("ID"))

    def _private_store(self):
        # The rclone metadata call also refreshes expired credentials when necessary.
        root = self._folder(ROOT)
        target = self._folder(self.remote)
        DriveObjects(root,self._token)
        return DriveObjects(target,self._token)

    def _verify_remote(self, store, expected):
        # Check ownership, identity uniqueness, size and available provider SHA for
        # referenced objects. Ignore unrelated immutable objects; never delete.
        seen = set()
        page = None
        tokens = set()
        while True:
            params = {"q":"'"+store.folder+"' in parents and trashed = false",
                      "fields":"nextPageToken,files("+FIELDS+")","pageSize":"1000"}
            if page: params["pageToken"] = page
            raw,_ = store._call(API+"?"+urlencode(params),limit=8*1024*1024)
            response = json.loads(raw)
            for meta in response.get("files",[]):
                h = meta.get("name")
                if h not in expected:
                    continue
                private(meta)
                if (h in seen or meta.get("parents") != [store.folder]
                        or meta.get("size") != str(expected[h])
                        or (meta.get("sha256Checksum") and meta["sha256Checksum"] != h)):
                    raise ValueError("Remote object identity or integrity mismatch")
                seen.add(h)
            page = response.get("nextPageToken")
            if not page: break
            if page in tokens: raise ValueError("Repeated Drive page token")
            tokens.add(page)
        if seen != set(expected):
            raise ValueError("Remote object set incomplete")

    def transfer(self, source, restored, pointers):
        """Upload staged immutable objects and verify a fresh remote download."""
        source, restored = Path(source).resolve(), Path(restored).resolve()
        expected = descriptors(pointers)
        verify_files(source,expected)
        if restored.exists() and any(restored.iterdir()):
            raise ValueError("Restore directory must be empty")
        if source == restored or source in restored.parents or restored in source.parents:
            raise ValueError("Restore must be independent of staging")
        restored.mkdir(parents=True,exist_ok=True)
        self._run("mkdir",self.remote)
        store = self._private_store()
        import tempfile
        with tempfile.TemporaryDirectory() as temp:
            names=Path(temp)/"objects.txt"
            names.write_text("".join(h+"\n" for h in sorted(expected)),encoding="ascii")
            opts=("--files-from-raw",str(names),"--checksum","--transfers","4","--checkers","4","--retries","2","--low-level-retries","3")
            self._run("copy",source,self.remote,"--immutable",*opts)
            self._verify_remote(store,expected)
            self._run("copy",self.remote,restored,"--immutable",*opts)
        verify_files(restored,expected)
        return {"objects":len(expected),"bytes":sum(expected.values())}

    def download(self, restored, pointers):
        """Recover using only sealed pointers, not the original local object cache."""
        restored = Path(restored).resolve()
        expected = descriptors(pointers)
        if restored.exists() and any(restored.iterdir()):
            raise ValueError("Restore directory must be empty")
        restored.mkdir(parents=True,exist_ok=True)
        store = self._private_store()
        self._verify_remote(store,expected)
        import tempfile
        with tempfile.TemporaryDirectory() as temp:
            names=Path(temp)/"objects.txt"
            names.write_text("".join(h+"\n" for h in sorted(expected)),encoding="ascii")
            self._run("copy",self.remote,restored,"--immutable","--files-from-raw",names,
                      "--checksum","--transfers","4","--checkers","4","--retries","2","--low-level-retries","3")
        verify_files(restored,expected)
        return {"objects":len(expected),"bytes":sum(expected.values())}

    def restore(self, pointer, history, directory):
        return restore_run(pointer,history,DirectoryObjects(directory).get)
