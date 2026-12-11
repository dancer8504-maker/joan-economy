
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

KST = timezone(timedelta(hours=9))
now = datetime.now(KST)
feeds = {
    "미국 연방준비제도":
        "https://www.federalreserve.gov/feeds/press_all.xml",
    "유럽중앙은행":
        "https://www.ecb.europa.eu/rss/press.html",
    "BBC 경제":
        "https://feeds.bbci.co.uk/news/business/rss.xml"
}

news = []
seen = set()
errors = []

for source, url in feeds.items():
    try:
        req = urllib.request.Request(
            url, headers={"User-Agent": "JOAN-Economy/0.1"}
        )
        with urllib.request.urlopen(req, timeout=20) as res:
            root = ET.fromstring(res.read(2000000))

        for item in root.findall(".//item"):
            title = item.findtext("title", "").strip()
            link = item.findtext("link", "").strip()
            raw_date = item.findtext("pubDate", "")
            if not title or not link.startswith("https://"):
                continue
            try:
                date = parsedate_to_datetime(raw_date)
                if date.tzinfo is None:
                    continue
                date = date.astimezone(KST)
            except Exception:
                continue

            if not now - timedelta(hours=24) <= date <= now:
                continue

            key = re.sub(r"\W+", "", title.lower())
            if key in seen:
                continue
            seen.add(key)

            news.append({
                "title": title,
                "description": (
                    f"{source} | {date:%m-%d %H:%M} KST"
                    " | 자동 수집 · 분석 미완료"
                ),
                "url": link,
                "source": source,
                "publishedAt": date.isoformat()
            })

    except Exception as e:
        errors.append(f"{source}: {e}")

if errors:
    raise SystemExit(
        "일부 출처 수집 실패: " + "; ".join(errors)
    )

news.sort(key=lambda x: x["publishedAt"], reverse=True)

path = Path("data/latest.json")
path.parent.mkdir(parents=True, exist_ok=True)

previous = {}
if path.exists():
    previous = json.loads(path.read_text(encoding="utf-8"))

data = {
    "updatedAt": now.strftime("%Y-%m-%d %H:%M KST"),
    "summary": (
        "최근 24시간 경제 관련 RSS 수집 결과입니다. "
        "중요도 평가 및 AI 교차검증 전 단계입니다."
        if news else
        "최근 24시간 신규 수집 기사가 없습니다."
    ),
    "markets": previous.get("markets", []),
    "news": news[:5],
    "stocks": previous.get("stocks", []),
    "events": previous.get("events", []),
    "archive": previous.get("archive", [])
}

temp = path.with_suffix(".tmp")
temp.write_text(
    json.dumps(data, ensure_ascii=False, indent=2),
    encoding="utf-8"
)
temp.replace(path)
print(f"수집 완료: {len(news)}건")
