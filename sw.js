const CACHE='joan-economy-v1826';
const ROOT=new URL('./',self.location.href);
const shell=['./','./index.html','./manifest.webmanifest','./icon-192.png','./icon-512.png'].map(x=>new URL(x,ROOT).href);
self.addEventListener('install',e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll(shell))));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('joan-economy-')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{
 const r=e.request,u=new URL(r.url);
 if(r.method!=='GET'||u.origin!==ROOT.origin||!u.pathname.startsWith(ROOT.pathname))return;
 // Data must use network; page uses validated localStorage snapshot on failure.
 if(u.pathname.endsWith('/data/latest.json')||u.pathname.endsWith('/data/breaking.json'))return;
 if(r.mode==='navigate')e.respondWith(fetch(r).then(async response=>{if(response.ok){try{const c=await caches.open(CACHE);await c.put(shell[1],response.clone())}catch(e){}return response}return (await caches.match(shell[1]))||response}).catch(()=>caches.match(shell[1])));
 else if(shell.includes(u.href))e.respondWith(fetch(r).catch(()=>caches.match(r)));
});