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
for(const tab of ['홈','뉴스','국내주식','일정','보관함']){
 go('changeTab('+JSON.stringify(tab)+')');assert.ok(els.get('content').innerHTML.includes('<section>'));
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
go('changeTab("홈");setPeriod(90)');assert.ok(els.get('content').innerHTML.includes('90일'));
console.log('UI regression: five tabs, prior snapshot, offline stub, HTML escaping, unsafe URL, watchlist, filters and chart control OK');

ctx.sample.economicCalendar=[{title:'CPI test',label:'물가',importance:'높음',scheduledAt:'2026-12-15T22:30:00+09:00',status:'scheduled',source:'BLS',sourceUrl:'https://www.bls.gov/'}];go('changeTab("일정")');assert.ok(els.get('content').innerHTML.includes('실제값/이전값 미연결'));assert.ok(els.get('content').innerHTML.includes('CPI test'));console.log('Calendar DOM regression OK');
