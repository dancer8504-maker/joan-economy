// DOM-mock regression, no browser or external dependencies.
const assert=require('node:assert/strict');
const vm=require('node:vm');
const fs=require('node:fs');
const script=fs.readFileSync('index.html','utf8').split('<script>')[1].split('</script>')[0];
const els=new Map(),store=new Map();
const old=JSON.parse(fs.readFileSync('data/latest.json','utf8'));
const ctx={console,URL,Date,document:{getElementById(id){if(!els.has(id))els.set(id,{innerHTML:'',textContent:'',hidden:true});return els.get(id)}},window:{addEventListener(){}},navigator:{},setInterval(){},localStorage:{getItem:k=>store.get(k)??null,setItem:(k,v)=>store.set(k,v)},fetch:async()=>{throw Error('offline')}};
vm.createContext(ctx);vm.runInContext(script,ctx);
const go=s=>vm.runInContext(s,ctx);
ctx.sample=structuredClone(old);
go('data=sample');
for(const tab of ['홈','뉴스','시장','공부','더보기','국내주식','일정','보관함']){
 go('changeTab('+JSON.stringify(tab)+')');assert.ok(/<section(?:\s|>)/.test(els.get('content').innerHTML),tab);
}
assert.equal(go('validSnapshot({updatedAt:"invalid",markets:[],news:[]})'),false);
assert.equal(go('validSnapshot(sample)'),true);
assert.equal(go('safeLink("javascript:alert(1)","x")'),'');
ctx.sample.companyCatalog=[{code:"005930",name:"<script>bad</script>",sector:"전자",check:"시험",verifiedOn:"2026-12-12",dartUrl:"https://dart.fss.or.kr/",evidenceUrl:"https://example.org/"}];
ctx.sample.companyLinks=[];
go('changeTab("국내주식")');assert.ok(els.get('content').innerHTML.includes('&lt;script&gt;bad'));
go('toggleWatch("005930")');assert.equal(store.get('joan-watch-v1'),'["005930"]');
go('setWatchFilter(true)');assert.ok(els.get('content').innerHTML.includes('관심 해제'));
go('toggleWatch("005930")');assert.equal(store.get('joan-watch-v1'),'[]');
go('toggleWatch("999999")');assert.equal(store.get('joan-watch-v1'),'[]');
go('changeTab("시장");setPeriod(90)');assert.ok(els.get('content').innerHTML.includes('90일'));
console.log('UI regression: five tabs, prior snapshot, offline stub, HTML escaping, unsafe URL, watchlist, filters and chart control OK');

ctx.sample.economicCalendar=[{title:'CPI test',label:'물가',importance:'높음',scheduledAt:'2026-12-15T22:30:00+09:00',status:'scheduled',source:'BLS',sourceUrl:'https://www.bls.gov/'}];go('changeTab("일정")');assert.ok(els.get('content').innerHTML.includes('실제값/이전값 미연결'));assert.ok(els.get('content').innerHTML.includes('CPI test'));console.log('Calendar DOM regression OK');

assert.equal(go('safeLink("https://user:pass@example.org/","x")'),'');
for(const corrupt of [
 d=>d.markets[0].history=[null],
 d=>d.markets[1].name=d.markets[0].name,
 d=>d.news[0].related=[null],
 d=>d.stories[0].articles=[null],
 d=>d.newsHealth={"broken":null},
 d=>d.briefingHistory=[{day:"x",news:[null]}]
]){
 ctx.corrupt=structuredClone(old);corrupt(ctx.corrupt);
 assert.equal(go('validSnapshot(corrupt)'),false);
}
go('data=sample;changeTab("홈")');
assert.ok(els.get('content').innerHTML.indexOf('5분 경제 브리핑')<els.get('content').innerHTML.indexOf('세계 시장지표'));
console.log('Snapshot corruption and briefing order regression OK');

(async()=>{
  await go('loadData()');
  ctx.original=structuredClone(old);
  store.set('joan-last',JSON.stringify(ctx.original));
  go('data={updatedAt:"broken"}');
  await go('loadData()');
  assert.equal(go('data.updatedAt'),old.updatedAt);
  ctx.fetch=async()=>({ok:true,json:async()=>({...structuredClone(old),updatedAt:"2020-01-01 09:00 KST"})});
  await go('loadData()');
  assert.equal(go('data.updatedAt'),old.updatedAt);
  assert.ok(go('snapshotTime({updatedAt:"2026-12-12 10:00 KST"})>snapshotTime({updatedAt:"2026-12-12 09:00 KST"})'));
  console.log('Audit regression: corrupt memory fallback, older response rejection, timestamp comparison OK');
})().catch(e=>{console.error(e);process.exitCode=1});

