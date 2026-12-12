import unittest
from scripts.learning import catalog,enrich,validate_learning
class Learning(unittest.TestCase):
    def test_catalog(self):
        rows=catalog()
        self.assertEqual(len(rows),186)
        self.assertEqual(sum(r["core"] for r in rows),96)
        self.assertEqual(len({r["id"] for r in rows}),186)
        self.assertEqual(len({r["topic"] for r in rows}),8)
        self.assertTrue(all(r["example"] and r["definition"] for r in rows))
    def test_links(self):
        d={"news":[{"title":"미국 FOMC 기준금리","context":{"topic":"금리·통화정책"}}]}
        enrich(d);validate_learning(d)
        terms={r["id"]:r["term"] for r in d["glossary"]}
        self.assertIn("FOMC",[terms[i] for i in d["news"][0]["learningTerms"]])
        self.assertEqual(len(d["news"][0]["learningTerms"]),3)
    def test_unknown(self):
        d={"news":[{"title":"기타 소식","context":{"topic":"기타 경제"}}]}
        enrich(d);self.assertEqual(d["news"][0]["learningTerms"],[])
    def test_corrupt(self):
        d={"news":[{"title":"금리","context":{"topic":"금리·통화정책"}}]}
        enrich(d);d["news"][0]["learningTerms"]=["bad"]
        with self.assertRaises(ValueError):validate_learning(d)
