import unittest
from datetime import datetime,timezone
from scripts.dart_cashflow import collect,validate,due
NOW=datetime(2026,12,13,tzinfo=timezone.utc)
FIRM={"code":"000250","corp":"00128546","receipt":"20261113001330","basis":"CFS"}
SCREEN={"status":"ok","period":"2026-09-30","reportCode":"11014","attemptDay":"2026-12-12","rows":[FIRM]}
def row(account,amount,section="CF",**kw):
    return {"corp_code":FIRM["corp"],"rcept_no":FIRM["receipt"],"reprt_code":"11014","bsns_year":"2026","currency":"KRW","sj_div":section,"account_id":"ifrs-full_"+account,"thstrm_amount":str(amount),**kw}
def api(rows):
    return lambda e,p:{"status":"000","list":rows}
class Cashflow(unittest.TestCase):
    def test_valid_cashflow(self):
        rows=[row("CashFlowsFromUsedInOperatingActivities",-12),row("CurrentAssets",200,"BS"),row("CurrentLiabilities",100,"BS")]
        d=collect(SCREEN,NOW,"key",True,api(rows),workers=1)
        self.assertEqual(d["status"],"ok");self.assertEqual(d["rows"][0]["ocf"],-12)
        self.assertEqual(d["rows"][0]["currentAssets"],200)
        self.assertIsNone(d["rows"][0]["ppe"])
        validate(d,SCREEN,NOW)
        self.assertFalse(due({"dartCashflow":d},SCREEN,NOW))
    def test_receipt(self):
        d=collect(SCREEN,NOW,"key",True,api([row("CashFlowsFromUsedInOperatingActivities",10,rcept_no="20261114001330")]),workers=1)
        self.assertEqual(d["rows"][0]["status"],"error")
    def test_no_false_zero(self):
        d=collect(SCREEN,NOW,"key",True,api([row("CurrentAssets",200,"BS")]),workers=1)
        self.assertIsNone(d["rows"][0]["ocf"])
        self.assertEqual(d["rows"][0]["status"],"missing")
    def test_conflicting_amount(self):
        d=collect(SCREEN,NOW,"key",True,api([row("CashFlowsFromUsedInOperatingActivities",10,thstrm_add_amount="20")]),workers=1)
        self.assertIsNone(d["rows"][0]["ocf"])
    def test_permission(self):
        d=collect(SCREEN,NOW,"key",False,lambda *_:self.fail("network"),workers=1)
        self.assertEqual(d["status"],"unconfigured")

    def test_standard_capex_aliases_and_migration(self):
        rows=[row("CashFlowsFromUsedInOperatingActivities",100),row("PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities",-40),row("PurchaseOfPropertyPlantAndEquipment",40),row("PurchaseOfIntangibleAssetsClassifiedAsInvestingActivities",10)]
        d=collect(SCREEN,NOW,"key",True,api(rows),workers=1)
        self.assertEqual(d["rows"][0]["ppe"],40)
        self.assertEqual(d["rows"][0]["intangibles"],10)
        self.assertTrue(due({"dartCashflow":dict(d,methodRevision=1)},SCREEN,NOW))
        self.assertFalse(due({"dartCashflow":d},SCREEN,NOW))
    def test_alias_conflict_and_no_inferred_zero(self):
        rows=[row("CashFlowsFromUsedInOperatingActivities",100),row("PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities",40),row("PurchaseOfPropertyPlantAndEquipment",50)]
        d=collect(SCREEN,NOW,"key",True,api(rows),workers=1)
        self.assertIsNone(d["rows"][0]["ppe"])
        self.assertIsNone(d["rows"][0]["intangibles"])