ctx.breakSample={version:1,checkedAt:new Date().toISOString(),healthy:8,total:8,items:[{id:"0123456789abcdef01234567",title:"금리 동결",category:"금리",level:"공식기관 제목",status:"ok",source:"Fed",url:"https://example.org/a",publishedAt:new Date(Date.now()-60000).toISOString()}]};
assert.equal(go('validBreaking(breakSample)'),true);
go('breaking=breakSample;chooseNews("속보");chooseBreakingTopic("금리")');
assert.ok(els.get('content').innerHTML.includes('금리 동결'));
go('chooseBreakingTopic("통상")');
assert.ok(!els.get('content').innerHTML.includes('금리 동결'));
go('chooseBreakingTopic("전체")');
assert.equal(go('validBreaking({...breakSample,items:[...breakSample.items,...breakSample.items]})'),false);
console.log('Breaking feed validation, filter, dedup regression OK');

ctx.macroSample={value:4,previousValue:4.1,unit:"%",delta:-0.1,deltaUnit:"%p",interpretation:"실업률 비교",history:[{period:"2026-11",value:4}]};
assert.ok(go('macroCompare(macroSample)').includes('시장 예상치 미확보'));
assert.ok(go('macroCompare(macroSample)').includes('실업률 비교'));
assert.ok(go('macroCompare(macroSample)').includes('2026-11'));
console.log('Macro comparison and explicit missing consensus regression OK');

ctx.koreaSample=[{name:"한국 성장률",value:1.2,period:"2025",previousPeriod:"2024",previousValue:2.1,delta:-.9,history:[{period:"2025",value:1.2}],status:"ok",url:"https://data.worldbank.org/",license:"CC BY 4.0"}];
go('data={...data,koreaIndicators:koreaSample};chooseMarket("경제통계")');
assert.ok(els.get('content').innerHTML.includes('한국 성장률'));
assert.ok(els.get('content').innerHTML.includes('연간 자료입니다'));
assert.ok(els.get('content').innerHTML.includes('국가통계포털 KOSIS'));
console.log('Korea annual structure and source labeling regression OK');

ctx.insightSample={insight:{method:"본문 미검증",verification:"원문 확인 필요",condition:"환율 상승 시",chain:"비용 변화 가능",korea:"한국 경제",counter:"환헤지",check:"시각 확인",relatedNotice:"기사 검증 아님",observations:[{name:"원/달러",value:1300,unit:"KRW/USD",period:"2026-12-11",frequency:"일별 관측",kind:"교차 계산",source:"ECB",url:"https://example.org/"}]}};
assert.ok(go('insightView(insightSample)').includes('반대 변수'));
assert.ok(go('insightView(insightSample)').includes('기사 검증 아님'));
assert.ok(go('insightView(insightSample)').includes('2026-12-11'));
console.log('Evidence-linked conditional insight regression OK');

ctx.searchSample=[{id:"1234567890abcdef12345678",title:"한국 기준금리 동결",source:"BOK",url:"https://example.org/a",publishedAt:"2026-12-12T14:00:00+09:00",status:"ok",regions:["한국"],topic:"금리·통화정책"},{id:"abcdef1234567890abcdef12",title:"미국 원유 가격",source:"BBC",url:"https://example.org/b",publishedAt:"2026-12-12T13:00:00+09:00",status:"previous",regions:["미국"],topic:"에너지·원자재"}];
go('data={...data,searchIndex:searchSample};chooseNews("검색");setSearchQuery("한국 동결")');
assert.equal(go('filteredNews().length'),1);
go('setSearchRegion("미국")');assert.equal(go('filteredNews().length'),0);
go('setSearchRegion("전체");setSearchQuery("");setSearchFresh(true)');assert.equal(go('filteredNews().length'),1);
go('toggleBookmark("1234567890abcdef12345678")');assert.equal(JSON.parse(store.get('joan-bookmarks-v1')).length,1);
go('changeTab("보관함")');assert.ok(els.get('content').innerHTML.includes('한국 기준금리 동결'));
go('toggleBookmark("1234567890abcdef12345678")');assert.equal(JSON.parse(store.get('joan-bookmarks-v1')).length,0);
console.log('News search, regional/fresh filters and bookmarks regression OK');

