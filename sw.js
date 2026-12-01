const C="english-v12",A="english-audio";
self.addEventListener("install",e=>{self.skipWaiting()});
/* на этом адресе могут жить и другие приложения: удаляем только свои старые кэши */
self.addEventListener("activate",e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>/^english-v\d+$/.test(x)&&x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim()))});
/* записи голоса: сначала из кэша (файлы большие, меняются только вместе с ?v=); старую версию того же файла убираем */
async function audio(q){
  const c=await caches.open(A),m=await c.match(q);if(m)return m;
  const r=await fetch(q);
  if(r.ok){const p=new URL(q.url).pathname;for(const k of await c.keys())if(new URL(k.url).pathname===p)await c.delete(k);await c.put(q,r.clone()).catch(()=>{})}
  return r}
self.addEventListener("fetch",e=>{
  if(e.request.method!=="GET")return;
  const u=new URL(e.request.url);
  if(u.origin===location.origin&&/\/audio\/[^/]+\.bin$/.test(u.pathname)){e.respondWith(audio(e.request));return}
  e.respondWith(fetch(e.request).then(r=>{if(r.ok||r.type==="opaque"){const c=r.clone();caches.open(C).then(x=>x.put(e.request,c))}return r}).catch(()=>caches.match(e.request).then(m=>m||(e.request.mode==="navigate"?caches.match("./").then(h=>h||caches.match("index.html")):Response.error()))));
});
