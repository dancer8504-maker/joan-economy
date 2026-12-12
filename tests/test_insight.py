import unittest
from copy import deepcopy
from scripts.insight import analyze,validate_insights
def data(topic="환율·외환"):
    return {"news":[{"title":"환율 전망","context":{"topic":topic}}],
            "markets":[{"name":"원/달러","value":1300,"date":"2026-12-11","status":"ok","source":"ECB","sourceUrl":"https://example.org/rate","unit":"KRW/USD","kind":"교차 계산"},
                       {"name":"달러/엔","value":155,"date":"2026-12-11","status":"error","source":"ECB","sourceUrl":"https://example.org/rate","unit":"JPY/USD"}]}
class Insight(unittest.TestCase):
    def test_exact_reference(self):
        d=data();analyze(d);validate_insights(d)
        a=d["news"][0]["insight"]
        self.assertEqual(len(a["observations"]),1)
        self.assertEqual(a["observations"][0]["value"],1300)
        self.assertIn("경우",a["condition"])
        self.assertIn("미검증",a["method"])
    def test_mismatch_rejected(self):
        d=data();analyze(d);d["news"][0]["insight"]["observations"][0]["value"]=999
        with self.assertRaises(ValueError):validate_insights(d)
    def test_unconfigured_and_credential_urls(self):
        d=data();d["markets"][0]["sourceUrl"]="https://user:pass@example.org/"
        analyze(d);self.assertEqual(d["news"][0]["insight"]["observations"],[])
    def test_unknown_topic(self):
        d=data("기타 경제");analyze(d)
        self.assertNotIn("chain",d["news"][0]["insight"])
        validate_insights(d)
    def test_annual_period_and_source(self):
        d=data("무역·통상");d["koreaIndicators"]=[{"code":"NE.EXP.GNFS.ZS","name":"GDP 대비 수출 비중","period":"2025","value":45.76,"status":"ok","source":"WDI","url":"https://example.org/wdi","unit":"%"}]
        analyze(d);r=d["news"][0]["insight"]["observations"][0]
        self.assertEqual((r["frequency"],r["period"]),("연간","2025"))
    def test_no_headline_claim(self):
        d=data();d["news"][0]["title"]="환율 9999원 폭등했다"
        analyze(d);a=d["news"][0]["insight"]
        self.assertNotIn("9999",str(a))
        self.assertIn("사실검증이 아닙니다",a["relatedNotice"])
    def test_no_template_mutation(self):
        d=data();analyze(d);d["news"][0]["insight"]["condition"]="확정 사실"
        with self.assertRaises(ValueError):validate_insights(d)