ctx.learningSample=[{id:"111111111111111111111111",term:"기준금리",topic:"금리·통화정책",definition:"정책금리",example:"가상 예시"},{id:"222222222222222222222222",term:"중앙은행",topic:"금리·통화정책",definition:"통화정책 기관",example:"기관 예시"},{id:"333333333333333333333333",term:"금리",topic:"금리·통화정책",definition:"이자 비율",example:"이자 예시"}];
go('data={...data,glossary:learningSample};chooseStudy("용어·퀴즈");setLearnQuery("중앙은행")');
assert.equal(go('learningMatches().length'),1);
go('toggleLearned("111111111111111111111111")');
assert.equal(JSON.parse(store.get('joan-learning-v1')).learned.length,1);
go('answerQuiz("111111111111111111111111")');
assert.equal(JSON.parse(store.get('joan-learning-v1')).quizPassed.length,1);
go('answerQuiz("222222222222222222222222")');
assert.equal(JSON.parse(store.get('joan-learning-v1')).quizPassed.length,1);
go('nextQuiz()');assert.equal(go('quizAnswered'),false);
go('toggleLearned("111111111111111111111111")');
assert.equal(JSON.parse(store.get('joan-learning-v1')).learned.length,0);
console.log('Learning search, quiz and local progress regression OK');

go('data={...data,glossary:learningSample.map((x,i)=>({...x,core:i<2}))};learnCore=true;learnQuery="";learnTopic="전체"');
assert.equal(go('learningPool().length'),2);
go('setLearnCore(false)');assert.equal(go('learningPool().length'),3);
go('setLearnCore(true)');
console.log('Core-first learning scope and all-terms switch OK');

go('chooseStudy("오늘");setSchoolReview(false)');
assert.ok(els.get('content').innerHTML.includes('JOAN ECONOMY SCHOOL'));
go('answerSchool(0)');
assert.equal(JSON.parse(store.get('joan-school-v1')).wrong[0],'s1');
go('setSchoolReview(true);answerSchool(1)');
assert.equal(JSON.parse(store.get('joan-school-v1')).wrong.length,0);
assert.equal(JSON.parse(store.get('joan-school-v1')).correct[0],'s1');
go('nextSchool()');
assert.equal(go('schoolQuestion()'),null);
console.log('School scenario feedback, incorrect review and persistence OK');

go('setAppearance("dark","xl")');assert.equal(JSON.parse(store.get('joan-appearance-v1')).font,'xl');
go('setAppearance("light","normal")');
ctx.backup=JSON.parse(go('JSON.stringify(backupData())'));
ctx.backup.watch=["005930"];ctx.backup.learning.learned=["111111111111111111111111"];
assert.equal(go('validBackup(backup)'),true);
go('mergeBackup(backup)');
assert.ok(JSON.parse(store.get('joan-watch-v1')).includes('005930'));
assert.ok(JSON.parse(store.get('joan-learning-v1')).learned.includes('111111111111111111111111'));
ctx.badBackup={...ctx.backup,version:99};assert.throws(()=>go('mergeBackup(badBackup)'));
assert.ok(JSON.parse(store.get('joan-watch-v1')).includes('005930'));
ctx.badBackup={...ctx.backup,bookmarks:[{id:"1234567890abcdef12345678",title:"bad",source:"test",url:"javascript:alert(1)",publishedAt:"2026-12-12T14:00:00+09:00",savedAt:"2026-12-12T14:00:00+09:00"}]};
assert.equal(go('validBackup(badBackup)'),false);
console.log('Appearance, validated backup merge and invalid input regression OK');

const beforeRollback=store.get('joan-watch-v1');
ctx.extraBackup={...ctx.backup,watch:["000660"]};
const write=ctx.localStorage.setItem;
ctx.localStorage.setItem=(k,v)=>{if(k==='joan-bookmarks-v1')throw Error('simulated quota');write(k,v)};
assert.throws(()=>go('mergeBackup(extraBackup)'),/이전 기록 복구 완료/);
ctx.localStorage.setItem=write;
assert.equal(store.get('joan-watch-v1'),beforeRollback);
console.log('Backup simulated write failure rollback OK');

