import csv,io,re,zipfile
from urllib.request import Request,urlopen
from urllib.parse import urlencode
from collections import Counter
BASE="https://opendart.fss.or.kr"
def get(path,limit):
    with urlopen(Request(BASE+path,headers={"User-Agent":"Mozilla/5.0 JOAN research","Referer":BASE+"/disclosureinfo/fnltt/dwld/main.do"}),timeout=30) as r:
        if not r.geturl().startswith(BASE+"/"):raise ValueError("redirect")
        data=r.read(limit+1)
        if len(data)>limit:raise ValueError("size")
        return data
html=get("/disclosureinfo/fnltt/dwld/list.do",2_000_000).decode("utf-8")
files=dict(re.findall(r"download_ext002\('2026','TQ',\s*'(BS|PL|CF)',\s*'(2026_3Q_\w+_\d{14}\.zip)'\)",html))
print("FILES",files)
assert set(files)=={"BS","PL","CF"}
for role,name in files.items():
    raw=get("/cmm/downloadFnlttZip.do?"+urlencode({"fl_nm":name}),50_000_000)
    print("ZIP",role,len(raw),raw[:4])
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        print("MEMBERS",[(i.filename,i.file_size) for i in z.infolist()])
        for i in z.infolist():
            if not i.filename.lower().endswith(".txt"):continue
            with z.open(i) as f:
                head=f.readline().decode("cp949","replace").strip()
                print("HEADER",role,i.filename,head)
                for j in range(2):
                    print("SAMPLE",f.readline().decode("cp949","replace").strip()[:600])
