import unittest
from datetime import datetime,timezone,timedelta
from xml.etree import ElementTree as ET
from scripts.apt_pooled import pooled_groups,collect,validate,month_list
from scripts.property_market import REGIONS
NOW=datetime(2026,12,13,12,tzinfo=timezone(timedelta(hours=9)))
MONTHS=month_list(NOW)
def item(code,month,price,area="84",cancel=False):
    return ET.fromstring(f"<item><sggCd>{code}</sggCd><dealYear>{month[:4]}</dealYear><dealMonth>{month[4:]}</dealMonth><dealDay>1</dealDay><dealAmount>{price}</dealAmount><excluUseAr>{area}</excluUseAr><umdNm>송정동</umdNm><jibun>123</jibun><aptNm>가상단지</aptNm><buildYear>2020</buildYear><cdealType>{'O' if cancel else ''}</cdealType></item>")
def fetch(key,c,k,m,p):
    rows=[item(c,m,x) for x in (39000,41000)]
    return (f"<response><header><resultCode>000</resultCode></header><body><pageNo>1</pageNo><numOfRows>1000</numOfRows><totalCount>{len(rows)}</totalCount><items>".encode()+b"".join(ET.tostring(r) for r in rows)+b"</items></body></response>")
class Pooled(unittest.TestCase):
    def test_true_median_shortest_window(self):
        c="31200"; a,b=MONTHS[-2:]
        r=pooled_groups({a:[item(c,a,x) for x in [100,200]],b:[item(c,b,x) for x in [300,400,1000]]},MONTHS)
        self.assertEqual(len(r),1)
        self.assertEqual((r[0]["window"],r[0]["count"],r[0]["medianManwon"]),(3,5,300))
    def test_no_mix_cancel_missing(self):
        c="31200"; a,b=MONTHS[-2:]
        rows={a:[item(c,a,100) for _ in range(2)],b:[item(c,b,200),item(c,b,100,"85"),item(c,b,100,cancel=True),item(c,b,"invalid")]}
        self.assertEqual(pooled_groups(rows,MONTHS),[])
    def test_one_month_not_pooled(self):
        m=MONTHS[-1];self.assertEqual(pooled_groups({m:[item("31200",m,100) for _ in range(5)]},MONTHS),[])
    def test_six_and_twelve(self):
        c="31200"
        for age,window in [(4,6),(9,12)]:
            a,b=MONTHS[-age-1],MONTHS[-1]
            r=pooled_groups({a:[item(c,a,200)]*3,b:[item(c,b,400)]*2},MONTHS)
            self.assertEqual(r[0]["window"],window)
    def test_collection_cache_fail_closed(self):
        calls=[]
        def f(*args):calls.append(args[1:]);return fetch(*args)
        d=collect({},NOW,"key",f);validate(d,NOW)
        self.assertEqual(len(calls),60)
        self.assertTrue(all(r["groups"][0]["count"]==6 for r in d["regions"].values()))
        self.assertEqual(d,collect({"aptPooled":d},NOW+timedelta(hours=1),"key",lambda *a:self.fail("cache")))
        def fail(*a):raise OSError("secret")
        e=collect({"aptPooled":d},NOW+timedelta(days=7),"key",fail)
        self.assertTrue(all(r["status"]=="previous" for r in e["regions"].values()))
        self.assertNotIn("secret",str(e))
        self.assertEqual(e,collect({"aptPooled":e},NOW+timedelta(days=7,hours=1),"key",lambda *a:self.fail("retry")))
        no=collect({"aptPooled":d},NOW,"",lambda *a:self.fail("no key"))
        validate(no,NOW)
        self.assertTrue(all(not r["groups"] for r in no["regions"].values()))
    def test_validation(self):
        d=collect({},NOW,"key",fetch)
        d["regions"]["31200"]["groups"][0]["count"]=4
        with self.assertRaises(ValueError):validate(d,NOW)

    def test_invalid_cache_recovers(self):
        d=collect({},NOW,"key",fetch)
        d["regions"]=list(REGIONS)
        recovered=collect({"aptPooled":d},NOW,"key",fetch)
        validate(recovered,NOW)
        self.assertTrue(all(r["status"]=="ok" for r in recovered["regions"].values()))
