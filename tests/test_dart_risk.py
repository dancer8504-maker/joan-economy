import unittest
from datetime import datetime,timezone,timedelta
from scripts.dart_risk import collect,validate
NOW=datetime(2026,12,13,tzinfo=timezone.utc)
SCREEN={"status":"ok","period":"2026-09-30","attemptDay":"2026-12-12","rows":[{"code":"000250","corp":"00128546","market":"코스닥"}]}
ROW={"corp_cls":"K","corp_code":"00128546","stock_code":"000250","rcept_no":"20261211000001","rcept_dt":"20261211","report_nm":"주요사항보고서(유상증자결정)","rm":""}
def get(endpoint,p):
    if p["corp_cls"]=="K" and p["pblntf_ty"]=="B":
        return {"status":"000","page_no":1,"total_count":1,"total_page":1,"list":[ROW]}
    return {"status":"013"}
class RiskTest(unittest.TestCase):
    def test_real_scope_fixture(self):
        d=collect(SCREEN,{},NOW,"key",True,get)
        self.assertEqual(d["status"],"ok")
        self.assertEqual(d["events"][0]["flags"],["자금조달·희석 확인"])
        validate(d)
    def test_permission(self):
        self.assertEqual(collect(SCREEN,{},NOW,"key",False,get)["events"],[])
    def test_partial_fails_closed(self):
        def fail(e,p):
            if p["pblntf_ty"]=="I":raise OSError()
            return get(e,p)
        d=collect(SCREEN,{},NOW,"key",True,fail)
        self.assertEqual((d["status"],d["events"]),("error",[]))
    def test_reuse(self):
        d=collect(SCREEN,{},NOW,"key",True,get)
        self.assertEqual(collect(SCREEN,d,NOW,"key",True,lambda *_:self.fail("unexpected call")),d)
    def test_identity(self):
        def wrong(e,p):
            d=get(e,p)
            if d["status"]=="000":d["list"]=[dict(ROW,rcept_no="20261210000001")]
            return d
        self.assertEqual(collect(SCREEN,{},NOW,"key",True,wrong)["status"],"error")

    def test_stale_cache_refresh(self):
        old=collect(SCREEN,{},NOW,"key",True,get)
        later=NOW+timedelta(hours=4)
        new=collect(SCREEN,old,later,"key",True,lambda *_:{"status":"013"})
        self.assertEqual(new["checkedAt"],later.isoformat())
        self.assertEqual(new["events"],[])
