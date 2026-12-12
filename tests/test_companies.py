import unittest
from scripts.companies import catalog, company_links, RULES
class TestCompanies(unittest.TestCase):
    def test_unique_valid_codes(self):
        c=catalog()
        self.assertEqual(len(c),7)
        self.assertEqual(len({x["code"] for x in c}),7)
        self.assertTrue(all(x["code"].isdigit() and len(x["code"])==6 for x in c))
    def test_official_links(self):
        for c in catalog():
            self.assertTrue(c["dartUrl"].startswith("https://dart.fss.or.kr/"))
            self.assertIn(c["code"],c["dartUrl"])
            self.assertTrue(c["evidenceUrl"].startswith("https://"))
    def test_rules_known(self):
        codes={c["code"] for c in catalog()}
        self.assertTrue(all(set(r)<=codes for r in RULES.values()))
    def test_conditional_and_not_prediction(self):
        n={"title":"유가 하락","url":"https://example.org/a","status":"ok","context":{"topic":"에너지·원자재"}}
        x=company_links([n])
        self.assertEqual({r["code"] for r in x},{"003490","010950","005490"})
        self.assertTrue(all(r["positiveIf"] and r["negativeIf"] and "확정된 것은 아님" in r["method"] for r in x))
    def test_old_news_not_linked(self):
        self.assertEqual(company_links([{"status":"previous","context":{"topic":"환율·외환"}}]),[])
    def test_unknown_topic(self):
        self.assertEqual(company_links([{"status":"ok","context":{"topic":"기타 경제"}}]),[])
