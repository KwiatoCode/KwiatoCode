// Each release gets its own bucket. Never persist arbitrary routes, exports or API calls.
const prefix = 'athlete-progress-static-';
const cacheName = prefix + RELEASE;
const absolute = (url) => new URL(url, self.registration.scope).href;
const urls = new Map(Object.entries(FILES).map(([k, hash]) => [absolute(k), hash]));

async function verified(url) {
  const response = await fetch(url, {
    cache: 'no-store',
    redirect: 'error',
    credentials: 'same-origin',
  });
  if (!response.ok) throw Error('Asset unavailable');
  const bytes = await response.clone().arrayBuffer();
  const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
  const hash = Array.from(digest, (b) => b.toString(16).padStart(2, '0')).join('');
  if (hash !== urls.get(url)) throw Error('Inconsistent release');
  return response;
}
self.addEventListener('install', (event) =>
  event.waitUntil(
    (async () => {
      const entries = await Promise.all([...urls.keys()].map(async (url) => [url, await verified(url)]));
      const cache = await caches.open(cacheName);
      await Promise.all(entries.map(([url, response]) => cache.put(url, response)));
      // Wait for closed clients, or a deliberate request after the writer is idle.
    })(),
  ),
);
self.addEventListener('message', (event) => {
  if (event.data === 'ACTIVATE') event.waitUntil(self.skipWaiting());
  if (event.data === 'VERSION') event.ports[0]?.postMessage(RELEASE);
});
self.addEventListener('activate', (event) =>
  event.waitUntil(
    (async () => {
      const keys = await caches.keys();
      await Promise.all(
        keys.filter((k) => k.startsWith(prefix) && k !== cacheName).map((k) => caches.delete(k)),
      );
      await self.clients.claim();
    })(),
  ),
);
self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== location.origin) return;
  const url = req.mode === 'navigate' ? absolute('./index.html') : req.url;
  if (!urls.has(url)) return;
  event.respondWith(
    (async () => {
      try {
        const cache = await caches.open(cacheName);
        const cached = await cache.match(url);
        if (cached) return cached;
        const fresh = await verified(url);
        await cache.put(url, fresh.clone()).catch(() => {});
        return fresh;
      } catch {
        if (req.mode === 'navigate')
          return new Response(
            '<!doctype html><html lang="pl"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Athlete Progress</title><body style="font:18px system-ui;padding:20px"><h1>Athlete Progress</h1>Połącz się z siecią i otwórz aplikację ponownie. Nie usuwaj danych przeglądarki.<p><a href="./">Spróbuj ponownie</a></p></body></html>',
            { headers: { 'Content-Type': 'text/html;charset=utf-8' } },
          );
        return Response.error();
      }
    })(),
  );
});
