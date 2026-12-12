"""Real Chromium smoke test against a temporary local copy. No production writes."""
import functools
import http.server
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading

root=Path(__file__).resolve().parents[1]
chrome=shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
if not chrome:
    raise RuntimeError("Chromium browser not installed")
snapshot=json.loads((root/"data/latest.json").read_text(encoding="utf-8"))
payload=json.dumps(snapshot,ensure_ascii=False).replace("<","\\u003c")
before="<script>localStorage.setItem('joan-last',JSON.stringify("+payload+"));</script>"
after="""<script>
try {
 const check=(c,m)=>{if(!c)throw Error(m)};
 const content=document.getElementById('content');
 check(content.textContent.includes('5분 경제 브리핑'),'home');
 check(content.querySelectorAll('.metric').length===4,'compact home');
 check(content.querySelectorAll('.market-row').length===0,'home hides detailed markets');
 const nav=[...document.querySelectorAll('#nav button')];
 check(nav.length===5,'nav count');
 for(const name of ['뉴스','시장','공부','더보기','홈']){
   [...document.querySelectorAll('#nav button')].find(b=>b.textContent.trim()===name).click();
   check(content.querySelector('section'),name);
 }
 changeTab('시장');
 check(content.querySelectorAll('.market-row').length===12,'all market slots');
 content.querySelector('.market-row').open=true;
 setPeriod(90);
 check(content.querySelector('.market-row').open,'market detail preserved');
 chooseMarket('경제통계');
 check(!content.querySelector('.market-row')&&content.textContent.includes('한국 경제 구조'),'statistics separate');
 chooseMarket('국내 기업');
 check(content.textContent.includes('기업 공부 · 관심종목'),'companies separate');
 chooseMarket('시장지표');
 check(content.querySelectorAll('.market-row').length===12,'market return');
 check([...content.querySelectorAll('[aria-pressed=true]')].some(b=>b.textContent.trim()==='90일'),'period');
 chooseNews('속보');
 check(content.textContent.includes('중대 경제뉴스 확인 후보'),'breaking section');
 breaking={version:1,checkedAt:new Date().toISOString(),healthy:8,total:8,items:[{id:'0123456789abcdef01234567',title:'금리 동결 테스트',category:'금리',level:'공식기관 제목',status:'ok',source:'Fed',url:'https://example.org/a',publishedAt:new Date(Date.now()-60000).toISOString()}]};
 chooseBreakingTopic('금리');
 check(content.textContent.includes('금리 동결 테스트'),'breaking filter include');
 chooseBreakingTopic('통상');
 check(!content.textContent.includes('금리 동결 테스트'),'breaking filter exclude');
 chooseBreakingTopic('전체');
 changeTab('국내주식');
 toggleWatch('005930');
 check(JSON.parse(localStorage.getItem('joan-watch-v1')).includes('005930'),'watchlist');
 toggleWatch('005930');
 changeTab('홈');
 check(content.textContent.includes('경제 공부 · 용어와 퀴즈'),'learning shortcut');
 data={...data,glossary:[{id:'111111111111111111111111',term:'기준금리',topic:'금리·통화정책',definition:'정책금리',example:'가상 예시'},{id:'222222222222222222222222',term:'중앙은행',topic:'금리·통화정책',definition:'통화정책 기관',example:'기관 예시'},{id:'333333333333333333333333',term:'금리',topic:'금리·통화정책',definition:'이자 비율',example:'이자 예시'}]};
 openLearning();
 check(content.querySelector('#school-section'),'daily learning section');
 check(content.querySelector('#school-section').textContent.includes('한국은행 경제금융용어 800선'),'official learning link');
 answerSchool(0);
 check(JSON.parse(localStorage.getItem('joan-school-v1')).wrong.includes('s1'),'school wrong');
 setSchoolReview(true);
 answerSchool(1);
 check(JSON.parse(localStorage.getItem('joan-school-v1')).correct.includes('s1'),'school correct');
 check(JSON.parse(localStorage.getItem('joan-school-v1')).wrong.length===0,'school review clears');
 nextSchool();
 chooseStudy('용어·퀴즈');
 const input=content.querySelector('[aria-label="경제용어 검색"]');
 input.value='중앙은행';
 input.dispatchEvent(new Event('input'));
 check(content.querySelector('#learn-results').textContent.includes('검색 1건'),'learning search');
 content.querySelector('#learn-quiz button').click();
 check(content.querySelector('#learn-quiz [role="status"]').textContent.includes('정답입니다'),'quiz answer');
 check(JSON.parse(localStorage.getItem('joan-learning-v1')).quizPassed.length===1,'quiz persist');
 content.querySelector('#learn-results button').click();
 check(JSON.parse(localStorage.getItem('joan-learning-v1')).learned.length===1,'progress persist');
 data={...data,glossary:[{term:'이전 용어',definition:'이전 설명'}]};
 render();
 check(content.querySelector('#learn-section').textContent.includes('이전 설명'),'legacy glossary');
 changeTab('홈');
 document.getElementById('settings-toggle').click();
 check(!document.getElementById('settings-panel').hidden,'settings open');
 setAppearance('dark','xl');
 check(document.documentElement.getAttribute('data-theme')==='dark','theme');
 check(document.documentElement.getAttribute('data-font')==='xl','font');
 check(makeBackup(),'backup create');
 const box=document.getElementById('backup-text'),back=JSON.parse(box.value);
 back.watch=['005930'];box.value=JSON.stringify(back);
 check(restoreBackup(),'backup restore');
 check(JSON.parse(localStorage.getItem('joan-watch-v1')).includes('005930'),'restored watch');
 back.version=99;box.value=JSON.stringify(back);
 check(!restoreBackup(),'invalid backup rejected');
 check(JSON.parse(localStorage.getItem('joan-watch-v1')).includes('005930'),'existing record retained');
 setAppearance('light','normal');
 document.getElementById('settings-toggle').click();
 for(const theme of ['light','dark']){
  for(const font of ['normal','xl']){
   setAppearance(theme,font);
   for(const route of ['홈','뉴스','시장','공부','더보기','국내주식','일정','보관함']){changeTab(route);check(document.documentElement.scrollWidth<=window.innerWidth+1,'overflow '+theme+' '+font+' '+route)}
   chooseMarket('경제통계');check(document.documentElement.scrollWidth<=window.innerWidth+1,'statistics overflow '+theme+' '+font);
   chooseMarket('시장지표');
  }
 }
 chooseInvestment('종목 탐색');
 check(content.textContent.includes('실제 데이터 미입력'),'no invented picks');
 check(content.querySelector('#investment-input'),'private input');
 chooseInvestment('부동산');
 check(content.textContent.includes('토지이음'),'official property source');
 for(const [k,v] of Object.entries({price:'20000',area:'100',loan:'10000',rate:'4',rent:'100',cost:'1000',annual:'200',vacancy:'10'}))setEstate(k,v);
 calcEstate();check(content.querySelector('#estate-results').textContent.includes('480만원'),'property cash flow');
 for(const theme of ['light','dark'])for(const font of ['normal','xl']){setAppearance(theme,font);for(const v of ['종목 탐색','부동산']){chooseInvestment(v);check(document.documentElement.scrollWidth<=window.innerWidth+1,'investment overflow '+theme+' '+font+' '+v)}}
 changeTab('홈');
 setAppearance('light','normal');
 document.documentElement.setAttribute('data-browser-width',String(window.innerWidth));
 document.documentElement.setAttribute('data-browser-smoke','PASS');
} catch(e) {document.documentElement.setAttribute('data-browser-smoke','FAIL '+e.message)}
if(window.parent!==window){
 const root=window.parent.document.documentElement;
 root.setAttribute('data-browser-width',String(window.innerWidth));
 root.setAttribute('data-browser-smoke',document.documentElement.getAttribute('data-browser-smoke'));
}
</script>"""
with tempfile.TemporaryDirectory() as temp:
    d=Path(temp)
    for name in ("manifest.webmanifest","sw.js","icon-192.png","icon-512.png"):
        shutil.copy(root/name,d/name)
    (d/"data").mkdir()
    shutil.copy(root/"data/latest.json",d/"data/latest.json")
    html=(root/"index.html").read_text(encoding="utf-8")
    html=html.replace("<script>",before+"<script>",1).replace("</body>",after+"</body>",1)
    (d/"index.html").write_text(html,encoding="utf-8")
    handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=temp)
    server=http.server.ThreadingHTTPServer(("127.0.0.1",0),handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        url=f"http://127.0.0.1:{server.server_port}/"
        import re
        for width,height in ((360,800),(412,915),(1280,900)):
            # Chromium enforces a 500px minimum top-level width in headless mode.
            # An exact-width same-origin frame gives the application a true narrow CSS viewport.
            if width<500:
                frame=d/f"frame-{width}.html"
                frame.write_text(f'<!doctype html><html><head><meta charset="utf-8"></head><body style="margin:0"><iframe title="Mobile layout test" src="./index.html" style="display:block;border:0;width:{width}px;height:{height}px"></iframe></body></html>',encoding="utf-8")
                target=url+frame.name
            else:
                target=url
            result=subprocess.run([chrome,"--headless","--no-sandbox","--disable-dev-shm-usage",
                "--disable-background-networking",f"--window-size={max(500,width)},{height}","--virtual-time-budget=6000",
                "--user-data-dir="+str(d/f"profile-{width}"),"--dump-dom",target],capture_output=True,text=True,timeout=60)
            actual=re.search(r'data-browser-width="(\d+)"',result.stdout)
            if result.returncode or 'data-browser-smoke="PASS"' not in result.stdout or not actual or int(actual.group(1))!=width:
                print(result.stdout[:2500])
                print(result.stderr[-2000:])
                raise RuntimeError(f"Browser smoke failed at exact viewport {width}")
            print(f"REAL_BROWSER PASS: exact CSS viewport {width}; compact home, five destinations, separate market views, backup, light/dark and normal/XL font layout")
    finally:
        server.shutdown()
