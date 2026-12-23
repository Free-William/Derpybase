// The app shell works offline; the postbox is never cached (every request to it goes to the network).
var SHELL = 'pocket-shell-1';
var FILES = ['./', 'index.html', 'pocket.css', 'app.js', 'seal.js', 'fakebox.js', 'rows.js', 'demo.json', 'manifest.webmanifest', 'icon.svg', 'icon-192.png', 'icon-512.png'];
self.addEventListener('install', function (e) { e.waitUntil(caches.open(SHELL).then(function (c) { return c.addAll(FILES); })); self.skipWaiting(); });
self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (ks) { return Promise.all(ks.filter(function (k) { return k !== SHELL; }).map(function (k) { return caches.delete(k); })); }));
  self.clients.claim();
});
self.addEventListener('fetch', function (e) {
  if (new URL(e.request.url).origin !== location.origin || e.request.method !== 'GET') return;
  e.respondWith(fetch(e.request).then(function (r) { if (r.ok) { var c = r.clone(); caches.open(SHELL).then(function (s) { s.put(e.request, c); }); } return r; })
    .catch(function () { return caches.match(e.request); }));
});
