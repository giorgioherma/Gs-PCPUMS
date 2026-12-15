"""Authorized Drive REST transport for immutable hybrid objects.

Requires a caller-managed OAuth token provider; no credentials are stored here.
No file updates, sharing, deletion, search crawling, or implicit fallback.
"""
import json
import re
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from hybrid_storage import sha, MAX_OBJECT_BYTES

API = "https://www.googleapis.com/drive/v3/files"
UPLOAD = "https://www.googleapis.com/upload/drive/v3/files"
FIELDS = "id,name,size,sha256Checksum,parents,trashed,shared,permissions(type,role)"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Unexpected Drive redirect")


def file_id(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        raise ValueError("Invalid Drive object ID")
    return value


def private(meta):
    if (meta.get("trashed") is not False or meta.get("shared") is not False
            or not meta.get("permissions")
            or any(p.get("type") != "user" or p.get("role") != "owner"
                   for p in meta["permissions"])):
        raise ValueError("Drive privacy not established")


class DriveObjects:
    """Resumable single-object uploads and bounded authenticated downloads."""
    def __init__(self, folder_id, token_provider, opener=None):
        self.folder = file_id(folder_id)
        self.token_provider = token_provider
        self.opener = opener or build_opener(NoRedirect())
        meta = self._metadata(self.folder, FIELDS + ",mimeType")
        private(meta)
        if meta.get("mimeType") != "application/vnd.google-apps.folder":
            raise ValueError("Drive object destination is not a folder")

    def _call(self, url, method="GET", body=None, headers=None, limit=65536):
        parsed = urlsplit(url)
        if (parsed.scheme != "https" or parsed.netloc != "www.googleapis.com"
                or not parsed.path.startswith(("/drive/v3/files", "/upload/drive/v3/files"))
                or parsed.fragment):
            raise ValueError("Unexpected Drive endpoint")
        token = self.token_provider()
        if not isinstance(token, str) or not token or "\r" in token or "\n" in token:
            raise ValueError("Authorized Drive access token required")
        req = Request(url, data=body, method=method,
                      headers={"Authorization":"Bearer " + token, **(headers or {})})
        with self.opener.open(req, timeout=60) as response:
            data = response.read(limit+1)
            if len(data) > limit:
                raise ValueError("Drive response exceeds bound")
            return data, response.headers

    def _metadata(self, locator, fields=FIELDS):
        raw, _ = self._call(API + "/" + file_id(locator) + "?" + urlencode({"fields":fields}))
        return json.loads(raw)

    def put(self, raw, digest):
        if not 0 < len(raw) <= MAX_OBJECT_BYTES or sha(raw) != digest:
            raise ValueError("Invalid Drive object bytes")
        # No retry of uncertain creates: failed upload may leave an orphan.
        url = UPLOAD + "?" + urlencode({"uploadType":"resumable","fields":FIELDS})
        metadata = json.dumps(dict(name=digest+".json.gz", parents=[self.folder],
                                   mimeType="application/gzip")).encode()
        _, headers = self._call(url,"POST",metadata,
            {"Content-Type":"application/json; charset=UTF-8",
             "X-Upload-Content-Type":"application/gzip",
             "X-Upload-Content-Length":str(len(raw))})
        session = headers.get("Location")
        if not isinstance(session, str) or not session.startswith(UPLOAD+"?"):
            raise ValueError("Unexpected Drive upload session")
        result, _ = self._call(session,"PUT",raw,
            {"Content-Type":"application/gzip","Content-Length":str(len(raw))})
        locator = file_id(json.loads(result)["id"])
        meta = self._metadata(locator)
        private(meta)
        if (meta.get("id") != locator or meta.get("parents") != [self.folder]
                or meta.get("name") != digest+".json.gz"
                or meta.get("size") != str(len(raw))
                or (meta.get("sha256Checksum") and meta["sha256Checksum"] != digest)):
            raise ValueError("Drive upload metadata mismatch")
        if self.get(locator) != raw:
            raise ValueError("Drive upload readback mismatch")
        return locator

    def get(self, locator):
        locator = file_id(locator)
        meta = self._metadata(locator)
        private(meta)
        if meta.get("id") != locator or meta.get("parents") != [self.folder]:
            raise ValueError("Drive object outside expected folder")
        raw, _ = self._call(API + "/" + locator + "?alt=media",limit=MAX_OBJECT_BYTES)
        if (meta.get("size") != str(len(raw))
                or (meta.get("sha256Checksum") and meta["sha256Checksum"] != sha(raw))):
            raise ValueError("Drive download metadata mismatch")
        return raw
