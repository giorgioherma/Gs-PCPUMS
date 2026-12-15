import tempfile
import json
import unittest
from pathlib import Path
from unittest.mock import patch
from rclone_storage import RcloneStorage, verify_files
from hybrid_storage import sha

class RcloneStorageTests(unittest.TestCase):
    def test_exact_local_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            raw=b"fixture"
            h=sha(raw)
            p=Path(d)/h
            p.write_bytes(raw)
            verify_files(d,{h:len(raw)})
            p.write_bytes(b"corrupt")
            with self.assertRaises(ValueError): verify_files(d,{h:len(raw)})

    def test_no_remote_path_escape(self):
        with tempfile.TemporaryDirectory() as d:
            cfg=Path(d)/"rclone.conf"; cfg.touch()
            with self.assertRaises(ValueError): RcloneStorage(cfg,"../escape")

    def test_requires_fresh_restore_and_local_integrity_before_remote_calls(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); cfg=root/"conf"; cfg.touch()
            source=root/"source"; source.mkdir()
            restore=root/"restore"; restore.mkdir()
            raw=b"x"; h=sha(raw); (source/h).write_bytes(raw)
            (restore/"existing").touch()
            store=RcloneStorage(cfg,runner=lambda *a,**k:self.fail("unexpected rclone"))
            with patch("rclone_storage.descriptors",return_value={h:1}):
                with self.assertRaises(ValueError): store.transfer(source,restore,[])
                (restore/"existing").unlink()
                (source/h).unlink()
                with self.assertRaises(ValueError): store.transfer(source,restore,[])

    def test_folder_id_resolved_from_unique_parent_entry(self):
        with tempfile.TemporaryDirectory() as d:
            cfg=Path(d)/"conf"; cfg.touch()
            store=RcloneStorage(cfg)
            entry={"Name":"objects","IsDir":True,"ID":"folder-id"}
            with patch.object(store,"_run",return_value=json.dumps([entry])) as run:
                self.assertEqual(store._folder("pcpums:Gs-PCPUMS-Storage/staging/objects"),"folder-id")
                run.assert_called_once_with("lsjson","pcpums:Gs-PCPUMS-Storage/staging","--dirs-only","--max-depth","1")
            for rows in ([],[entry,entry],[{"Name":"objects","IsDir":True}]):
                with patch.object(store,"_run",return_value=json.dumps(rows)):
                    with self.assertRaises(ValueError):
                        store._folder("pcpums:Gs-PCPUMS-Storage/staging/objects")
