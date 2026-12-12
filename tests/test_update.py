import unittest
from unittest.mock import patch
from datetime import datetime
from scripts import update as u

NOW=datetime(2026,12,12,12,tzinfo=u.KST)
class TestUpdate(unittest.TestCase):
    def test_fred(self):
        m=u.fred("원/달러",u.FRED["원/달러"],NOW,lambda _:b"observation_date,DEXKOUS\n2026-12-09,1400\n2026-12-10,1414\n2026-12-11,.\n")
        self.assertEqual(m["value"],1414)
        self.assertEqual(m["change"],"+1.00%")
        self.assertEqual(m["date"],"2026-12-10")
    @patch.dict(u.os.environ, {"JOAN_KRX_PERMISSION":"confirmed"})
    def test_korea(self):
        m=u.korea("코스피",NOW,lambda _:b'{"market_index":{"\xec\xbd\x94\xec\x8a\xa4\xed\x94\xbc":{"as_of":"20261211","close":3000,"change_pct":1.2}}}')
        self.assertEqual(m["value"],3000)
    def test_failure_preserves(self):
        old={"markets":[{"name":"WTI","value":70,"date":"2026-12-10"}],"stocks":[{"title":"keep"}]}
        jobs={n:("error","TimeoutError") for n in u.NAMES}
        result=u.combine(old,jobs,{},NOW)
        self.assertEqual(len(result["markets"]),12)
        self.assertEqual(next(m for m in result["markets"] if m["name"]=="WTI")["value"],70)
        self.assertEqual(result["stocks"],old["stocks"])
    def test_feed_failure_preserves(self):
        item={"source":"BBC 경제","title":"Oil prices rise","url":"https://bbc.co.uk/a","publishedAt":"2026-12-12T09:00:00+09:00"}
        jobs={n:("error","TimeoutError") for n in u.NAMES}
        r=u.combine({"news":[item]},jobs,{"BBC 경제":("error","TimeoutError")},NOW)
        self.assertEqual(r["news"][0]["status"],"previous")
    def test_feed_parser(self):
        raw=b'<rss><channel><item><title>Economic news</title><link>https://example.org/a</link><pubDate>Sat, 12 Dec 2026 01:00:00 GMT</pubDate></item></channel></rss>'
        result=u.read_feed("BBC 경제",u.FEEDS["BBC 경제"],NOW,lambda _:raw)
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]["language"],"other")
    def test_cross_source(self):
        a={"owner":"a","language":"ko","title":"한국은행 기준금리 3.25% 동결 결정"}
        b=dict(a,owner="b")
        self.assertTrue(u.related(a,b))
        self.assertFalse(u.related(a,dict(b,title="한국은행 기준금리 3.50% 동결 결정")))
        self.assertFalse(u.related(a,a))
    def test_independent_jobs(self):
        def fail(): raise TimeoutError()
        r=u.run_jobs({"bad":fail,"good":lambda:42})
        self.assertEqual(r["good"],("ok",42))
        self.assertEqual(r["bad"][0],"error")
    def test_older_rejected(self):
        old={"markets":[{"name":"금","value":70,"date":"2026-12-11"}]}
        jobs={n:("error","TimeoutError") for n in u.NAMES}
        jobs["금"]=("ok",{"name":"금","value":60,"date":"2026-12-10"})
        result=u.combine(old,jobs,{},NOW)
        self.assertEqual(result["markets"][-1]["value"],70)

    def test_missing_source_reference(self):
        jobs={n:("unconfigured","permission required") for n in u.NAMES}
        r=u.combine({},jobs,{},NOW)
        m=next(m for m in r["markets"] if m["name"]=="S&P 500")
        self.assertIsNone(m["value"])
        self.assertTrue(m["sourceUrl"].startswith("https://"))
    def test_fresh_news_before_cached_korean(self):
        k={"source":"연합뉴스 경제","title":"이전 한국어 기사","url":"https://yna.co.kr/a","publishedAt":"2026-12-10T09:00:00+09:00"}
        e={"source":"BBC 경제","title":"Fresh economic news","url":"https://bbc.co.uk/b","publishedAt":"2026-12-12T09:00:00+09:00"}
        jobs={n:("error","TimeoutError") for n in u.NAMES}
        r=u.combine({"news":[k]},jobs,{"BBC 경제":("ok",[e]),"연합뉴스 경제":("error","TimeoutError")},NOW)
        self.assertEqual(r["news"][0]["url"],e["url"])

    def test_ecb_cross(self):
        raw=b'<Envelope><Cube><Cube time="2026-12-11"><Cube currency="USD" rate="1.2"/><Cube currency="KRW" rate="1680"/></Cube></Cube></Envelope>'
        self.assertEqual(u.ecb_fx("원/달러",NOW,lambda _:raw)["value"],1400)
    def test_treasury(self):
        raw=b'<feed xmlns:m="urn:m" xmlns:d="urn:d"><m:properties><d:NEW_DATE>2026-12-11T00:00:00</d:NEW_DATE><d:BC_10YEAR>4.25</d:BC_10YEAR></m:properties></feed>'
        self.assertEqual(u.treasury(NOW,lambda _:raw)["value"],4.25)
    def test_eia_empty_day(self):
        raw=b'<table><tr><td>2026 Dec- 7 to Dec-11</td><td>70</td><td></td><td>72</td><td></td><td></td></tr></table>'
        m=u.eia_oil("WTI",NOW,lambda _:raw)
        self.assertEqual(m["date"],"2026-12-09")
        self.assertEqual(m["value"],72)
    def test_fallback(self):
        def fail(): raise TimeoutError()
        self.assertEqual(u.fallback(fail,lambda:{"date":"2026-12-11"},NOW)["date"],"2026-12-11")
    @patch.dict(u.os.environ, {"JOAN_KRX_PERMISSION":""})
    def test_korea_permission(self):
        with self.assertRaises(u.NotConfigured):
            u.korea("코스피",NOW,lambda _:b"not called")

    def test_recovery_from_empty_prior_date(self):
        jobs={n:("unconfigured","test") for n in u.NAMES}
        jobs["금"]=("ok",{"name":"금","value":100,"date":"2026-12-11","status":"ok"})
        r=u.combine({"markets":[{"name":"금","value":None,"date":None}]},jobs,{},NOW)
        self.assertEqual(r["markets"][-1]["value"],100)
    def test_revoked_license_clears_display(self):
        jobs={n:("unconfigured","test") for n in u.NAMES}
        r=u.combine({"markets":[{"name":"코스피","value":3000,"date":"2026-12-11"}]},jobs,{},NOW)
        self.assertIsNone(r["markets"][0]["value"])

    def test_dtd_utf16_rejected(self):
        raw='<?xml version="1.0" encoding="UTF-16"?><!DOCTYPE rss [<!ENTITY x "bad">]><rss><channel/></rss>'.encode("utf-16")
        with self.assertRaisesRegex(ValueError,"DOCTYPE"):
            u.read_feed("BBC 경제",u.FEEDS["BBC 경제"],NOW,lambda _:raw)
    def test_partial_feed(self):
        raw=b'<rss><channel><item><title>Bad</title></item><item><title>Good</title><link>https://example.org/a</link><pubDate>Sat, 12 Dec 2026 01:00:00 GMT</pubDate></item></channel></rss>'
        self.assertEqual(len(u.read_feed("BBC 경제",u.FEEDS["BBC 경제"],NOW,lambda _:raw)),1)
    def test_cross_source_thousands(self):
        a={"owner":"a","language":"ko","title":"원 달러 환율 1,335원 돌파 발표"}
        b=dict(a,owner="b",title="원 달러 환율 1335원 돌파 발표")
        self.assertTrue(u.related(a,b))
    def test_older_cache_label(self):
        item={"source":"BBC 경제","title":"Oil prices rise","url":"https://bbc.co.uk/a","publishedAt":"2026-12-10T09:00:00+09:00"}
        jobs={n:("error","TimeoutError") for n in u.NAMES}
        r=u.combine({"news":[item]},jobs,{"BBC 경제":("ok",[])},NOW)
        self.assertEqual(r["news"][0]["cacheReason"],"older")
if __name__=="__main__": unittest.main()
