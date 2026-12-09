/* =========================================
   BUDDIES SERVICE WORKER
========================================= */

const CACHE_NAME = "buddies-cache-v2";

const APP_FILES = [
  "/form/index.html",
  "/form/index.css",
  "/form/index.js",
  "/buddies-manifest.json",
  "/icons/icon-192.png",
  "/icons/icon-512.png",
];

/* =========================================
   INSTALL
========================================= */

self.addEventListener("install", (event) => {
  event.waitUntil(
    (async () => {
      const cache = await caches.open(CACHE_NAME);

      // Cache available files without allowing
      // one missing optional file to break installation.

      await Promise.allSettled(
        APP_FILES.map(async (file) => {
          try {
            const response = await fetch(file);

            if (response.ok) {
              await cache.put(file, response);
            }
          } catch (error) {
            console.warn("Could not cache:", file, error);
          }
        }),
      );

      await self.skipWaiting();
    })(),
  );
});

/* =========================================
   ACTIVATE
========================================= */

self.addEventListener("activate", (event) => {
  event.waitUntil(
    (async () => {
      const cacheNames = await caches.keys();

      await Promise.all(
        cacheNames.map((cacheName) => {
          if (
            cacheName.startsWith("buddies-cache-") &&
            cacheName !== CACHE_NAME
          ) {
            return caches.delete(cacheName);
          }
        }),
      );

      await self.clients.claim();
    })(),
  );
});

/* =========================================
   FETCH
========================================= */

self.addEventListener("fetch", (event) => {
  const request = event.request;

  const url = new URL(request.url);

  // Never cache API requests.
  if (
    url.origin !== self.location.origin ||
    url.pathname.includes("/api/") ||
    request.method !== "GET"
  ) {
    return;
  }

  event.respondWith(
    (async () => {
      try {
        const response = await fetch(request);

        if (response.ok) {
          const cache = await caches.open(CACHE_NAME);

          cache.put(request, response.clone());
        }

        return response;
      } catch (error) {
        const cached = await caches.match(request);

        if (cached) {
          return cached;
        }

        if (request.mode === "navigate") {
          const fallback = await caches.match("/form/index.html");

          if (fallback) {
            return fallback;
          }
        }

        return new Response("You are currently offline.", {
          status: 503,
          headers: {
            "Content-Type": "text/plain",
          },
        });
      }
    })(),
  );
});
