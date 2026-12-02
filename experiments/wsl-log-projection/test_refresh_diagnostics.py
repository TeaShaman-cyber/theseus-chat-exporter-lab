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
    def test_readback_check_survives_optimization(self):
        with tempfile.TemporaryDirectory() as td:
            observation={'schema_version':1,'files':[('b','x',1,'stable_read'),('a','y',1,'stable_read')],'events':[], 'file_limit_reached':False,'directory_errors':0}
            with self.assertRaises(RuntimeError):
                publish(observation,Path(td)/'bad')

if __name__=='__main__':unittest.main()
