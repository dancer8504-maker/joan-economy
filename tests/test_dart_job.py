import unittest,tempfile,json,os
from pathlib import Path
from datetime import datetime,timezone,timedelta
from unittest.mock import patch
from scripts import dart_job
from scripts.dart_screen import snapshot_for_update
NOW=datetime(2026,12,12,22,tzinfo=timezone(timedelta(hours=9)))
class DartJob(unittest.TestCase):
    def test_merge_only_dart_and_revocation(self):
        with tempfile.TemporaryDirectory() as tmp,patch("scripts.dart_job.now",return_value=NOW):
            snapshot=Path(tmp)/"latest.json";out=Path(tmp)/"result.json"
            old={"news":[{"title":"keep"}],"updatedAt":"unchanged","dartScreen":snapshot_for_update({},NOW,True)}
            snapshot.write_text(json.dumps(old))
            candidate=dict(old["dartScreen"],status="error",attemptDay=NOW.date().isoformat())
            out.write_text(json.dumps(candidate))
            with patch.dict(os.environ,{"JOAN_DART_ENABLED":"false"}):
                with self.assertRaises(ValueError):dart_job.merge(snapshot,out)
            self.assertEqual(json.loads(snapshot.read_text()),old)
            with patch.dict(os.environ,{"JOAN_DART_ENABLED":"true"}):
                self.assertTrue(dart_job.merge(snapshot,out))
            self.assertEqual(json.loads(snapshot.read_text()),dict(old,dartScreen=candidate))
    def test_scan_requires_key_and_gate(self):
        with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{"JOAN_DART_KEY":"test","JOAN_DART_PUBLICATION":""}):
            p=Path(tmp)/"missing.json"
            self.assertFalse(dart_job.scan(p,p))
            self.assertFalse(p.exists())
