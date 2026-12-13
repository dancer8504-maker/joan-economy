import unittest
from datetime import datetime,timezone,timedelta
from scripts.quality import validate, diagnostics
from scripts.update import NAMES
NOW=datetime(2026,12,12,12,tzinfo=timezone(timedelta(hours=9)))
def sample():
    return {"version":"1.0","markets":[{"name":n,"status":"unconfigured","value":None,"history":[]} for n in NAMES],"news":[],"companyCatalog":[{}]*7,"evidenceHealth":{"status":"error"}}
class TestQuality(unittest.TestCase):
    def test_valid_partial(self):validate(sample(),NOW)
    def test_unlicensed(self):
        d=sample();d["markets"][0]["value"]=1
        with self.assertRaises(ValueError):validate(d,NOW)
    def test_wrong_count(self):
        d=sample();d["markets"].pop()
        with self.assertRaises(ValueError):validate(d,NOW)
    def test_history_mismatch(self):
        d=sample();d["markets"][0].update(status="ok",value=3,date="2026-12-11",history=[{"date":"2026-12-11","value":2}])
        with self.assertRaises(ValueError):validate(d,NOW)
    def test_recovery(self):
        a=sample();old={"systemHealth":diagnostics(a,{},NOW)}
        self.assertEqual(old["systemHealth"]["sources"]["공식 원문 · FOMC"]["consecutiveFailures"],1)
        a["evidenceHealth"]["status"]="ok"
        self.assertTrue(diagnostics(a,old,NOW)["sources"]["공식 원문 · FOMC"]["recovered"])

    def test_research_and_property_visible(self):
        d=sample()
        d["dartScreen"]={"status":"ok"}
        d["dartCashflow"]={"status":"pending"}
        d["dartRisk"]={"status":"partial"}
        d["propertyMarket"]={"rows":[{"kind":k,"status":"unconfigured"} for k in ("apt","land","industrial")]}
        d["rone"]={"rows":[{"name":"매매가격","status":"previous"}]}
        h=diagnostics(d,{},NOW)
        self.assertEqual(h["unconfigured"],15)
        self.assertEqual(h["pending"],1)
        self.assertEqual(h["degraded"],3)
        self.assertEqual(h["sources"]["지역 부동산 · 토지"]["status"],"unconfigured")
        self.assertEqual(h["sources"]["DART · 영업현금흐름"]["consecutiveFailures"],0)