ctx.monitorFixture={version:1,trackingSince:"2026-12-12T12:00:00Z",records:[
 {kind:"breaking",event:"schedule",runId:"101",attempt:"1",startedAt:"2026-12-12T12:08:00Z",finishedAt:"2026-12-12T12:08:20Z",healthy:8,total:8},
 {kind:"full",event:"push",runId:"102",attempt:"1",startedAt:"2026-12-12T12:23:00Z",finishedAt:"2026-12-12T12:23:20Z",healthy:8,total:8},
 {kind:"breaking",event:"schedule",runId:"103",attempt:"1",startedAt:"2026-12-12T12:38:00Z",finishedAt:"2026-12-12T12:38:20Z",healthy:0,total:8},
 {kind:"full",event:"schedule",runId:"104",attempt:"1",startedAt:"2026-12-12T12:53:00Z",finishedAt:"2026-12-12T12:53:20Z",healthy:8,total:8}
]};
const ms=JSON.parse(go('JSON.stringify(monitorStats(monitorFixture,Date.parse("2026-12-12T13:07:00Z")))'));
assert.equal(ms.expected,4);assert.equal(ms.covered,2);assert.equal(ms.dedicated,1);assert.equal(ms.empty,2);assert.equal(ms.longestMinutes,30);
assert.equal(go('monitorStats(monitorFixture,Date.parse("2026-12-12T11:00:00Z"))'),null);
assert.equal(go('monitorStats({...monitorFixture,records:[{}]})'),null);
console.log('Operations monitor: observed interval coverage, manual exclusion, partial failure and clock skew OK');

go('changeTab("홈")');
assert.equal((els.get('content').innerHTML.match(/class="metric metric-summary"/g)||[]).length,4);
assert.ok(!els.get('content').innerHTML.includes('한국 경제 구조 · 연간 통계'));
assert.ok(!els.get('content').innerHTML.includes('JOAN ECONOMY SCHOOL'));
go('chooseMarket("시장지표")');assert.equal((els.get('content').innerHTML.match(/class="market-row"/g)||[]).length,12);
assert.ok(!els.get('content').innerHTML.includes('한국 경제 구조 · 연간 통계'));
go('chooseMarket("경제통계")');assert.ok(els.get('content').innerHTML.includes('한국 경제 구조 · 연간 통계'));
assert.ok(!els.get('content').innerHTML.includes('class="market-row"'));
go('chooseMarket("국내 기업")');assert.ok(els.get('content').innerHTML.includes('기업 공부 · 관심종목'));
go('chooseNews("검색")');assert.ok(els.get('content').innerHTML.includes('수집 뉴스 검색'));
go('chooseStudy("용어·퀴즈")');assert.ok(els.get('content').innerHTML.includes('learn-section'));
go('changeTab("더보기")');assert.ok(els.get('content').innerHTML.includes('보관함'));
console.log('Compact home, five primary destinations, market drill-down and independent learning OK');

ctx.investFixture=''+go('INVEST_HEADER.join("\\t")')+'\n'+[
 ['123456','가상 A','코스닥','제조','정상','2026-12-11','2026-09-30','2026-11-14',120,100,12,8,10,8,50,100,100,'https://example.org/a'],
 ['234567','가상 B','코스피','제조','정상','2026-12-11','2026-09-30','2026-11-14',100,100,2,2,-1,-1,200,100,100,'https://example.org/b'],
 ['345678','가상 C','코스닥','제조','미확인','2026-12-11','2026-09-30','2026-11-14',120,100,12,8,10,8,50,100,100,'https://example.org/c']
].map(x=>x.join('\t')).join('\n');
const ir=JSON.parse(go('JSON.stringify(stockScreen(parseStockInput(investFixture,"2026-12-12")))'));
assert.equal(ir.total,3);assert.equal(ir.eligible,2);assert.equal(ir.candidates.length,1);assert.equal(ir.candidates[0].passed,6);assert.equal(ir.excluded.length,1);
assert.throws(()=>go('parseStockInput(investFixture+"\\n"+investFixture.split("\\n")[1],"2026-12-12")'),/중복/);
assert.equal(go('stockScreen(parseStockInput(investFixture,"2027-01-01")).eligible'),0);
ctx.missingFixture=ctx.investFixture.replace('\t120\t100\t12\t','\t\t100\t12\t');
assert.equal(go('stockScreen(parseStockInput(missingFixture,"2026-12-12")).eligible'),1);
ctx.estateFixture={price:"20000",area:"100",loan:"10000",rate:"4",rent:"100",cost:"1000",annual:"200",vacancy:"10"};
const er=JSON.parse(go('JSON.stringify(estateCalc(estateFixture))'));
assert.equal(er.equity,11000);assert.equal(er.cash,480);assert.equal(er.stress,280);
assert.throws(()=>go('estateCalc({...estateFixture,annual:""})'));
go('chooseInvestment("종목 탐색")');assert.ok(els.get('content').innerHTML.includes('실제 데이터 미입력'));
go('chooseInvestment("부동산")');assert.ok(els.get('content').innerHTML.includes('토지이음'));
console.log('Investment: local universe screening, missing/stale/duplicate handling, cost and rate stress regression OK');

