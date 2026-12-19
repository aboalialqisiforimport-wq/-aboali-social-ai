const CACHE_NAME = "aboali-social-ai-v6";
const APP_FILES = [
  "./index.html",
  "./manifest.json",
  "./icons/icon-192.png",
  "./icons/icon-512.png"
];

self.addEventListener("install", event => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then(cache => cache.addAll(APP_FILES))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(
        keys
          .filter(key => key.startsWith("aboali-social-ai-") && key !== CACHE_NAME)
          .map(key => caches.delete(key))
      ))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", event => {
  const request = event.request;
  if (request.method !== "GET") return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  const scopePath = new URL(self.registration.scope).pathname;
  if (!url.pathname.startsWith(scopePath)) return;

  const relativePath = url.pathname.slice(scopePath.length);
  if (!APP_FILES.includes("./" + relativePath)) return;

  event.respondWith(
    caches.open(CACHE_NAME).then(async cache => {
      const cacheKey = new URL(relativePath, self.registration.scope).href;
      const cached = await cache.match(cacheKey);

      const update = fetch(request).then(response => {
        if (response && response.ok) {
          cache.put(cacheKey, response.clone());
        }
        return response;
      }).catch(() => cached);

      return cached || update;
    })
  );
});
