import unittest
from datetime import datetime,timedelta,timezone
from scripts.search_index import build,regions,validate_index
NOW=datetime(2026,12,12,15,tzinfo=timezone(timedelta(hours=9)))
def n(title,url="https://example.org/a",hours=1,status="ok"):
    return {"title":title,"url":url,"publishedAt":(NOW-timedelta(hours=hours)).isoformat(),"status":status}
class SearchIndex(unittest.TestCase):
    def test_region_mentions(self):
        self.assertEqual(regions("한국과 미국 기준금리"),["한국","미국"])
        self.assertEqual(regions("국제 유가 하락"),["미분류"])
    def test_url_dedup(self):
        a=build({"A":[n("한국 금리",status="previous")],"B":[n("한국 금리","https://example.org/a?utm_source=b")]},NOW)
        self.assertEqual(len(a),1)
        self.assertEqual(a[0]["source"],"B")
    def test_invalid_old_future(self):
        a=build({"A":[n("유가","https://user:pass@example.org/x"),n("과거",hours=169),n("미래",hours=-1)]},NOW)
        self.assertEqual(a,[])
    def test_reference(self):
        d={"newsBySource":{"A":[n("한국 기준금리 동결")]}}
        d["searchIndex"]=build(d["newsBySource"],NOW)
        validate_index(d,NOW)
        d["searchIndex"][0]["title"]="다른 제목"
        with self.assertRaises(ValueError):validate_index(d,NOW)
    def test_limit(self):
        rows=[n("뉴스 "+str(i),"https://example.org/"+str(i)) for i in range(1210)]
        self.assertEqual(len(build({"A":rows},NOW)),1200)
