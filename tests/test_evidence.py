import unittest
from datetime import datetime,timezone,timedelta
from scripts import evidence as e
NOW=datetime(2026,12,12,12,tzinfo=timezone(timedelta(hours=9)))
PATH="/newsevents/pressreleases/monetary20261209a.htm"
def raw(sentence):
    return ("<html><h1>Federal Reserve issues FOMC statement</h1><p>"+sentence+"</p></html>").encode()
class TestEvidence(unittest.TestCase):
    def test_fraction(self):
        r=e.parse_fomc(raw("The Committee decided to raise the target range for the federal funds rate by 1/4 percentage point to 4 to 4-1/4 percent."),PATH)
        self.assertEqual((r["lower"],r["upper"],r["action"]),(4,4.25,"인상"))
    def test_maintain(self):
        r=e.parse_fomc(raw("The Committee decided to maintain the target range for the federal funds rate at 4 to 4.25 percent."),PATH)
        self.assertEqual(r["action"],"동결")
    def test_missing(self):
        with self.assertRaises(ValueError):e.parse_fomc(raw("The Committee expects inflation to rise."),PATH)
    def test_bad_range(self):
        with self.assertRaises(ValueError):e.parse_fomc(raw("The Committee decided to maintain the target range for the federal funds rate at 9 to 4 percent."),PATH)
    def test_fetch_discovery(self):
        def get(url):
            if url.endswith("press-fomc.htm"):return ('<a href="'+PATH+'">FOMC</a><a href="https://evil.test'+PATH+'">evil</a>').encode()
            self.assertEqual(url,e.FED+PATH)
            return raw("The Committee decided to maintain the target range for the federal funds rate at 4 to 4.25 percent.")
        self.assertEqual(len(e.fetch_fomc(NOW,get)),1)
    def test_previous(self):
        old={"primaryEvidence":[{"date":"2026-12-09"}],"evidenceHealth":{"lastSuccess":NOW.isoformat()}}
        self.assertEqual(e.combine_evidence(old,("error","Timeout"),NOW)["primaryEvidence"][0]["status"],"previous")
    def test_classification(self):
        n={"title":"금리 인하 가능성","context":{"topic":"금리·통화정책"}}
        e.classify([n],[])
        self.assertIn("전망",n["headlineType"])
        self.assertIn("검증한 것은 아님",n["evidenceNotice"])
