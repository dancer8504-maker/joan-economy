import unittest
from datetime import datetime,timedelta
from scripts import calendar_data as c
NOW=datetime(2026,12,12,12,tzinfo=c.KST)
def ics(start="20261215T083000",params=";TZID=America/New_York",status="CONFIRMED"):
    return ("\n".join(["BEGIN:VCALENDAR","BEGIN:VEVENT","UID:one","DTSTART"+params+":"+start,"SUMMARY:Consumer Price Index","STATUS:"+status,"END:VEVENT","END:VCALENDAR"])).encode()
class TestCalendar(unittest.TestCase):
    def test_winter_timezone(self):
        self.assertEqual(c.parse_bls(ics())[0]["scheduledAt"],"2026-12-15T22:30:00+09:00")
    def test_summer_timezone(self):
        self.assertEqual(c.parse_bls(ics("20260715T083000"))[0]["scheduledAt"],"2026-07-15T21:30:00+09:00")
    def test_utc(self):
        self.assertEqual(c.parse_bls(ics("20261215T133000Z",""))[0]["scheduledAt"],"2026-12-15T22:30:00+09:00")
    def test_cancelled(self):
        with self.assertRaises(ValueError):c.parse_bls(ics(status="CANCELLED"))
    def test_unknown_zone(self):
        with self.assertRaises(ValueError):c.parse_bls(ics(params=";TZID=Other"))
    def test_bok(self):
        raw="<table><tr><td>2026-12-15</td><td>6:00</td><td>2026년 11월 수출입물가지수</td><td></td></tr></table>".encode()
        self.assertEqual(c.parse_bok(raw,2026,c.BOK)[0]["scheduledAt"],"2026-12-15T06:00:00+09:00")
    def test_bea(self):
        raw=b"<table><tr><td>December 23<br>8:30 AM</td><td>News</td><td>GDP (Third Estimate), 3rd Quarter 2026</td></tr></table>"
        self.assertEqual(c.parse_bea(raw,2026,c.BEA)[0]["scheduledAt"],"2026-12-23T22:30:00+09:00")
    def test_failure_preserves(self):
        old=c.combine_calendars({},{"BLS":("ok",c.parse_bls(ics()))},NOW)
        new=c.combine_calendars(old,{"BLS":("error","Timeout")},NOW)
        self.assertEqual(new["economicCalendar"][0]["status"],"previous")
        self.assertEqual(new["calendarHealth"]["BLS"]["lastSuccess"],NOW.isoformat())
    def test_reschedule(self):
        old=c.combine_calendars({},{"BLS":("ok",c.parse_bls(ics()))},NOW)
        new=c.combine_calendars(old,{"BLS":("ok",c.parse_bls(ics("20261216T083000")))},NOW)
        self.assertEqual(len(new["calendarChanges"]),1)
        self.assertIn("변경",new["calendarChanges"][0]["type"])
    def test_missing_not_cancelled(self):
        old=c.combine_calendars({},{"BLS":("ok",c.parse_bls(ics()))},NOW)
        new=c.combine_calendars(old,{"BLS":("ok",[])},NOW)
        self.assertIn("미확인",new["calendarChanges"][0]["type"])
    def test_elapsed_not_released(self):
        old=c.combine_calendars({},{"BLS":("ok",c.parse_bls(ics("20261211T083000")))},NOW)
        self.assertEqual(old["economicCalendar"][0]["status"],"elapsed")
        self.assertIsNone(old["economicCalendar"][0]["actual"])
    def test_attention(self):
        n={"title":"긴급 발표","url":"https://example.org/a","source":"A","publishedAt":NOW.isoformat(),"status":"ok"}
        self.assertEqual(len(c.attention_candidates([n,n],NOW)),1)
        self.assertEqual(c.attention_candidates([dict(n,status="previous")],NOW),[])

    def test_bls_table(self):
        raw=b"<table><tr><td>Tuesday, December 15, 2026</td><td>08:30 AM</td><td>Producer Price Index for November 2026</td></tr><tr><td>Friday, December 25, 2026</td><td></td><td>Christmas Day</td></tr></table>"
        rows=c.parse_bls_table(raw,2026,c.BLS)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["scheduledAt"],"2026-12-15T22:30:00+09:00")
    def test_bls_fallback(self):
        def get(url):
            if url==c.BLS: raise OSError("unavailable")
            if "/2026/12_" in url:
                return b"<table><tr><td>Tuesday, December 15, 2026</td><td>08:30 AM</td><td>Producer Price Index December release</td></tr></table>"
            if "/2027/01_" in url:
                return b"<table><tr><td>Friday, January 8, 2027</td><td>08:30 AM</td><td>Employment Situation January release</td></tr></table>"
            raise AssertionError(url)
        self.assertEqual(len(c.fetch_calendar("BLS",NOW,get)),2)

    def test_bls_fallback_partial_fails(self):
        def get(url):
            if "/2026/12_" in url:
                return b"<table><tr><td>Tuesday, December 15, 2026</td><td>08:30 AM</td><td>Producer Price Index</td></tr></table>"
            raise OSError("unavailable")
        with self.assertRaises(OSError):
            c.fetch_calendar("BLS",NOW,get)

    def test_bls_fallback_wrong_month_fails(self):
        def get(url):
            if url==c.BLS: raise OSError("unavailable")
            return b"<table><tr><td>Tuesday, December 15, 2026</td><td>08:30 AM</td><td>Producer Price Index</td></tr></table>"
        with self.assertRaises(ValueError):
            c.fetch_calendar("BLS",NOW,get)

    def test_outage_expired_rows_removed(self):
        old=c.combine_calendars({},{"BLS":("ok",c.parse_bls(ics()))},NOW)
        later=NOW+timedelta(days=12)
        new=c.combine_calendars(old,{"BLS":("error","Timeout")},later)
        self.assertEqual(new["economicCalendar"],[])
        self.assertEqual(new["calendarHealth"]["BLS"]["count"],0)

    def test_bls_manual_contingency_and_expiry(self):
        now=datetime(2026,12,13,12,tzinfo=c.KST)
        d=c.combine_calendars({},{"BLS":("error","HTTPError")},now)
        self.assertEqual(d["calendarHealth"]["BLS"]["status"],"error")
        self.assertIsNone(d["calendarHealth"]["BLS"]["lastSuccess"])
        self.assertTrue(any(x["scheduledAt"]=="2027-01-08T22:30:00+09:00" for x in d["economicCalendar"]))
        self.assertTrue(all(x["status"]=="previous" and x["manualAsOf"]=="2026-12-13" for x in d["economicCalendar"]))
        expired=c.combine_calendars(d,{"BLS":("error","HTTPError")},now+timedelta(days=7))
        self.assertEqual(expired["economicCalendar"],[])
    def test_live_replaces_manual(self):
        now=datetime(2026,12,13,12,tzinfo=c.KST)
        old=c.combine_calendars({},{"BLS":("error","HTTPError")},now)
        new=c.combine_calendars(old,{"BLS":("ok",c.parse_bls(ics()))},now)
        self.assertEqual(len(new["economicCalendar"]),1)
        self.assertNotIn("manualAsOf",new["economicCalendar"][0])
        self.assertEqual(new["calendarChanges"],[])

    def test_fred_central_time_and_scope(self):
        raw=b"<table><tr><td colspan='2'>Tuesday December 15, 2026 Updated</td></tr><tr><td>7:30 am</td><td>Producer Price Index</td></tr></table><p>All times are US Central Time.</p>"
        out=c.parse_fred_calendar(raw,2026,46,c.FRED_CAL)
        self.assertEqual(out[0]["scheduledAt"],"2026-12-15T22:30:00+09:00")
        self.assertEqual(out[0]["source"],"FRED 주요 일정")
        with self.assertRaises(ValueError):c.parse_fred_calendar(raw,2027,46,c.FRED_CAL)
        with self.assertRaises(ValueError):c.parse_fred_calendar(raw.replace(b"7:30 am",b""),2026,46,c.FRED_CAL)
    def test_fred_dedup_and_independent_health(self):
        now=datetime(2026,12,13,12,tzinfo=c.KST)
        f=c.item("FRED 주요 일정","Producer Price Index",datetime(2026,12,15,7,30,tzinfo=c.CT),c.FRED_CAL)
        d=c.combine_calendars({},{"BLS":("error","HTTPError"),"FRED 주요 일정":("ok",[f])},now)
        self.assertEqual(d["calendarHealth"]["BLS"]["status"],"error")
        self.assertEqual([x["source"] for x in d["economicCalendar"] if x["label"]=="생산자물가 (PPI)"],["FRED 주요 일정"])
        b=c.item("BLS","Producer Price Index",datetime(2026,12,15,8,30,tzinfo=c.ET),c.BLS)
        d=c.combine_calendars({},{"BLS":("ok",[b]),"FRED 주요 일정":("ok",[f])},now)
        self.assertEqual([x["source"] for x in d["economicCalendar"]],["BLS"])