go('chooseInvestment("부동산")');assert.ok(els.get('content').innerHTML.includes('지역별 실거래 동향'));
assert.ok(go('propertyDashboard()').includes('울산 5개 구·군 시범'));
console.log('Property dashboard: explicitly limited scope and no fabricated observation OK');

go('chooseInvestment("부동산")');
assert.ok(els.get('content').innerHTML.includes('전국 부동산 지표'));
assert.ok(els.get('content').innerHTML.includes('한국부동산원 R-ONE'));
console.log('National property indicator dashboard and source labeling OK');

go('data={...data,dartScreen:null};chooseInvestment("종목 탐색")');assert.ok(els.get('content').innerHTML.includes('자동 재무조건 탐색'));assert.ok(els.get('content').innerHTML.includes('실제 자동 후보 없음'));
console.log('DART unconfigured research view: no invented automatic picks');

go('dartQuery="";dartMarket="전체";dartSort="growth";dartLimit=10');
ctx.dartFixture={version:2,status:"ok",period:"2026-09-30",attemptDay:go('kstToday()'),filings:120,evaluated:110,qualified:12,marketCoverage:{"코스피":{filings:60,evaluated:55,qualified:6},"코스닥":{filings:60,evaluated:55,qualified:6}},rows:Array.from({length:12},(_,i)=>({code:String(i+1).padStart(6,"0"),name:"가상기업"+i,market:i<6?"코스피":"코스닥",basis:"CFS",receipt:"20261114000001",filed:"2026-11-14",sales:120,priorSales:100,op:12,priorOp:8,net:8,debt:50,equity:100,growth:20+i,margin:10,opGrowth:50,leverage:50}))};
assert.equal(go('validDartSnapshot(dartFixture)'),true);
assert.equal(go('validDartSnapshot({...dartFixture,rows:dartFixture.rows.slice(1)})'),false);
assert.equal(go('dartFiltered(dartFixture)[0].code'),"000012");
go('data={...data,dartScreen:dartFixture};chooseInvestment("종목 탐색")');
assert.ok(els.get('content').innerHTML.includes('10개 더 보기'));
go('filterDart("market","코스닥")');assert.equal(go('dartFiltered(dartFixture).length'),6);
go('filterDart("query","000012")');assert.equal(go('dartFiltered(dartFixture).length'),1);
go('filterDart("query","");filterDart("market","전체");filterDart("sort","code")');assert.equal(go('dartFiltered(dartFixture)[0].code'),"000001");
console.log("DART complete result, market filters, search and pagination OK");

// Additional DART financial ratios and filters
assert.equal(go('dartRatios({sales:100,priorSales:100,op:12,priorOp:8,net:8,equity:100}).netEquity'),8);
assert.equal(go('Math.round(dartRatios({sales:100,priorSales:100,op:12,priorOp:8,net:8,equity:100}).opMarginChange)'),4);
go('filterDart("quality","both")');assert.equal(go('dartFiltered(dartFixture).length'),12);
go('filterDart("quality","all")');

assert.equal(go('dartResearch({sales:100,priorSales:80,op:10,priorOp:9,net:2,equity:100,growth:25,opGrowth:11,leverage:90}).grade'),'평가 보류');
assert.equal(go('dartResearch({sales:100,priorSales:80,op:10,priorOp:9,net:2,equity:100,growth:25,opGrowth:11,leverage:90}).risks.length'),3);
assert.ok(go('dartResearchView(dartFixture.rows[0])').includes('미검증'));

