// Keeps the app working offline. Online, it always serves the newest files,
// except the large dictionary, which comes from the cache once stored.
// Raise the number in CACHE when data/words.json changes.
const CACHE = "capcode-1";
const FILES = ["./", "style.css", "tools.js", "app.js", "vendor/qrcode.js", "data/words.json", "manifest.webmanifest", "icons/icon-180.png", "icons/icon-192.png", "icons/icon-512.png"];

self.addEventListener("install", e => e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting())));
self.addEventListener("activate", e => e.waitUntil(
  caches.keys().then(keys => Promise.all(keys.filter(k => k.startsWith("capcode-") && k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())));

self.addEventListener("fetch", e => {
  const { request } = e;
  if (request.method !== "GET" || new URL(request.url).origin !== location.origin) return;
  e.respondWith((async () => {
    const cache = await caches.open(CACHE);
    const stored = await cache.match(request, { ignoreSearch: true });
    if (stored && request.url.endsWith("words.json")) return stored;
    try {
      const fresh = await fetch(request);
      if (fresh.ok) e.waitUntil(cache.put(request, fresh.clone()));
      return fresh;
    } catch (err) {
      if (stored) return stored;
      throw err;
    }
  })());
});
