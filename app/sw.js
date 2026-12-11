// Nätet först (data uppdateras varje natt), cachen när nätet saknas. Höj VERSION vid ändring av appfilerna.
const VERSION = 'helgen-v3';
const FILES = ['./', 'index.html', 'styles.css', 'app.js', 'config.js', 'manifest.webmanifest', 'icons/icon.svg', 'fonts/fonts.css', 'fonts/BricolageGrotesque.woff2', 'fonts/Figtree.woff2', 'vendor/phosphor/regular.css', 'vendor/phosphor/fill.css', 'vendor/phosphor/Phosphor.woff2', 'vendor/phosphor/Phosphor-Fill.woff2'];
self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(FILES)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(k => Promise.all(k.filter(x => x !== VERSION).map(x => caches.delete(x)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET' || new URL(e.request.url).origin !== location.origin) return;
  e.respondWith(fetch(new Request(e.request, { cache: 'no-cache' })).then(res => {
    if (res.ok) { const copy = res.clone(); caches.open(VERSION).then(c => c.put(e.request, copy)); }
    return res;
  }).catch(() => caches.match(e.request)));
});