ctx.riskFixture={version:1,checkedAt:new Date().toISOString(),status:"ok",period:ctx.dartFixture.period,cohortDay:ctx.dartFixture.attemptDay,from:new Date(Date.parse(go('kstToday()'))-13*86400000).toISOString().slice(0,10),through:go('kstToday()'),codes:ctx.dartFixture.rows.map(r=>r.code),events:[]};
assert.equal(go('validDartRisk(riskFixture)'),true);
assert.equal(go('dartRiskCurrent(riskFixture,dartFixture)'),true);
assert.equal(go('dartRiskCurrent({...riskFixture,codes:[]},dartFixture)'),false);
go('data={...data,dartScreen:dartFixture,dartRisk:riskFixture}');
assert.ok(go('dartDisclosureView(dartFixture.rows[0])').includes('0건은 안전 판정 아님'));

ctx.cashFixture={version:1,period:ctx.dartFixture.period,cohortDay:ctx.dartFixture.attemptDay,attemptDay:ctx.dartFixture.attemptDay,status:'ok',rows:ctx.dartFixture.rows.map(r=>({code:r.code,receipt:r.receipt,basis:r.basis,status:'ok',ocf:-100,ppe:null,intangibles:null,currentAssets:50,currentLiabilities:100}))};
assert.equal(go('validDartCashflow(cashFixture)'),true);
go('data={...data,dartScreen:dartFixture,dartCashflow:cashFixture}');
assert.ok(go('dartCashflowView(dartFixture.rows[0])').includes('영업현금흐름 비양수'));
assert.ok(go('dartCashflowView(dartFixture.rows[0])').includes('미확인'));
assert.equal(go('dartCashflowRow({...dartFixture.rows[0],receipt:"20261212000001"})'),null);

go('data={...data,dartRisk:riskFixture,dartCashflow:cashFixture}');
assert.equal(go('dartResearchPriority(dartFixture.rows[0])'),'reviewRisk');
go('data={...data,dartCashflow:{...cashFixture,rows:cashFixture.rows.map(r=>({...r,ocf:100,currentAssets:200}))}}');
assert.equal(go('dartResearchPriority(dartFixture.rows[0])'),'priority');
go('filterDart("quality","priority")');assert.equal(go('dartFiltered(dartFixture).length'),12);
go('data={...data,dartRisk:null}');
assert.equal(go('dartResearchPriority(dartFixture.rows[0])'),'unverified');
assert.equal(go('dartFiltered(dartFixture).length'),0);
go('filterDart("quality","all")');

go('data={...data,dartCashflow:null,dartRisk:{...riskFixture,events:[{code:dartFixture.rows[0].code,receipt:kstToday().replaceAll("-","")+"000001",filed:kstToday(),title:"유상증자",flags:["자금조달·희석 확인"],note:""}]}}');
assert.equal(go('dartResearchPriority(dartFixture.rows[0])'),'reviewRisk');

assert.equal(go('valuationCalc({cap:"1000",earn:"100",equity:"500",day:kstToday()}).pe'),10);
assert.equal(go('valuationCalc({cap:"1000",earn:"100",equity:"500",day:kstToday()}).pb'),2);
assert.equal(go('valuationCalc({cap:"1000",earn:"-100",equity:"0",day:kstToday()}).pe'),null);
assert.equal(go('valuationCalc({cap:"1000",earn:"-100",equity:"0",day:kstToday()}).pb'),null);
assert.ok(go('valuationCalc({cap:"1000",earn:"100",equity:"500",day:"2000-01-01"}).error'));
assert.equal(go('valuationCalc({cap:"1000",earn:"",equity:"500",day:kstToday()}).pe'),null);
assert.equal(go('Object.values(dartPriorityCounts(dartFixture)).reduce((a,b)=>a+b,0)'),12);

