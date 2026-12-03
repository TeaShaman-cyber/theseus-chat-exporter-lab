import tempfile
import unittest
from pathlib import Path
import duckdb
from log_projection import classify, scan, publish

class LogProjectionTests(unittest.TestCase):
    def test_header_and_privacy(self):
        row=classify(b'2026-12-02T15:00:04.123Z [error] renderer timeout secret=PRIVATE_EXAMPLE\n')
        self.assertEqual(row,('2026-12-02T15:00:04.123000+00:00','ERROR','renderer|timeout','parsed'))
        self.assertNotIn('PRIVATE_EXAMPLE',str(row))

    def test_compound_diagnostic_labels(self):
        row=classify(b'2026-12-02T15:00:04Z [error] conversationLoad failed with TypeError\n')
        self.assertEqual(row[2],'conversation|type_error')

    def test_body_not_header(self):
        row=classify(b'not a header, INFO: conversation failed\n')
        self.assertIsNone(row[0])
        self.assertEqual(row[1],'UNKNOWN')

    def test_oversize_and_incomplete(self):
        self.assertEqual(classify(b'x'*65537)[3],'oversize')
        self.assertEqual(classify(b'2026-12-02T15:00:04Z [error] unfinished')[3],'incomplete')

    def test_exact_row_limit(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            log=root/'a.log'
            for ending in (b'\n',b''):
                with self.subTest(ending=ending):
                    log.write_bytes(b'x\n'*99999+b'x'+ending)
                    self.assertEqual(len(scan(root)['events']),100000)
                    log.write_bytes(b'x\n'*100000+b'x'+ending)
                    with self.assertRaisesRegex(RuntimeError,'row limit'):
                        scan(root)
            log.write_bytes(b'')
            self.assertEqual(scan(root)['events'],[])
            log.write_bytes(b'\n')
            self.assertEqual(len(scan(root)['events']),1)

    def test_private_output_parent(self):
        obs={'schema_version':1,'files':[],'events':[], 'file_limit_reached':False,'directory_errors':0}
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            shared=base/'shared'; shared.mkdir(mode=0o755)
            alias=base/'alias'; alias.symlink_to(base, target_is_directory=True)
            for parent in (shared,alias):
                with self.subTest(parent=parent):
                    with self.assertRaises(ValueError):
                        publish(obs,parent/'new')
                    self.assertFalse((parent/'new').exists())

    def test_header_separator_grammar(self):
        for sep in (b'',b' ',b'  : - ',b'\t: '):
            with self.subTest(sep=sep):
                self.assertEqual(classify(b'2026-12-02T15:00:04Z'+sep+b'[INFO] message\n')[1],'INFO')
        self.assertEqual(classify(b'2026-12-02T15:00:04Z :\t[INFO] message\n')[1],'UNKNOWN')

    def test_multiple_publication_batches_and_nulls(self):
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            obs={'schema_version':1,'files':[('a',None,None,'unreadable')],
                 'events':[('a',i,None,'UNKNOWN','','unknown_header') for i in range(1,1026)],
                 'file_limit_reached':False,'directory_errors':0}
            receipt=publish(obs,base/'out')
            self.assertEqual(receipt['rows'],{'source_files':1,'events':1025})
            with duckdb.connect(str(base/'out'/'diagnostics.duckdb'),read_only=True) as db:
                self.assertEqual(db.execute('select * from events order by line_no').fetchall(),obs['events'])
                self.assertEqual(db.execute('select * from source_files').fetchall(),obs['files'])
            obs['events']=[*obs['events'],obs['events'][0]]
            with self.assertRaises(duckdb.ConstraintException):
                publish(obs,base/'duplicate')

    def test_replay_and_privacy(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'logs'
            root.mkdir()
            (root/'a.log').write_bytes(b'2026-12-02T15:00:04Z [error] conversation failure PRIVATE_EXAMPLE\n')
            (root/'b.log').symlink_to(root/'a.log')
            obs=scan(root)
            a=Path(d)/'a'
            b=Path(d)/'b'
            self.assertEqual(publish(obs,a),publish(obs,b))
            self.assertEqual((a/'manifest.json').read_bytes(),(b/'manifest.json').read_bytes())
            with duckdb.connect(str(a/'diagnostics.duckdb'),read_only=True) as db:
                self.assertEqual(db.execute('select count(*) from events').fetchone()[0],1)
                self.assertEqual(db.execute('select severity from events').fetchone()[0],'ERROR')
                self.assertNotIn('PRIVATE_EXAMPLE',str(db.execute('select * from events').fetchall()))
            with self.assertRaises(FileExistsError):publish(obs,a)

if __name__=='__main__':unittest.main()
