const CACHE = "crm-moura-v10";
const ASSETS = ["/", "/static/appearance.js", "/static/client-runtime.js", "/static/layout.css", "/manifest.webmanifest", "/icon-192.png", "/icon-512.png"];
self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE).then((cache) => cache.addAll(ASSETS)).catch(() => {})
  );
  self.skipWaiting();
});
self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});
self.addEventListener("fetch", (event) => {
  if (event.request.method !== "GET") return;
  const url=new URL(event.request.url);
  // Cache apenas da interface pública. Nunca API, imagens clínicas ou URLs assinadas.
  if(url.origin!==self.location.origin||url.pathname.startsWith('/api/'))return;
  const navigation=event.request.mode==='navigate'&&url.pathname==='/';
  if(!navigation&&(!ASSETS.includes(url.pathname)||url.search))return;
  const key=navigation?'/':url.pathname;
  // Mostra a interface já instalada imediatamente; a rede desperta em paralelo.
  const update=fetch(event.request).then(async response=>{
    if(response.ok){
      const valid=!navigation||(await response.clone().text()).includes('id="sidebar-brand"');
      if(valid){const cache=await caches.open(CACHE);await cache.put(key,response.clone());}
    }
    return response;
  });
  event.waitUntil(update.then(()=>{},()=>{}));
  event.respondWith(caches.open(CACHE).then(cache=>cache.match(key)).then(cached=>cached||update));
});
/* ── Push Notifications ── */
self.addEventListener("push", (event) => {
  let data = { title: "CRM Moura", body: "Você tem uma notificação.", url: "/" };
  try {
    if (event.data) data = event.data.json();
  } catch (e) {}
  const options = {
    body: data.body,
    icon: "/icon-192.png",
    badge: "/icon-192.png",
    vibrate: [200, 100, 200],
    data: { url: data.url || "/" },
    tag: data.tag || "crm-moura-notif",
  };
  event.waitUntil(self.registration.showNotification(data.title, options));
});
self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const url = (event.notification.data && event.notification.data.url) || "/";
  event.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((clients) => {
      for (const client of clients) {
        if (client.url.includes(self.location.origin) && "focus" in client) {
          client.navigate(url);
          return client.focus();
        }
      }
      if (self.clients.openWindow) return self.clients.openWindow(url);
    })
  );
});
