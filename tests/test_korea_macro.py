import json,unittest
from datetime import datetime,timezone
from scripts import korea_macro as k
NOW=datetime(2026,12,12,tzinfo=timezone.utc)
CODE="NY.GDP.MKTP.KD.ZG"
def raw(rows,code=CODE,country="KOR"):
    return json.dumps([{"pages":1},[{"countryiso3code":country,"indicator":{"id":code},"date":str(y),"value":v} for y,v in rows]]).encode()
class Korea(unittest.TestCase):
    def test_annual(self):
        r=k.parse(raw([(2026,99),(2025,1.2),(2024,2.1)]),CODE,NOW)
        self.assertEqual((r["period"],r["value"],r["delta"]),("2025",1.2,-.9))
        self.assertEqual(r["frequency"],"annual")
    def test_gap(self):
        r=k.parse(raw([(2025,1),(2024,None),(2023,2)]),CODE,NOW)
        self.assertIsNone(r["delta"])
        self.assertEqual(len(r["history"]),2)
    def test_wrong_country(self):
        with self.assertRaises(ValueError):k.parse(raw([(2025,1)],country="PRK"),CODE,NOW)
    def test_wrong_series(self):
        with self.assertRaises(ValueError):k.parse(raw([(2025,1)],code="OTHER"),CODE,NOW)
    def test_conflict(self):
        with self.assertRaises(ValueError):k.parse(raw([(2025,1),(2025,2)]),CODE,NOW)
    def test_preserve(self):
        r=k.parse(raw([(2025,1)]),CODE,NOW)
        a=k.combine({}, {CODE:("ok",r)},NOW)
        b=k.combine(a,{},NOW)
        self.assertEqual(b["koreaIndicators"][0]["status"],"previous")
        self.assertEqual(b["koreaIndicators"][0]["value"],1)
    def test_recover(self):
        a=k.combine({}, {},NOW)
        r=k.parse(raw([(2025,1)]),CODE,NOW)
        self.assertEqual(k.combine(a,{CODE:("ok",r)},NOW)["koreaIndicators"][0]["status"],"ok")
