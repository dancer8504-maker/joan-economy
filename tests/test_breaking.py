import unittest
from datetime import datetime,timedelta
from scripts.breaking import collect, identify, KST
NOW=datetime(2026,12,12,14,tzinfo=KST)
def row(title,url="https://example.org/a",owner="Newsis",hours=0):
    return {"title":title,"url":url,"owner":owner,"publishedAt":(NOW-timedelta(hours=hours)).isoformat()}
class Breaking(unittest.TestCase):
    def test_decision_not_speculation(self):
        self.assertEqual(identify(row("한국은행 기준금리 동결 결정")),"금리")
        self.assertIsNone(identify(row("한국은행 기준금리 인하 가능성")))
        self.assertIsNone(identify(row("긴급 연예 뉴스")))
    def test_dedup_preserve(self):
        r=row("한국은행 기준금리 동결 결정")
        a=collect({},{"A":("ok",[r]),"B":("ok",[dict(r,url="https://example.org/b")])},NOW)
        self.assertEqual(len(a["items"]),1)
        b=collect(a,{"A":("error","Timeout")},NOW+timedelta(minutes=15))
        self.assertEqual(b["items"][0]["id"],a["items"][0]["id"])
        self.assertEqual(b["items"][0]["firstSeen"],a["items"][0]["firstSeen"])
        self.assertEqual(b["items"][0]["status"],"previous")
    def test_expiry(self):
        a=collect({},{"A":("ok",[row("국제 유가 급등",hours=23)])},NOW)
        self.assertEqual(collect(a,{"A":("error","Timeout")},NOW+timedelta(hours=2))["items"],[])
    def test_future(self):
        self.assertEqual(collect({},{"A":("ok",[row("국제 유가 급등",hours=-1)])},NOW)["items"],[])
    def test_official_label(self):
        a=collect({},{"Fed":("ok",[row("Federal Reserve issues FOMC statement",owner="Fed")])},NOW)
        self.assertEqual(a["items"][0]["level"],"공식기관 제목")
        self.assertIn("미검증",a["items"][0]["method"])
