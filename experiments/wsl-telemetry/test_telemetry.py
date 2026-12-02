import tempfile
import json
import unittest
from pathlib import Path
from telemetry import summarize, publish, capture, load_observation
from unittest.mock import patch

class TelemetryTests(unittest.TestCase):
    def test_missing_pss_is_not_zero(self):
        rows=summarize([('ChatGPT',100,70),('ChatGPT',200,None)])
        row=next(r for r in rows if r[0]=='ChatGPT')
        self.assertEqual(row,('ChatGPT',2,2,300,1,None))
    def test_absence_and_exact_sum(self):
        rows=summarize([('codex',100,50),('codex',80,40)])
        self.assertEqual(rows,[('ChatGPT',0,0,0,0,0),('codex',2,2,180,2,90)])
    def test_unknown_rss_and_unrelated_process(self):
        rows=summarize([('ChatGPT',None,40),('other',10,10)])
        self.assertEqual(rows[0],('ChatGPT',1,0,None,1,40))
        self.assertEqual(rows[1],('codex',0,0,0,0,0))
    def test_replay_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            observation={'schema_version':2,'capture_sha256':'a'*64,'observed_at':'2026-01-01T00:00:00Z','package_version':'fixture','mem_total_kib':1000,'mem_available_kib':500,'groups':summarize([('ChatGPT',100,50)])}
            a=publish(observation,root/'a')
            b=publish(observation,root/'b')
            self.assertEqual(a,b)
            self.assertEqual(a['capture_sha256'],'a'*64)
            self.assertNotEqual(a['publisher_sha256'],a['capture_sha256'])
            self.assertEqual((root/'a'/'manifest.json').read_bytes(),(root/'b'/'manifest.json').read_bytes())
            with self.assertRaises(FileExistsError): publish(observation,root/'a')

    def test_exact_process_names_and_non_utf8(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for pid,name in enumerate((b'ChatGPT',b'ChatGPT ',b'\xff',b'codex'),1):
                proc=root/str(pid)
                proc.mkdir()
                (proc/'comm').write_bytes(name+b'\n')
                (proc/'status').write_bytes(b'VmRSS: 100 kB\n')
                (proc/'smaps_rollup').write_bytes(b'Pss: 50 kB\n')
            with patch('telemetry.subprocess.check_output',return_value='fixture'):
                obs=capture(root)
            self.assertEqual(obs['groups'],summarize([('ChatGPT',100,50),('codex',100,50)]))
    def test_duplicate_replay_members_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            file=Path(d)/'obs.json'
            file.write_text('{"package_version":"a","package_version":"b"}')
            with self.assertRaisesRegex(ValueError,'duplicate'):
                load_observation(file)
    def test_capture_identity_is_required(self):
        with tempfile.TemporaryDirectory() as d:
            obs={'schema_version':2,'observed_at':'2026-01-01T00:00:00Z','package_version':'fixture','mem_total_kib':1000,'mem_available_kib':500,'groups':summarize([])}
            with self.assertRaises(ValueError):
                publish(obs,Path(d)/'out')
            self.assertFalse((Path(d)/'out').exists())

if __name__=='__main__': unittest.main()
