import unittest
from datetime import datetime,date,timedelta,timezone
from scripts.property_market import months,collect,query,validate,normalized_key
NOW=datetime(2026,12,12,12,tzinfo=timezone(timedelta(hours=9)))
def xml(code,month,kind="apt",n=6,cancel=False):
    rows=[]
    for i in range(n):
        rows.append(f"<item><sggCd>{code}</sggCd><dealYear>{month[:4]}</dealYear><dealMonth>{month[4:]}</dealMonth><dealDay>{i+1}</dealDay><dealAmount>40,000</dealAmount><excluUseAr>80</excluUseAr><cdealType>{'O' if cancel and i==0 else ''}</cdealType></item>")
    return f"<response><header><resultCode>000</resultCode></header><body><pageNo>1</pageNo><numOfRows>1000</numOfRows><totalCount>{n}</totalCount><items>{''.join(rows)}</items></body></response>".encode()
class Property(unittest.TestCase):
    def test_months(self):
        self.assertEqual(months(NOW.date()),["202609","202610"])
        self.assertEqual(months(date(2027,1,1)),["202610","202611"])
    def test_no_key(self):
        d=collect({},NOW,"",lambda *a:self.fail("network"))
        self.assertEqual(len(d["rows"]),30)
        self.assertTrue(all(r["status"]=="unconfigured" and r["reportedCount"] is None for r in d["rows"]))
    def test_sample(self):
        r=query("key","31200","apt","202610",lambda k,c,t,m,p:xml(c,m,cancel=True))
        self.assertEqual(r["reportedCount"],5)
        self.assertEqual(r["cancelledCount"],1)
        self.assertEqual(r["medianManwonM2"],500)
    def test_small_sample(self):
        self.assertIsNone(query("key","31200","apt","202610",lambda k,c,t,m,p:xml(c,m,n=4))["medianManwonM2"])
    def test_land_industrial_amounts(self):
        for kind in ("land","industrial"):
            r=query("key","31200",kind,"202610",lambda k,c,t,m,p:xml(c,m,cancel=True))
            self.assertIsNone(r["medianManwonM2"])
            self.assertEqual(r["medianDealManwon"],40000)
            self.assertEqual(r["amountSampleCount"],5)
    def test_amount_missing_and_small_sample(self):
        for kind in ("apt","land","industrial"):
            r=query("key","31200",kind,"202610",lambda k,c,t,m,p:xml(c,m).replace(b"40,000",b"invalid",1))
            self.assertEqual(r["invalidAmountCount"],1)
            self.assertIsNone(r["medianDealManwon"])
            self.assertIsNone(query("key","31200",kind,"202610",lambda k,c,t,m,p:xml(c,m,n=4))["medianDealManwon"])
    def test_incomplete_or_wrong_region(self):
        for raw in (xml("31200","202610").replace(b"<totalCount>6",b"<totalCount>7"),xml("31110","202610")):
            with self.assertRaises(ValueError):query("key","31200","apt","202610",lambda *a:raw)
    def test_empty(self):
        r=query("key","31200","apt","202610",lambda k,c,t,m,p:xml(c,m,n=0))
        self.assertEqual(r["reportedCount"],0)
        self.assertIsNone(r["medianManwonM2"])
    def test_cache_and_previous(self):
        a=collect({},NOW,"key",lambda k,c,t,m,p:xml(c,m))
        self.assertTrue(all(r["status"]=="ok" for r in a["rows"]))
        self.assertEqual(a,collect({"propertyMarket":a},NOW+timedelta(hours=1),"key",lambda *a:self.fail("cache")))
        def fail(*a):raise OSError("secret URL not published")
        b=collect({"propertyMarket":a},NOW+timedelta(days=1),"key",fail)
        self.assertTrue(all(r["status"]=="previous" for r in b["rows"]))
        self.assertNotIn("secret",str(b))
    def test_validation(self):
        a=collect({},NOW,"")
        a["rows"][0]["reportedCount"]=0
        with self.assertRaises(ValueError):validate(a,NOW)

    def test_safe_api_error_categories(self):
        def denied(*a):
            return b"<OpenAPI_ServiceResponse><cmmMsgHeader><returnReasonCode>30</returnReasonCode><returnAuthMsg>secret response</returnAuthMsg></cmmMsgHeader></OpenAPI_ServiceResponse>"
        d=collect({},NOW,"key",denied)
        self.assertTrue(all(r["status"]=="error" and r["errorCategory"]=="authorization" for r in d["rows"]))
        self.assertNotIn("secret response",str(d))
    def test_http_error_does_not_publish_url(self):
        from urllib.error import HTTPError
        def denied(*a):raise HTTPError("https://example.com/?serviceKey=secret",403,"denied",{},None)
        d=collect({},NOW,"key",denied)
        self.assertTrue(all(r["errorCategory"]=="authorization" for r in d["rows"]))
        self.assertNotIn("serviceKey=secret",str(d))

    def test_key_formats(self):
        self.assertEqual(normalized_key(" AbC+/= "), "AbC+/=")
        self.assertEqual(normalized_key("AbC%2B%2F%3D"), "AbC+/=")
        with self.assertRaises(ValueError):normalized_key("AbC%252B")
        with self.assertRaises(ValueError):normalized_key("serviceKey=abc&other=x")
    def test_retry_failed_slots_only(self):
        calls=[]
        def first(k,c,t,m,p):
            if t=="land":raise OSError()
            return xml(c,m)
        a=collect({},NOW,"key",first)
        self.assertEqual(sum(r["status"]=="ok" for r in a["rows"]),20)
        def success(k,c,t,m,p):
            calls.append(t)
            return xml(c,m)
        b=collect({"propertyMarket":a},NOW+timedelta(hours=1),"key",success)
        self.assertEqual(a,b);self.assertEqual(calls,[])
        c=collect({"propertyMarket":b},NOW+timedelta(hours=3),"key",success)
        self.assertEqual(calls,["land"]*10)
        self.assertTrue(all(r["status"]=="ok" for r in c["rows"]))

    def test_manual_retry_and_safe_reason(self):
        def denied(*a):
            return b"<OpenAPI_ServiceResponse><cmmMsgHeader><returnReasonCode>30</returnReasonCode><returnAuthMsg>secret</returnAuthMsg></cmmMsgHeader></OpenAPI_ServiceResponse>"
        a=collect({},NOW,"key",denied)
        self.assertTrue(all(r["errorDetail"]=="api_30" for r in a["rows"]))
        b=collect({"propertyMarket":a},NOW+timedelta(minutes=1),"key",lambda k,c,t,m,p:xml(c,m),force_retry=True)
        self.assertTrue(all(r["status"]=="ok" for r in b["rows"]))
        self.assertTrue(all("errorDetail" not in r for r in b["rows"]))
    def test_migration_retries_old_failure(self):
        a=collect({},NOW,"key",lambda *args: b"invalid")
        a.pop("collectionRevision")
        b=collect({"propertyMarket":a},NOW+timedelta(minutes=1),"key",lambda k,c,t,m,p:xml(c,m))
        self.assertTrue(all(r["status"]=="ok" for r in b["rows"]))

    def test_complex_groups_exact_area_and_location(self):
        raw=xml("31200","202610",n=6).decode()
        raw=raw.replace("<item>","<item><umdNm>송정동</umdNm><jibun>123</jibun><aptNm>가상단지</aptNm><buildYear>2020</buildYear>")
        raw=raw.replace("<excluUseAr>80</excluUseAr>","<excluUseAr>84.91</excluUseAr>",3)
        r=query("key","31200","apt","202610",lambda *a:raw.encode())
        self.assertEqual(len(r["aptGroups"]["groups"]),2)
        self.assertEqual({g["area"] for g in r["aptGroups"]["groups"]},{"80","84.91"})
        self.assertTrue(all(g["medianManwon"]==40000 and g["count"]==3 for g in r["aptGroups"]["groups"]))
        self.assertEqual(r["aptGroups"]["unassignedCount"],0)
        raw=raw.replace("<jibun>123</jibun>","<jibun>456</jibun>",1)
        r=query("key","31200","apt","202610",lambda *a:raw.encode())
        self.assertEqual(len(r["aptGroups"]["groups"]),3)
        self.assertTrue(all(g["medianManwon"] is None for g in r["aptGroups"]["groups"] if g["count"]<3))
    def test_complex_missing_and_cancel(self):
        r=query("key","31200","apt","202610",lambda *a:xml("31200","202610",cancel=True))
        self.assertEqual(r["aptGroups"],{"groups":[],"unassignedCount":5})
    def test_complex_count_validation_and_migration(self):
        a=collect({},NOW,"key",lambda k,c,t,m,p:xml(c,m))
        a["rows"][0]["aptGroups"]["unassignedCount"]=999
        with self.assertRaises(ValueError):validate(a,NOW)
        a=collect({},NOW,"key",lambda k,c,t,m,p:xml(c,m))
        for r in a["rows"]:
            r.pop("aptGroups",None)
        calls=[]
        def fetch(k,c,t,m,p):
            calls.append(t)
            return xml(c,m)
        b=collect({"propertyMarket":a},NOW+timedelta(minutes=1),"key",fetch)
        self.assertEqual(calls,["apt"]*10)
        self.assertTrue(all("aptGroups" in r for r in b["rows"] if r["kind"]=="apt"))

    def test_annual_history_rollover_cache_and_reuse(self):
        from scripts.property_market import history_keys,collect_history
        self.assertEqual(len(history_keys(NOW.date())),60)
        self.assertEqual(history_keys(NOW.date())[0],("31110","apt","202511"))
        def fetch(k,c,t,m,p):return xml(c,m)
        market=collect({},NOW,"key",fetch)
        calls=[]
        def history_fetch(k,c,t,m,p):
            calls.append((c,t,m))
            return xml(c,m)
        a=collect_history({},market,NOW,"key",history_fetch)
        self.assertEqual(len(calls),50)
        self.assertTrue(all(r["status"]=="ok" for r in a["rows"]))
        calls.clear()
        b=collect_history({"aptHistory":a},market,NOW+timedelta(hours=1),"key",history_fetch)
        self.assertEqual(a,b)
        self.assertEqual(calls,[])
        c=collect_history({"aptHistory":a},market,NOW+timedelta(days=7),"key",history_fetch)
        self.assertEqual(len(calls),50)
    def test_history_missing_key_and_failed_refresh(self):
        from scripts.property_market import collect_history
        market=collect({},NOW,"key",lambda k,c,t,m,p:xml(c,m))
        a=collect_history({},market,NOW,"key",lambda k,c,t,m,p:xml(c,m))
        disabled=collect_history({"aptHistory":a},market,NOW,"",lambda *args:self.fail("network"))
        self.assertTrue(all(r["status"]=="unconfigured" for r in disabled["rows"]))
        def fail(*args):raise OSError("never publish raw error")
        b=collect_history({"aptHistory":a},market,NOW+timedelta(days=7),"key",fail)
        self.assertEqual(sum(r["status"]=="previous" for r in b["rows"]),50)
        self.assertNotIn("never publish",str(b))
