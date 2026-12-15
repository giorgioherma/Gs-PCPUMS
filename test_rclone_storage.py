import tempfile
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
