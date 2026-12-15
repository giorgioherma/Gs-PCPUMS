import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from hybrid_operational import pack_run
from hybrid_storage import DirectoryObjects
from operational_run import stage_scan
from hybrid_runtime import current,stage,POINTER,HISTORY,INDEX,CACHE
from test_operational_run import history,ledger,doc,A,B,HASH
from test_discovery_bridge import index,request,LATER


class LocalRemote:
    def __init__(self, path): self.path=Path(path); self.calls=0
    def download(self,path,pointers):
        self.calls+=1
        shutil.copytree(self.path,path)
    def transfer(self,source,restored,pointers):
        shutil.copytree(source,restored)
        return {"fixture":True}


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)/"archive"
        self.root.mkdir()
        self.l=ledger()
        idx,h=index(),history()
        self.run=stage_scan(idx,h,self.l,doc(idx,h,self.l,request(self.l["snapshot"])),A,B,HASH)
        self.store=DirectoryObjects(Path(self.temp.name)/"remote")
        self.pointer,_=pack_run(self.run,self.store.put,self.store.get)
        self.remote=LocalRemote(self.store.path)
        self.write(POINTER,self.pointer)
        self.write(HISTORY,self.run["history"])

    def write(self,path,value):
        p=self.root/path
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(json.dumps(value))

    def test_pointer_only_and_legacy_mirror(self):
        a,b=current(self.root,self.remote,Path(self.temp.name)/"download")
        self.assertEqual((a,b),(self.run,self.pointer))
        self.write(INDEX,self.run["index"])
        self.write(CACHE,{k:self.run[k] for k in ("manifest","report","comparisons")})
        self.assertEqual(current(self.root,self.remote,Path(self.temp.name)/"download2")[0],self.run)
        self.write(INDEX,{})
        with self.assertRaisesRegex(ValueError,"mirror"):
            current(self.root,self.remote,Path(self.temp.name)/"download3")

    def test_bad_pointer_never_falls_back(self):
        self.write(INDEX,self.run["index"])
        self.write(CACHE,{k:self.run[k] for k in ("manifest","report","comparisons")})
        self.write(POINTER,{"revision":"wrong"})
        with self.assertRaises(ValueError):
            current(self.root,self.remote,Path(self.temp.name)/"bad")
        self.assertEqual(self.remote.calls,0)
        (self.root/POINTER).unlink()
        self.assertEqual(current(self.root,self.remote,Path(self.temp.name)/"legacy"),(self.run,None))

    def test_new_candidate_does_not_mutate_archive(self):
        q=doc(self.run["index"],self.run["history"],self.l,
              request(self.l["snapshot"],cutoff=LATER),self.run)
        self.write("request.json",q)
        self.write("evidence.json",{"fixture":True})
        # Other tests cover real ledger file verification. Here isolate runtime.
        with patch("hybrid_runtime.load_bundle",return_value=self.l), patch("hybrid_runtime.verify_bundle"):
            out=stage(self.root,self.remote,Path(self.temp.name)/"stage","request.json",
                      ["evidence.json"],A,B,self.pointer["revision"])
        self.assertEqual(out["pointer"]["previous_pointer_revision"],self.pointer["revision"])
        self.assertEqual(json.loads((self.root/POINTER).read_text()),self.pointer)
        self.assertEqual(json.loads((self.root/HISTORY).read_text()),self.run["history"])

    def test_legacy_coordinator_cannot_publish_after_pointer_exists(self):
        from operational_run import prepare_scan
        with self.assertRaisesRegex(ValueError,"hybrid pointer"):
            prepare_scan(self.root,"missing.json",["missing-proof.json"],A,B)
