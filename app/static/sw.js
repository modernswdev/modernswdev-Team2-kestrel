// AI-assisted: written by Claude (Anthropic) at Daniel Cronin's direction and reviewed by him.
// PawLink service worker. Its fetch handler makes the app installable, and it
// caches the static files (styles, icons) so the app shell loads instantly.
// Pages always come from the network: they show each visitor's own data.
// Bump the version whenever a file in SHELL changes, or installed apps keep the old copy
const CACHE = "pawlink-static-v4";
const SHELL = [
  "/static/css/pico.min.css",
  "/static/css/pawlink.css",
  "/static/js/pawlink.js",
  "/static/icons/icon.svg",
  "/static/icons/icon-192.png",
  "/static/manifest.json",
];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(SHELL)));
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  // Drop caches from older versions of this file
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((key) => key !== CACHE).map((key) => caches.delete(key)))
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  if (event.request.method !== "GET" || url.origin !== self.location.origin || !url.pathname.startsWith("/static/")) {
    return; // let the browser fetch pages and form posts normally
  }
  event.respondWith(
    caches.match(event.request).then((cached) => cached || fetch(event.request))
  );
});
