import copy
import io
import json
import tempfile
import unittest
from email.message import Message
from urllib.parse import urlsplit
from hybrid_storage import DirectoryObjects, sha
from hybrid_operational import pack_run, restore_run, stage_next
from drive_objects import DriveObjects
from operational_run import stage_scan
from test_operational_run import history, ledger, doc, A, B, HASH
from test_discovery_bridge import index, request, LATER


class HybridOperationalTests(unittest.TestCase):
    def test_exact_migration_and_next_run(self):
        idx,h,l=index(),history(),ledger()
        initial=stage_scan(idx,h,l,doc(idx,h,l,request(l["snapshot"])),A,B,HASH)
        with tempfile.TemporaryDirectory() as temp:
            s=DirectoryObjects(temp)
            p,stats=pack_run(initial,s.put,s.get)
            self.assertEqual(restore_run(p,initial["history"],s.get),initial)
            q=doc(initial["index"],initial["history"],l,request(l["snapshot"],cutoff=LATER),initial)
            with self.assertRaisesRegex(ValueError,"Stale"):
                stage_next(p,initial["history"],l,q,A,B,HASH,s.put,s.get,"wrong")
            out=stage_next(p,initial["history"],l,q,A,B,HASH,s.put,s.get,p["revision"])
            expected=stage_scan(initial["index"],initial["history"],l,q,A,B,HASH,initial)
            self.assertEqual(restore_run(out["pointer"],out["history"],s.get),expected)
            self.assertEqual(restore_run(p,initial["history"],s.get),initial)


class FakeResponse(io.BytesIO):
    def __init__(self, data, headers=None):
        super().__init__(data)
        self.headers=Message()
        for k,v in (headers or {}).items():
            self.headers[k]=v


class FakeDrive:
    def __init__(self):
        self.raw=None
        self.shared=False
        self.requests=[]

    def open(self, request, timeout):
        self.requests.append((request.method,request.full_url))
        self.assert_token(request)
        path=urlsplit(request.full_url).path
        if request.method=="POST":
            self.meta=json.loads(request.data)
            return FakeResponse(b"",{"Location":"https://www.googleapis.com/upload/drive/v3/files?upload_id=test"})
        if request.method=="PUT":
            self.raw=request.data
            return FakeResponse(b'{"id":"object1"}')
        if "alt=media" in request.full_url:
            return FakeResponse(self.raw)
        meta=dict(trashed=False,shared=self.shared,permissions=[dict(type="user",role="owner")])
        if path.endswith("/folder1"):
            meta.update(id="folder1",mimeType="application/vnd.google-apps.folder")
        else:
            meta.update(id="object1",name=self.meta["name"],parents=["folder1"],
                        size=str(len(self.raw)),sha256Checksum=sha(self.raw))
        return FakeResponse(json.dumps(meta).encode())

    def assert_token(self, request):
        if request.get_header("Authorization")!="Bearer fixture-token":
            raise ValueError("missing fixture token")


class DriveTransportTests(unittest.TestCase):
    def test_immutable_upload_and_readback(self):
        mock=FakeDrive()
        store=DriveObjects("folder1",lambda:"fixture-token",mock)
        raw=b"synthetic object"
        locator=store.put(raw,sha(raw))
        self.assertEqual(locator,"object1")
        self.assertEqual(store.get(locator),raw)
        self.assertEqual([x[0] for x in mock.requests].count("POST"),1)
        self.assertFalse(any(x[0]=="PATCH" for x in mock.requests))
        mock.shared=True
        with self.assertRaisesRegex(ValueError,"privacy"):
            store.get(locator)

    def test_shared_folder_and_bad_digest_rejected(self):
        mock=FakeDrive()
        mock.shared=True
        with self.assertRaisesRegex(ValueError,"privacy"):
            DriveObjects("folder1",lambda:"fixture-token",mock)
        mock.shared=False
        store=DriveObjects("folder1",lambda:"fixture-token",mock)
        with self.assertRaisesRegex(ValueError,"Invalid Drive object"):
            store.put(b"fixture","wrong")
        self.assertFalse(any(x[0]=="POST" for x in mock.requests))
