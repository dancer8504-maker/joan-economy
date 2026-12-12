import re
from urllib.request import Request,urlopen
from urllib.parse import urlencode
from html import unescape
BASE="https://opendart.fss.or.kr/disclosureinfo/fnltt/dwld/"
for suffix in ("main.do","list.do"):
    try:
        with urlopen(Request(BASE+suffix,headers={"User-Agent":"Mozilla/5.0 JOAN research","Referer":BASE+"main.do"}),timeout=25) as r:
            body=r.read(3_000_000).decode("utf-8","replace")
            print("HTTP",suffix,r.status,len(body),r.geturl())
            for line in body.splitlines():
                if re.search(r"(fn_.*[dD]own|[dD]ownload|list\.do|2026.*3분기|\.zip|[fF]ile[Nn]ame)",line):
                    print(unescape(line.strip())[:350])
    except Exception as e:
        print("SOURCE_ERROR",suffix,type(e).__name__,str(e)[:200])
