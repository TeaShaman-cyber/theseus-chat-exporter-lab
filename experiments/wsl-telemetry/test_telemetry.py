import tempfile
import unittest
from pathlib import Path
from telemetry import summarize, publish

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
            observation={'schema_version':1,'observed_at':'2026-01-01T00:00:00Z','package_version':'fixture','mem_total_kib':1000,'mem_available_kib':500,'groups':summarize([('ChatGPT',100,50)])}
            a=publish(observation,root/'a')
            b=publish(observation,root/'b')
            self.assertEqual(a,b)
            self.assertEqual((root/'a'/'manifest.json').read_bytes(),(root/'b'/'manifest.json').read_bytes())
            with self.assertRaises(FileExistsError): publish(observation,root/'a')

if __name__=='__main__': unittest.main()
