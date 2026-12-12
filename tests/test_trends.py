import unittest
from datetime import datetime
from scripts import update as u
from scripts.trends import points,merge_history,trend_stats

NOW=datetime(2026,12,12,12,tzinfo=u.KST)
def m(src="A",d="2026-12-11",v=100,unit="USD"):
    return {"name":"금","source":src,"sourceUrl":"https://example.org/"+src,"kind":"daily","unit":unit,
            "date":d,"value":v,"status":"ok","history":[{"date":d,"value":v}]}
class TestTrends(unittest.TestCase):
    def test_valid_points(self):
        a=points([{"date":"2026-12-11","value":2},{"date":"2026-12-11","value":3},
                  {"date":"2026-12-13","value":4},{"date":"2026-12-10","value":float("nan")},
                  {"date":"2026-12-09","value":True},{"date":"2026-01-01","value":8}],"2026-12-11")
        self.assertEqual(a,[{"date":"2026-12-11","value":3}])
    def test_no_mixing(self):
        self.assertEqual(len(merge_history(m("B"),m("A","2026-12-10"))),1)
    def test_same_series_merge(self):
        self.assertEqual(len(merge_history(m(),m("A","2026-12-10",95))),2)
    def test_permission(self):
        self.assertEqual(merge_history(dict(m(),status="unconfigured"),m()),[])
    def test_gaps_and_period(self):
        rows=[{"date":"2026-12-01","value":100},{"date":"2026-12-11","value":110}]
        self.assertIsNone(trend_stats(rows,"USD",7)["change"])
        self.assertEqual(trend_stats(rows,"USD",30)["change"],10)
    def test_percentage_points(self):
        rows=[{"date":"2026-12-10","value":4.5},{"date":"2026-12-11","value":4.75}]
        self.assertEqual(trend_stats(rows,"%",30)["change"],.25)
    def test_negative_base(self):
        rows=[{"date":"2026-12-10","value":-5},{"date":"2026-12-11","value":10}]
        self.assertIsNone(trend_stats(rows,"USD",30)["change"])
    def test_outage_preserves(self):
        prior=m()
        prior["history"]=[{"date":"2026-12-10","value":90},{"date":"2026-12-11","value":100}]
        jobs={n:("error","Timeout") for n in u.NAMES}
        result=u.combine({"markets":[prior]},jobs,{},NOW)["markets"][-1]
        self.assertEqual(result["history"],prior["history"])
        self.assertEqual(result["status"],"error")
    def test_metric_observation_count(self):
        a=u.metric("금",[("2026-12-09",80),("2026-12-11",100)],"USD","A","https://example.org/A",NOW)
        self.assertEqual(len(a["history"]),2)
