import tempfile
import unittest
from pathlib import Path
import duckdb
from log_projection import publish
from refresh_diagnostics import refresh

class RefreshTests(unittest.TestCase):
    def test_refresh_and_failure_keep_last_good(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/'logs'
            root.mkdir()
            dest=Path(td)/'warehouse.duckdb'
            log=root/'a.log'
            log.write_bytes(b'2026-12-02T15:00:04Z [error] renderer timeout PRIVATE_EXAMPLE\n')
            refresh(root,dest)
            with duckdb.connect(str(dest),read_only=True) as db:
                self.assertEqual(db.execute('select count(*) from events').fetchone()[0],1)
            log.write_bytes(log.read_bytes()+b'2026-12-02T15:00:05Z [info] completed\n')
            refresh(root,dest)
            with duckdb.connect(str(dest),read_only=True) as db:
                self.assertEqual(db.execute('select count(*) from events').fetchone()[0],2)
                self.assertEqual(db.execute('select count(*) from refresh_receipt').fetchone()[0],1)
            before=dest.read_bytes()
            with self.assertRaises((ValueError,RuntimeError)):
                refresh(root/'missing',dest)
            self.assertEqual(dest.read_bytes(),before)
            self.assertNotIn(b'PRIVATE_EXAMPLE',before)
    def test_refuses_shared_output_parent(self):
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            root=base/'logs'; root.mkdir()
            (root/'a.log').write_bytes(b'2026-12-02T15:00:04Z [info] synthetic\n')
            shared=base/'shared'; shared.mkdir(mode=0o755)
            with self.assertRaises(ValueError):
                refresh(root,shared/'warehouse.duckdb')
            self.assertEqual(list(shared.iterdir()),[])

    def test_invalid_existing_destinations(self):
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            root=base/'logs'; root.mkdir()
            (root/'a.log').write_bytes(b'2026-12-02T15:00:04Z [info] synthetic\n')
            target=base/'target'; target.write_bytes(b'unchanged')
            alias=base/'alias'; alias.symlink_to(target)
            directory=base/'directory'; directory.mkdir()
            for dest in (alias,directory,base/'.refresh.lock',root/'warehouse.duckdb'):
                with self.subTest(dest=dest):
                    with self.assertRaises(ValueError):
                        refresh(root,dest)
            self.assertEqual(target.read_bytes(),b'unchanged')
            self.assertTrue(alias.is_symlink())
            self.assertTrue(directory.is_dir())
            self.assertFalse((base/'.refresh.lock').exists())

    def test_refuses_nonprivate_lock(self):
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            root=base/'logs'; root.mkdir()
            (root/'a.log').write_bytes(b'2026-12-02T15:00:04Z [info] synthetic\n')
            lock=base/'.refresh.lock'; lock.touch(mode=0o644); lock.chmod(0o644)
            with self.assertRaises(ValueError):
                refresh(root,base/'warehouse.duckdb')
            self.assertFalse((base/'warehouse.duckdb').exists())

    def test_readback_check_survives_optimization(self):
        with tempfile.TemporaryDirectory() as td:
            observation={'schema_version':1,'files':[('b','x',1,'stable_read'),('a','y',1,'stable_read')],'events':[], 'file_limit_reached':False,'directory_errors':0}
            with self.assertRaises(RuntimeError):
                publish(observation,Path(td)/'bad')

if __name__=='__main__':unittest.main()
