/* Partitura PWA — service worker: cache do app shell + vista de partitura offline */
const CACHE = 'partitura-v1';
const SHELL = [
  './',
  './index.html',
  './styles.css',
  './app.js',
  './manifest.json'
];

self.addEventListener('install', function (event) {
  event.waitUntil(
    caches.open(CACHE).then(function (cache) { return cache.addAll(SHELL); })
  );
  self.skipWaiting();
});

self.addEventListener('activate', function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.filter(function (k) { return k !== CACHE; })
        .map(function (k) { return caches.delete(k); }));
    })
  );
  self.clients.claim();
});

self.addEventListener('fetch', function (event) {
  const url = new URL(event.request.url);
  // Nunca cachear upload nem API de separação (POST/processamento).
  if (event.request.method !== 'GET') return;
  if (url.pathname.indexOf('/api/') !== -1) return;
  event.respondWith(
    caches.match(event.request).then(function (cached) {
      if (cached) return cached;
      return fetch(event.request).then(function (resp) {
        // Cachear só o shell e partituras (MusicXML/PDF) já baixadas.
        if (resp.ok && (url.pathname.endsWith('.xml') || url.pathname.endsWith('.pdf'))) {
          const copy = resp.clone();
          caches.open(CACHE).then(function (cache) { cache.put(event.request, copy); });
        }
        return resp;
      }).catch(function () {
        return caches.match('./index.html');
      });
    })
  );
});
