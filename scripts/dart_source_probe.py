import re,html,http.cookiejar
from urllib.request import Request,build_opener,HTTPCookieProcessor
from urllib.parse import urlencode
BASE="https://opendart.fss.or.kr"
opener=build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))
def get(path):
    with opener.open(Request(BASE+path,headers={"User-Agent":"Mozilla/5.0","Referer":BASE+"/disclosureinfo/fnltt/dwld/main.do"}),timeout=20) as r:
        raw=r.read(3_000_001)
        print("HTTP",r.status,r.headers.get("Content-Type"),r.headers.get("Content-Length"),raw[:4])
        return raw
main=get("/disclosureinfo/fnltt/dwld/main.do").decode("utf-8","replace")
i=main.find("function download_ext002")
print("FUNCTION",main[i:i+2000])
page=get("/disclosureinfo/fnltt/dwld/list.do").decode("utf-8","replace")
m=re.search(r"download_ext002\('2026','TQ',\s*'BS',\s*'(2026_3Q_BS_\d{14}\.zip)'\)",page)
assert m
raw=get("/cmm/downloadFnlttZip.do?"+urlencode({"fl_nm":m[1]}))
if not raw.startswith(b"PK"):
    print("RESPONSE",raw[:2000].decode("utf-8","replace"))
else:
    print("ZIP_HEADER_OK")