assert.equal(go('dartRiskCurrent({...riskFixture,checkedAt:new Date(Date.now()-9*3600000).toISOString()},dartFixture)'),false);
assert.equal(go('dartFcf({ocf:100,ppe:null,intangibles:5})'),null);
assert.equal(go('dartFcf({ocf:100,ppe:-20,intangibles:5})'),75);
go('data={...data,dartRisk:riskFixture,dartCashflow:{...cashFixture,rows:cashFixture.rows.map(r=>({...r,ocf:100,ppe:20,intangibles:5,currentAssets:200}))}}');
assert.equal(go('dartCashQuality(dartFixture.rows[0])'),true);
go('filterDart("quality","cashQuality")');assert.equal(go('dartFiltered(dartFixture).length'),12);
go('filterDart("quality","all")');

ctx.aptFixture=[{month:"202609",status:"ok",aptGroups:{unassignedCount:0,groups:[{name:"가상단지",dong:"송정동",lot:"123",buildYear:2020,area:"84.91",count:3,validCount:3,medianManwon:40000}]}},{month:"202610",status:"ok",aptGroups:{unassignedCount:0,groups:[{name:"가상단지",dong:"송정동",lot:"123",buildYear:2020,area:"84.91",count:3,validCount:3,medianManwon:44000},{name:"가상단지",dong:"송정동",lot:"123",buildYear:2020,area:"84.92",count:1,validCount:1,medianManwon:null}]}}];
assert.equal(go('aptGroupRows(aptFixture).length'),2);
assert.equal(go('Math.round(aptGroupChange(aptGroupRows(aptFixture)[0],aptFixture))'),10);
assert.equal(go('aptGroupChange(aptGroupRows(aptFixture)[1],aptFixture)'),null);
assert.ok(go('aptComplexView(aptFixture)').includes('가격 변화 판단 보류'));
assert.equal(go('aptGroupChange(aptGroupRows(aptFixture)[0],[aptFixture[0],{...aptFixture[1],status:"previous"}])'),null);
assert.equal(go('aptGroupChange(aptGroupRows([aptFixture[0],{...aptFixture[1],status:"previous"}])[0],aptFixture)'),null);

assert.ok(go('aptHistoryChart(aptGroupRows(aptFixture)[0],aptFixture)').includes('<svg'));
assert.ok(go('aptHistoryChart(aptGroupRows(aptFixture)[1],aptFixture)').includes('정상 중앙값 2개월'));

assert.equal(go('aptPeak(aptGroupRows(aptFixture)[0],aptFixture).value'),44000);
assert.equal(go('aptPeak(aptGroupRows(aptFixture)[1],aptFixture)'),null);
assert.equal(go('aptValidWatchId(aptWatchId(aptGroupRows(aptFixture)[0]))'),true);
go('aptToggleWatch(aptWatchId(aptGroupRows(aptFixture)[0]))');
assert.equal(JSON.parse(store.get('joan-apt-watch-v1')).length,1);
go('aptToggleWatch(aptWatchId(aptGroupRows(aptFixture)[0]))');
assert.equal(JSON.parse(store.get('joan-apt-watch-v1')).length,0);
assert.equal(go('validAptGroupsUI({kind:"apt",regionCode:"31200",status:"ok",reportedCount:3,aptGroups:aptFixture[0].aptGroups})'),true);
assert.equal(go('validAptGroupsUI({kind:"apt",regionCode:"31200",status:"ok",reportedCount:4,aptGroups:aptFixture[0].aptGroups})'),false);

assert.equal(go('aptEstimate(aptGroupRows(aptFixture)[0],aptFixture,aptGroupRows(aptFixture)).kind'),'observed');
assert.equal(go('aptEstimate(aptGroupRows(aptFixture)[1],aptFixture,aptGroupRows(aptFixture))'),null);
ctx.refMonths=[{month:"202601",status:"ok",aptGroups:{}},{month:"202610",status:"ok",aptGroups:{}}];
ctx.refGroup={dong:"송정동",lot:"123",name:"가상단지",buildYear:2020,area:"84",values:{"202601":{status:"ok",count:3,median:39000}}};
assert.equal(go('aptEstimate(refGroup,refMonths,[refGroup]).age'),9);
assert.ok(go('aptEstimateView(refGroup,refMonths,[refGroup])').includes('오래된 가격'));
assert.equal(go('aptEstimate(refGroup,[refMonths[0],{...refMonths[1],status:"previous"}],[refGroup])'),null);
ctx.proxyGroup={...ctx.refGroup,values:{}};
ctx.proxyPeers=[ctx.proxyGroup,...[80,88].map(area=>({...ctx.refGroup,area:String(area),values:{"202610":{status:"ok",count:3,median:area*500}}}))];
assert.equal(go('aptEstimate(proxyGroup,refMonths,proxyPeers).price'),42000);
assert.equal(go('aptEstimate(proxyGroup,refMonths,proxyPeers.slice(0,2))'),null);
assert.equal(go('aptEstimate(proxyGroup,refMonths,proxyPeers.map((x,i)=>i===2?{...x,lot:"999"}:x))'),null);
assert.equal(go('aptEstimate(proxyGroup,refMonths,proxyPeers.map((x,i)=>i?{...x,values:{"202601":{status:"ok",count:3,median:42000}}}:x))'),null);
assert.ok(go('aptEstimateView(proxyGroup,refMonths,proxyPeers)').includes('검증된 예측구간 아님'));
console.log("Apartment reference: observed, stale, proxy, missing and boundary checks OK");

