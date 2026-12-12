import unittest
from datetime import datetime,timedelta,timezone
from scripts.ops_monitor import record,valid_record,MAX_RECORDS
NOW=datetime(2026,12,12,12,tzinfo=timezone.utc)
ENV={"JOAN_COLLECTION_KIND":"breaking","GITHUB_EVENT_NAME":"schedule","GITHUB_RUN_ID":"100","GITHUB_RUN_ATTEMPT":"1","JOAN_EVENT_SCHEDULE":"7,22,37,52 * * * *"}
RESULT={"healthy":8,"total":8}
class Monitor(unittest.TestCase):
    def test_first_receipt(self):
        m=record({},RESULT,NOW,NOW+timedelta(seconds=3),ENV)
        self.assertEqual(m["trackingSince"],m["records"][0]["finishedAt"])
        self.assertTrue(valid_record(m["records"][0]))
    def test_no_unconfigured_local_receipt(self):
        self.assertIsNone(record({},RESULT,NOW,NOW,{}))
    def test_distinguish_push_and_schedule(self):
        a=record({},RESULT,NOW,NOW,ENV)
        b=record({"monitor":a},RESULT,NOW+timedelta(minutes=30),NOW+timedelta(minutes=30),dict(ENV,JOAN_COLLECTION_KIND="full",GITHUB_EVENT_NAME="push",GITHUB_RUN_ID="101"))
        self.assertEqual([x["event"] for x in b["records"]],["schedule","push"])
        self.assertIsNone(b["records"][-1]["schedule"])
    def test_failed_sources_are_not_success(self):
        m=record({},{"healthy":0,"total":8},NOW,NOW,ENV)
        self.assertEqual(m["records"][0]["healthy"],0)
    def test_repeated_idempotent(self):
        a=record({},RESULT,NOW,NOW,ENV)
        b=record({"monitor":a},RESULT,NOW,NOW,ENV)
        self.assertEqual(len(b["records"]),1)
    def test_expire_old(self):
        a=record({},RESULT,NOW,NOW,ENV)
        later=NOW+timedelta(days=8)
        b=record({"monitor":a},RESULT,later,later,dict(ENV,GITHUB_RUN_ID="101"))
        self.assertEqual(len(b["records"]),1)
        self.assertEqual(b["trackingSince"],a["trackingSince"])
    def test_invalid_schedule(self):
        with self.assertRaises(ValueError):record({},RESULT,NOW,NOW,dict(ENV,JOAN_EVENT_SCHEDULE="bad"))
    def test_future_or_malformed_history(self):
        a=record({},RESULT,NOW,NOW,ENV)
        a["records"].append(dict(a["records"][0],runId="102",finishedAt=(NOW+timedelta(days=1)).isoformat()))
        a["records"].append({})
        b=record({"monitor":a},RESULT,NOW,NOW,ENV)
        self.assertEqual(len(b["records"]),1)
