import tempfile
import unittest
from pathlib import Path
from inventory import collect, digest, publish
class InventoryTests(unittest.TestCase):
    def test_order_and_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            a=p/'a'; a.write_bytes(b'abc')
            b=p/'b'; b.symlink_to(a)
            rows=collect([str(b),str(a)])
            self.assertEqual(rows,collect([str(a),str(b)]))
            self.assertEqual(rows[0][1:3],('file',3))
            self.assertEqual(rows[1][1:3],('symlink',None))
            self.assertEqual(digest(rows),digest(collect([str(a),str(b)])))
    def test_missing_and_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            with self.assertRaises(FileNotFoundError): collect([str(p/'missing')])
            with self.assertRaises(ValueError): collect([str(p),str(p)])
    def test_projection_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            a=p/'a'; a.write_bytes(b'abc')
            rows=collect([str(a)])
            out=p/'snapshot'
            manifest=publish(rows,out,'fixture','1')
            self.assertEqual(manifest['row_count'],1)
            self.assertEqual(manifest['logical_sha256'],digest(rows))
            self.assertTrue((out/'manifest.json').is_file())
            with self.assertRaises(FileExistsError): publish(rows,out,'fixture','1')
if __name__=='__main__': unittest.main()
