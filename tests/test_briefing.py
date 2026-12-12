import unittest
from scripts.briefing import context,select,glossary

def n(title,status="ok",lang="ko",date="2026-12-12T09:00:00+09:00"):
    return {"title":title,"status":status,"language":lang,"publishedAt":date}
class TestBriefing(unittest.TestCase):
    def test_topic(self):
        self.assertEqual(context(n("한국은행 기준금리 동결"))["topic"],"금리·통화정책")
    def test_preserves_original_headline(self):
        item=n("Oil prices fall",lang="other")
        self.assertEqual(select([item])[0]["title"],item["title"])
        self.assertIn("아님",select([item])[0]["context"]["method"])
    def test_prior_never_beats_fresh(self):
        a=n("한국은행 기준금리 인하","previous")
        b=n("경제 관련 일반 기사")
        self.assertEqual(select([a,b],1)[0]["title"],b["title"])
    def test_topic_priority(self):
        a=n("일반 경제 기사")
        b=n("수출 규제 논의")
        self.assertEqual(select([a,b],1)[0]["title"],b["title"])
    def test_diversity(self):
        a=n("기준금리 동결 발표")
        b=n("기준금리 인하 전망")
        c=n("국제 유가 하락")
        result=select([a,b,c],2)
        self.assertEqual(len({x["context"]["topic"] for x in result}),2)
    def test_glossary(self):
        self.assertGreaterEqual(len(glossary()),8)
    def test_empty(self):
        self.assertEqual(select([]),[])