ctx.pooledFixture={version:1,throughMonth:"202610",attemptAt:new Date().toISOString(),regions:Object.fromEntries(["31110","31140","31170","31200","31710"].map(c=>[c,{status:"ok",observedAt:new Date().toISOString(),groups:[]}]))};
ctx.pooledFixture.regions["31200"].observedAt=ctx.pooledFixture.attemptAt;
for(const r of Object.values(ctx.pooledFixture.regions))r.observedAt=ctx.pooledFixture.attemptAt;
ctx.pooledFixture.regions["31200"].groups=[{dong:ctx.refGroup.dong,lot:ctx.refGroup.lot,name:ctx.refGroup.name,buildYear:ctx.refGroup.buildYear,area:ctx.refGroup.area,window:3,fromMonth:"202608",throughMonth:"202610",lastTradeMonth:"202610",activeMonths:2,count:5,medianManwon:42000}];
ctx.pooledMonths=[{month:"202608",status:"ok",aptGroups:{groups:[]}},{month:"202609",status:"ok",aptGroups:{groups:[{...ctx.refGroup,count:2,validCount:2,medianManwon:null}]}},{month:"202610",status:"ok",aptGroups:{groups:[{...ctx.refGroup,count:3,validCount:3,medianManwon:42000}]}}];
assert.equal(go('validAptPooled(pooledFixture)'),true);
assert.equal(go('aptPooledMap(pooledMonths,pooledFixture,"31200").size'),1);
assert.ok(go('aptPooledView(refGroup,refMonths,[refGroup],aptPooledMap(pooledMonths,pooledFixture,"31200"))').includes('3개월 누적 실거래 참고가격'));
assert.equal(go('aptPooledMap(pooledMonths,{...pooledFixture,throughMonth:"202609"},"31200").size'),0);
assert.equal(go('aptPooledMap(pooledMonths.map(r=>r.month==="202609"?{...r,status:"previous"}:r),pooledFixture,"31200").size'),0);
assert.equal(go('aptPooledMap(pooledMonths.map(r=>r.month==="202609"?{...r,aptGroups:{groups:[]}}:r),pooledFixture,"31200").size'),0);
assert.equal(go('aptPooledMap(pooledMonths.map(r=>r.month==="202610"?{...r,aptGroups:{groups:r.aptGroups.groups.map(g=>({...g,validCount:2}))}}:r),pooledFixture,"31200").size'),0);
go('pooledFixture.regions["31200"].groups[0].count=4');
assert.equal(go('validAptPooled(pooledFixture)'),false);
console.log("Pooled price display and sample guard OK");

ctx.aptBackup=JSON.parse(go('JSON.stringify(backupData())'));ctx.aptBackup.aptWatch=[go('aptWatchId(refGroup,"31200")')];
assert.equal(go('validBackup(aptBackup)'),true);
go('mergeBackup(aptBackup)');assert.equal(go('aptWatch.has(aptBackup.aptWatch[0])'),true);
ctx.legacyBackup={...ctx.aptBackup};delete ctx.legacyBackup.aptWatch;assert.equal(go('validBackup(legacyBackup)'),true);go('mergeBackup(legacyBackup)');assert.equal(go('aptWatch.has(aptBackup.aptWatch[0])'),true);
assert.equal(go('validBackup({...aptBackup,aptWatch:["bad"]})'),false);
console.log("Apartment watch backup backward compatibility and validation OK");
