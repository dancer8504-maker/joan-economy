import unittest
from datetime import datetime,timezone,timedelta
from scripts.stories import story_engine,canonical,disagreement
NOW=datetime(2026,12,12,12,tzinfo=timezone(timedelta(hours=9)))
def n(title,url,source="A",hour=1,status="ok"):
    return {"title":title,"url":url,"source":source,"owner":source,"language":"ko","publishedAt":(NOW-timedelta(hours=hour)).isoformat(),"status":status}
class TestStories(unittest.TestCase):
    def test_canonical(self):
        self.assertEqual(canonical("https://EXAMPLE.org/a?id=2&utm_source=x#h"),"https://example.org/a?id=2")
    def test_duplicate_url(self):
        a=n("한국은행 기준금리 동결 발표","https://a.org/1")
        b=dict(a,url=a["url"]+"?utm_source=feed")
        self.assertEqual(story_engine([a,b],[],NOW)[0]["articleCount"],1)
    def test_exact_two_publishers(self):
        title="한국은행 기준금리 동결 결정 발표"
        g=story_engine([n(title,"https://a.org/1"),n(title,"https://b.org/1","B")],[],NOW)
        self.assertEqual(len(g),1)
        self.assertEqual(g[0]["sourceCount"],2)
    def test_separate_topic(self):
        a=n("한국은행 기준금리 동결 결정 발표","https://a.org/1")
        b=n("한국은행 외환시장 환율 급변 전망","https://b.org/1")
        self.assertEqual(len(story_engine([a,b],[],NOW)),2)
    def test_separate_time(self):
        t="한국은행 기준금리 동결 결정 발표"
        self.assertEqual(len(story_engine([n(t,"https://a.org/1"),n(t,"https://a.org/2",hour=50)],[],NOW)),2)
    def test_stable_id_and_new(self):
        t="한국은행 기준금리 동결 결정 발표"
        a=n(t,"https://a.org/1")
        first=story_engine([a],[],NOW)
        second=story_engine([a,n(t,"https://b.org/1","B")],first,NOW)
        self.assertEqual(first[0]["id"],second[0]["id"])
        self.assertEqual(second[0]["newCount"],1)
    def test_difference(self):
        a=n("한국은행 기준금리 3.25% 인상","https://a.org/1")
        b=n("한국은행 기준금리 3.5% 인하","https://b.org/1")
        self.assertEqual(len(disagreement(a,b)),2)
    def test_old_and_future(self):
        t="한국은행 기준금리 동결 결정 발표"
        self.assertEqual(story_engine([n(t,"https://a.org/1",hour=200),n(t,"https://b.org/1",hour=-1)],[],NOW),[])
    def test_attention_not_confirmed(self):
        g=story_engine([n("긴급 금리 인하 검토","https://a.org/1")],[],NOW)[0]
        self.assertTrue(g["attention"])
        self.assertIn("미확인",g["method"])
    def test_previous_not_fresh(self):
        g=story_engine([n("긴급 금리 인하 검토","https://a.org/1",status="previous")],[],NOW)[0]
        self.assertFalse(g["attention"])
        self.assertEqual(g["sourceCount"],0)

    def test_topic_watch_not_event(self):
        from scripts.stories import topic_watch
        a=n("한국은행 기준금리 동결 결정","https://a.org/1")
        b=n("미 연준 금리 인하 가능성","https://b.org/2")
        c=n("한국은행 기준금리 발표","https://c.org/1",hour=25,status="previous")
        groups=topic_watch([a,b,c],NOW)
        self.assertEqual(len(groups),1)
        self.assertEqual(groups[0]["articleCount"],2)
        self.assertIn("서로 다른 사건",groups[0]["method"])

    def test_numeric_tokens(self):
        from scripts.stories import numeric_tokens
        self.assertEqual(numeric_tokens("환율 1,335.5"),numeric_tokens("환율 1335.5"))
        self.assertNotEqual(numeric_tokens("금리 3.25"),numeric_tokens("금리 325"))
    def test_multi_before_fresh_singletons(self):
        t="한국은행 기준금리 동결 결정 발표"
        rows=[n(t,"https://a.org/old",hour=30,status="previous"),n(t,"https://b.org/old","B",hour=31,status="previous")]
        rows += [n("서로 다른 기사 번호 "+str(i)+" 고유 제목","https://a.org/"+str(i)) for i in range(70)]
        groups=story_engine(rows,[],NOW)
        self.assertEqual(groups[0]["articleCount"],2)
        self.assertEqual(len(groups),60)
    def test_credentials_rejected(self):
        self.assertEqual(canonical("https://user:secret@example.org/a"),"")
