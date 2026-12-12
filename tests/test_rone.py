import unittest
from datetime import datetime,timezone,timedelta
from scripts.rone import parse,collect,validate,SPECS
NOW=datetime(2026,12,12,22,tzinfo=timezone(timedelta(hours=9)))
HTML="""<main>
<h3>전국주택가격동향조사 2026년 10월</h3><div>매매가격지수 변동률 (%)</div><p>아파트 0.33</p>
<h3>공동주택실거래가격지수 2026년 9월</h3><p>매매가격지수 변동률 (%) 아파트 0.52</p>
<h3>오피스텔가격동향조사 2026년 10월</h3><p>매매가격지수 변동률 (%) 오피스텔(규모: 전체) -0.14</p>
<h3>부동산거래현황 2026년 10월</h3><p>아파트 매매거래호수 (호수) 41,965</p>
<h3>전국주택가격동향조사 2026년 10월</h3><p>전세가격지수 변동률 (%) 아파트 0.43</p>
<h3>전국지가변동률조사 2026년 10월</h3><p>지가변동률 (%) 0.220</p>
<h3>상업용부동산 임대동향조사 2026년 3분기</h3><p>임대가격지수 변동률 (%) 중대형상가 0.01</p>
<h3>부동산거래현황 2026년 10월</h3><p>토지 매매거래 (필지수) 89,385</p>
</main>"""
class Rone(unittest.TestCase):
    def test_all(self):
        rows=parse(HTML.encode(),NOW)
        self.assertEqual(set(rows),set(SPECS));self.assertEqual(rows["apt_sales"]["value"],41965)
        self.assertEqual(rows["land_sales"]["value"],89385);self.assertEqual(rows["shop_rent"]["period"],"2026-Q3")
    def test_wrong_period(self):
        self.assertNotIn("apt_sale_index",parse(HTML.replace("2026년 10월","2027년 1월").encode(),NOW))
    def test_conflicting(self):
        self.assertNotIn("apt_sale_index",parse((HTML+"<p>전국주택가격동향조사 2026년 10월 매매가격지수 변동률 (%) 아파트 1.22</p>").encode(),NOW))
    def test_script_excluded(self):
        self.assertEqual(parse(("<script>"+HTML+"</script>").encode(),NOW),{})
    def test_previous(self):
        d=collect({},NOW,lambda:HTML.encode())
        new=collect({"rone":d},NOW+timedelta(days=1),lambda:b"<h1>Error</h1>")
        self.assertTrue(all(r["status"]=="previous" for r in new["rows"]))
        self.assertEqual(new["rows"][0]["value"],d["rows"][0]["value"])
    def test_same_day(self):
        d=collect({},NOW,lambda:HTML.encode())
        self.assertEqual(collect({"rone":d},NOW+timedelta(minutes=5),lambda:self.fail("no additional fetch")),d)
    def test_no_values(self):
        d=collect({},NOW,lambda:b"<h1>Error</h1>")
        self.assertTrue(all(r["status"]=="error" and r["value"] is None for r in d["rows"]))
    def test_older_response(self):
        d=collect({},NOW,lambda:HTML.encode())
        new=collect({"rone":d},NOW+timedelta(days=1),lambda:HTML.replace("2026년 10월","2026년 8월").encode())
        self.assertEqual(new["rows"][0]["status"],"previous")
