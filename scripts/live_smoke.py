"""Report live-source status, and fail if usable core data is absent."""
import json
import sys
from pathlib import Path

d=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
assert len(d["markets"])==12
assert len({m["name"] for m in d["markets"]})==12
for m in d["markets"]:
    print("MARKET",m["name"],m["status"],m.get("date"),m.get("error",""))
for name,h in d["newsHealth"].items():
    print("NEWS",name,h["status"],h["count"],h.get("error",""))
ok=[m for m in d["markets"] if m["status"]=="ok" and m["value"] is not None]
news_ok=sum(h["status"]=="ok" for h in d["newsHealth"].values())
print(f"Live markets: {len(ok)}/12; healthy news sources: {news_ok}/{len(d['newsHealth'])}")
assert len(ok)>=5, "Fewer than five fresh market observations"
assert news_ok>=2, "Fewer than two usable news feeds"
assert sum(h["status"]=="ok" and (h["count"] or 0)>0 for h in d["newsHealth"].values())>=2, "Fewer than two feeds with new items"
