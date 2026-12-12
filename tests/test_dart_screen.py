import unittest
from datetime import datetime,date,timedelta,timezone
from scripts.dart_screen import target,extract,candidate,collect,validate,cohort,items,SourceError
NOW=datetime(2026,12,12,22,tzinfo=timezone(timedelta(hours=9)))
END=date(2026,9,30)
F={"corp":"00123456","code":"123456","name":"가상 기업","market":"코스닥","receipt":"20261114000123","filed":"2026-11-14"}
def fixture():
    rows=[]
    for sj,name,a,b in [("BS","부채총계",50,None),("BS","자본총계",100,None),("IS","매출액",120,100),("IS","영업이익",12,8),("IS","당기순이익",8,6)]:
        rows.append({"stock_code":F["code"],"fs_div":"CFS","rcept_no":F["receipt"],"bsns_year":"2026","reprt_code":"11014","currency":"KRW","sj_div":sj,"account_nm":name,"thstrm_dt":"2026.09.30","frmtrm_dt":"2025.09.30","thstrm_amount":str(a),"thstrm_add_amount":str(a),"frmtrm_add_amount":str(b)})
    return rows
class Dart(unittest.TestCase):
    def test_period(self):
        self.assertEqual(target(NOW.date())[:2],(END,"11014"))
        self.assertEqual(target(date(2027,1,1))[0],END)
    def test_no_key_or_permission(self):
        for key,allowed in (("",True),("key",False)):
            self.assertEqual(collect({},NOW,key,allowed,lambda *a:self.fail("network"))["status"],"unconfigured")
    def test_good(self):
        r=extract(fixture(),F,END,"11014")
        self.assertTrue(candidate(r));self.assertEqual(r["growth"],20);self.assertEqual(r["opGrowth"],50)
    def test_context(self):
        for key,val in [("currency","USD"),("frmtrm_dt","2025.12.31"),("rcept_no","20261114000124"),("thstrm_add_amount","")]:
            rows=fixture();rows[2][key]=val
            self.assertIsNone(extract(rows,F,END,"11014"))
    def test_duplicate_conflict(self):
        rows=fixture();rows.append(dict(rows[2],thstrm_add_amount="900"))
        self.assertIsNone(extract(rows,F,END,"11014"))
    def test_api_error(self):
        self.assertEqual(items({"status":"013"}),[])
        with self.assertRaises(SourceError):items({"status":"020"})
    def test_failure(self):
        def bad(*a):raise OSError("SECRET")
        d=collect({},NOW,"key",True,bad)
        self.assertEqual(d["status"],"error");self.assertEqual(d["rows"],[]);self.assertNotIn("SECRET",str(d))
    def test_validate(self):
        d=collect({},NOW,"",False);validate(d,NOW)
        d["rows"]=[F]
        with self.assertRaises(ValueError):validate(d,NOW)
    def test_receipt_scope_and_pagination(self):
        def get(endpoint,p):
            if p["corp_cls"]!="K" or not p["bgn_de"]<="20261114"<=p["end_de"]:return {"status":"013"}
            return {"status":"000","total_count":"1","total_page":"1","page_no":"1","list":[{"corp_code":F["corp"],"stock_code":F["code"],"corp_name":F["name"],"corp_cls":"K","rcept_no":F["receipt"],"rcept_dt":"20261114","report_nm":"분기보고서 (2026.09)","rm":""}]}
        self.assertEqual(cohort(get,END,"A003","분기보고서",NOW.date()),[F])

    def test_exact_account_aliases(self):
        rows=fixture()
        for x in rows:
            if x["account_nm"] in ("당기순이익","영업이익"):x["account_nm"]+="(손실)"
        self.assertTrue(candidate(extract(rows,F,END,"11014")))
        rows.append(dict(rows[-1],thstrm_add_amount="9"))
        self.assertIsNone(extract(rows,F,END,"11014"))
    def test_no_ambiguous_net_fallback(self):
        rows=fixture()
        rows[-1]["account_nm"]="지배기업 소유주지분 순이익"
        self.assertIsNone(extract(rows,F,END,"11014"))
    def test_quarantine_inconsistent_receipt(self):
        a={"corp_code":F["corp"],"stock_code":F["code"],"corp_name":F["name"],"corp_cls":"K","rcept_no":F["receipt"],"rcept_dt":"20261114","report_nm":"분기보고서 (2026.09)","rm":""}
        b=dict(a,corp_code="00987654",stock_code="654321",rcept_no="20261115000456")
        def get(endpoint,p):
            if p["corp_cls"]!="K" or not p["bgn_de"]<="20261114"<=p["end_de"]:return {"status":"013"}
            return {"status":"000","total_count":"2","total_page":"1","page_no":"1","list":[a,b]}
        self.assertEqual(cohort(get,END,"A003","분기보고서",NOW.date()),[F])

    def test_exact_threshold_not_rounded(self):
        r=extract(fixture(),F,END,"11014")
        r.update(sales=104999,priorSales=100000,growth=5.00,op=12000,priorOp=8000)
        self.assertFalse(candidate(r))
    def test_fast_path_and_due(self):
        from scripts.dart_screen import snapshot_for_update,scan_due
        self.assertEqual(snapshot_for_update({},NOW,False)["status"],"unconfigured")
        pending=snapshot_for_update({},NOW,True)
        self.assertEqual(pending["status"],"pending")
        validate(pending,NOW)
        self.assertTrue(scan_due({"dartScreen":pending},NOW))
        error=dict(pending,status="error",attemptDay=NOW.date().isoformat())
        self.assertEqual(snapshot_for_update({"dartScreen":error},NOW,True),error)
        self.assertFalse(scan_due({"dartScreen":error},NOW))
        self.assertTrue(scan_due({"dartScreen":error},NOW+timedelta(days=1)))
        self.assertEqual(snapshot_for_update({"dartScreen":error},NOW,False)["status"],"unconfigured")
    def test_market_coverage_gate(self):
        from scripts.dart_screen import screen
        from unittest.mock import patch
        firms=[dict(F,corp=f"{i:08d}",code=f"{i:06d}",market="코스피" if i<100 else "코스닥") for i in range(120)]
        def get(endpoint,p):
            return {"status":"000","list":[{"stock_code":f"{int(x):06d}"} for x in p["corp_code"].split(",")]}
        def parse(rows,filing,*args):
            return dict(filing,sales=120,priorSales=100,op=12,priorOp=8,net=8,debt=50,equity=100) if filing["market"]=="코스피" else None
        with patch("scripts.dart_screen.cohort",return_value=firms),patch("scripts.dart_screen.extract",side_effect=parse):
            with self.assertRaisesRegex(SourceError,"insufficient market coverage"):
                screen(get,END,"11014","A003","분기보고서",NOW.date(),batch_size=50,workers=2)
    def test_parallel_batches(self):
        from scripts.dart_screen import screen
        from unittest.mock import patch
        firms=[dict(F,corp=f"{i:08d}",code=f"{i:06d}",market="코스피" if i<60 else "코스닥") for i in range(120)]
        def get(endpoint,p):
            self.assertLessEqual(len(p["corp_code"].split(",")),50)
            return {"status":"000","list":[{"stock_code":f"{int(x):06d}"} for x in p["corp_code"].split(",")]}
        def parse(rows,filing,*args):
            return dict(filing,sales=120,priorSales=100,op=12,priorOp=8,net=8,debt=50,equity=100)
        with patch("scripts.dart_screen.cohort",return_value=firms),patch("scripts.dart_screen.extract",side_effect=parse):
            n,v,q,rows,coverage=screen(get,END,"11014","A003","분기보고서",NOW.date(),batch_size=50,workers=2)
            self.assertEqual((n,v,q,len(rows)),(120,120,120,120))
            self.assertEqual(coverage["코스닥"],{"filings":60,"evaluated":60,"qualified":60})

    def test_full_result_validation(self):
        r=extract(fixture(),F,END,"11014")
        d=collect({},NOW,"",False)
        d.update(status="ok",attemptDay=NOW.date().isoformat(),filings=120,evaluated=120,qualified=1,rows=[r],
                 marketCoverage={"코스피":{"filings":60,"evaluated":60,"qualified":0},"코스닥":{"filings":60,"evaluated":60,"qualified":1}})
        validate(d,NOW)
        with self.assertRaises(ValueError):validate(dict(d,rows=[]),NOW)
        with self.assertRaises(ValueError):validate(dict(d,marketCoverage={"코스피":{"filings":60,"evaluated":60,"qualified":1},"코스닥":{"filings":60,"evaluated":60,"qualified":0}}),NOW)
        with self.assertRaises(ValueError):validate(dict(d,version=1),NOW)
