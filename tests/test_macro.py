import json
import unittest
from datetime import datetime,timezone,timedelta
from scripts import macro as m
NOW=datetime(2026,12,12,14,tzinfo=timezone(timedelta(hours=9)))
def raw(code,rows):
    return json.dumps({"status":"REQUEST_SUCCEEDED","Results":{"series":[{"seriesID":code,"data":[{"year":p[:4],"period":"M"+p[5:],"value":str(v),"footnotes":[{}]} for p,v in rows]}]}}).encode()
class Macro(unittest.TestCase):
    def test_cpi(self):
        c="CUUR0000SA0"
        r=m.parse_series(raw(c,[("2026-11",330),("2025-11",320),("2026-10",328),("2025-10",320)]),c,NOW)
        self.assertEqual((r["value"],r["previousValue"]),(3.12,2.5))
    def test_payroll_exact_previous(self):
        c="CES0000000001"
        r=m.parse_series(raw(c,[("2026-11",160020),("2026-10",160000),("2026-09",159990)]),c,NOW)
        self.assertEqual((r["value"],r["previousValue"]),(20,10))
    def test_gap(self):
        c="CES0000000001"
        with self.assertRaises(ValueError):m.parse_series(raw(c,[("2026-11",160020),("2026-09",159990)]),c,NOW)
    def test_future_and_annual(self):
        c="LNS14000000"
        r=m.parse_series(raw(c,[("2027-01",5),("2026-12",5),("2026-13",9),("2026-11",4)]),c,NOW)
        self.assertEqual(r["period"],"2026-11")
    def test_wrong_series(self):
        with self.assertRaises(ValueError):m.parse_series(raw("LNS14000000",[("2026-11",4)]),"CUUR0000SA0",NOW)
    def test_failure_and_old(self):
        c="LNS14000000";a=m.parse_series(raw(c,[("2026-11",4)]),c,NOW)
        old=m.combine_macro({}, {c:("ok",a)},NOW)
        b=m.combine_macro(old,{c:("error","Timeout")},NOW)
        self.assertEqual(b["macroIndicators"][1]["value"],4)
        self.assertEqual(b["macroIndicators"][1]["status"],"previous")
        older=dict(a,period="2026-10")
        self.assertEqual(m.combine_macro(old,{c:("ok",older)},NOW)["macroIndicators"][1]["period"],"2026-11")
    def test_invalid_rate(self):
        c="LNS14000000"
        with self.assertRaises(ValueError):m.parse_series(raw(c,[("2026-11",101)]),c,NOW)

    def test_recover_unavailable(self):
        c="LNS14000000"
        old=m.combine_macro({}, {},NOW)
        r=m.parse_series(raw(c,[("2026-11",4),("2026-10",4.1)]),c,NOW)
        new=m.combine_macro(old,{c:("ok",r)},NOW)["macroIndicators"][1]
        self.assertEqual(new["delta"],-.1)
        self.assertIsNone(new["expectedValue"])
        self.assertEqual(len(new["history"]),2)
    def test_disinflation_not_deflation(self):
        row={"period":"2026-11","previousPeriod":"2026-10","value":2.0,"previousValue":3.0,"status":"ok"}
        r=m.add_comparison("CUUR0000SA0",row)
        self.assertEqual(r["delta"],-1)
        self.assertIn("하락했다는 뜻은 아닙니다",r["interpretation"])
    def test_no_nonadjacent_comparison(self):
        r=m.add_comparison("LNS14000000",{"period":"2026-11","previousPeriod":"2026-09","value":4,"previousValue":5})
        self.assertIsNone(r["delta"])
    def test_revision_same_period(self):
        c="CES0000000001"
        r=m.parse_series(raw(c,[("2026-11",160020),("2026-10",160000),("2026-09",159990)]),c,NOW)
        n=m.add_comparison(c,r,{"period":"2026-10","value":8})
        self.assertEqual(n["revision"]["delta"],2)
        self.assertEqual(n["revision"]["period"],"2026-10")
        self.assertEqual(n["delta"],10)
    def test_no_revision_when_same(self):
        c="LNS14000000"
        r=m.parse_series(raw(c,[("2026-11",4),("2026-10",4.1)]),c,NOW)
        self.assertIsNone(m.add_comparison(c,r,{"period":"2026-10","value":4.1})["revision"])
    def test_history_gap(self):
        c="LNS14000000"
        r=m.parse_series(raw(c,[("2026-11",4),("2026-09",4.1)]),c,NOW)
        self.assertEqual([x["period"] for x in r["history"]],["2026-09","2026-11"])
        self.assertIsNone(r["previousValue"])
