// Service worker: app start ook zonder bereik (bv. in de supermarkt).
const CACHE = "lijstjes-v2"; // zelfde naam: de bestaande opslag blijft bewaard
// "index.html" staat er bewust niet bij: Cloudflare stuurt dat door naar "/", en een doorgestuurde pagina mag offline niet als startpagina dienen.
const SHELL = ["./", "firebase-config.js", "manifest.webmanifest", "icon-192.png", "icon-512.png", "icon-180.png", "badge.png"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k))))
    // Oude losse kopieen van de pagina opruimen (index.html en adressen als ?todo=...).
    .then(() => caches.open(CACHE)).then(c => c.keys().then(rs => Promise.all(rs.filter(r => { const u = new URL(r.url); return u.origin === location.origin && (u.search || u.pathname.endsWith("/index.html")); }).map(r => c.delete(r)))))
    .then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET") return;
  const sdk = url.hostname === "www.gstatic.com" && url.pathname.startsWith("/firebasejs/");
  if (sdk) {
    // Firebase SDK: versie staat in de URL, dus cache eerst.
    e.respondWith(caches.match(e.request).then(hit => hit || fetch(e.request).then(res => {
      const copy = res.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); return res;
    })));
  } else if (url.origin === location.origin && !/^\/(__|api)\//.test(url.pathname)) {
    // Eigen bestanden: eerst netwerk (zodat updates direct binnenkomen), anders cache.
    // Bij heel slecht bereik niet blijven wachten: na 2,5 seconden de opgeslagen versie tonen.
    // Het netwerkverzoek loopt dan op de achtergrond door en werkt de cache bij voor de volgende keer.
    const page = e.request.mode === "navigate" || url.pathname.endsWith("/") || url.pathname.endsWith(".html");
    // De pagina wordt altijd onder een vast adres bewaard, ook als hij via een melding met ?todo=... is geopend.
    const key = page ? new URL("./", self.registration.scope).href : e.request;
    const net = fetch(e.request, {cache:"no-cache"}).then(res => {
      if (res.ok && !res.redirected) { const copy = res.clone(); caches.open(CACHE).then(c => c.put(key, copy)); }
      return res;
    });
    e.waitUntil(net.catch(() => {}));
    const cached = () => caches.match(key);
    const slow = new Promise(res => setTimeout(res, 2500)).then(cached).then(hit => hit || net);
    // Alleen de app zelf (de pagina) wacht kort op internet; de rest (config, icoontjes) komt direct uit de cache.
    if (!page) { e.respondWith(caches.match(e.request).then(hit => hit || net)); return; }
    e.respondWith(Promise.race([net, slow]).catch(() => cached()).then(r => r || net));
  }
});

// Pushmelding (via /api/push): bv. "Anne is gaan winkelen". Tik opent de app en gaat meteen meekijken.
self.addEventListener("push", e => {
  let m = {}; try { m = e.data ? e.data.json() : {}; } catch { m = {tekst:e.data ? e.data.text() : ""}; }
  e.waitUntil(self.registration.showNotification(String(m.titel || "Lijstjes").slice(0, 120), {
    body:String(m.tekst || "").slice(0, 240), tag:m.tag || "lijstjes", renotify:true,
    icon:"icon-192.png", badge:"badge.png", // badge: wit silhouet op transparant, Android kleurt het zelf in de statusbalk
    // Knoppen onder de melding, bv. {actie:"afronden", titel:"Ronde afronden", url:"./?afronden=1"} (voor de herinnering na 30 minuten).
    actions:(Array.isArray(m.acties) ? m.acties : []).slice(0, 2).map(a => ({action:String(a.actie), title:String(a.titel)})),
    data:{url:m.url || "./", acties:Object.fromEntries((Array.isArray(m.acties) ? m.acties : []).map(a => [String(a.actie), String(a.url || "./")]))}
  }));
});
self.addEventListener("notificationclick", e => {
  e.notification.close();
  const d = e.notification.data || {}, doel = new URL((e.action && d.acties && d.acties[e.action]) || d.url || "./", self.registration.scope).href;
  e.waitUntil(self.clients.matchAll({type:"window", includeUncontrolled:true}).then(ws => {
    const w = ws.find(c => c.url.startsWith(self.registration.scope));
    if (w) return w.navigate(doel).then(c => (c || w).focus()).catch(() => w.focus());
    return self.clients.openWindow(doel);
  }));
});
