/* Offline support: keeps the app, its documents and the trip PDF on the phone. */
const P='trip-__FOLD__-',V=P+'__BUILD__',MEDIA=P+'media';
const CORE=__CORE__;
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(c=>Promise.all(CORE.map(u=>c.add(new Request(u,{cache:'reload'})).catch(()=>{})))).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith(P)&&k!==V&&k!==MEDIA).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
const fresh=/(\/|index\.html|sa\.js|\.pdf)$/;
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET')return;const u=new URL(r.url);
 if(u.pathname.includes('/storage/v1/object/public/')){e.respondWith(caches.open(MEDIA).then(async c=>{const hit=await c.match(r);if(hit)return hit;const res=await fetch(r);if(res.ok)c.put(r,res.clone());return res}));return}
 if(u.origin!==location.origin)return;
 const key=r.mode==='navigate'?new URL('index.html',self.registration.scope).href:u.origin+u.pathname;
 if(r.mode==='navigate'||fresh.test(u.pathname)){e.respondWith(fetch(r.mode==='navigate'?new Request(r.url,{cache:'no-cache',credentials:'same-origin'}):new Request(r,{cache:'no-cache'})).then(res=>{if(res.ok){const cl=res.clone();caches.open(V).then(c=>c.put(key,cl))}return res}).catch(()=>caches.match(key,{ignoreSearch:true}).then(h=>h||caches.match(r))));return}
 e.respondWith(caches.match(key,{ignoreSearch:true}).then(h=>h||fetch(r).then(res=>{if(res.ok){const cl=res.clone();caches.open(V).then(c=>c.put(key,cl))}return res})))});
