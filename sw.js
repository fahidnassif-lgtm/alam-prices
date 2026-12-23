// Opens the page from the phone's own copy, then refreshes that copy in the background.
// Prices (data.enc.json) and emb.json are never cached here: the page checks them itself.
const C='alam-v1',SCOPE=new URL('./',self.location).href;
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(['./','lib/bd.js'])).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith('alam-')&&x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{const r=e.request;
 if(r.method!=='GET'||!r.url.startsWith(SCOPE)||/(data\.enc|emb|thumbs)\.json/.test(r.url))return;
 const key=r.mode==='navigate'?SCOPE:r.url.split('?')[0];
 const net=fetch(r.url,{cache:'no-cache'}).then(async x=>{if(x.ok){const y=x.clone();await(await caches.open(C)).put(key,y).catch(()=>{})}return x});
 e.waitUntil(net.catch(()=>{}));
 e.respondWith(caches.open(C).then(c=>c.match(key)).then(h=>h||net))});
