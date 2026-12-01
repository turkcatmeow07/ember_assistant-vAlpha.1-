/* EMBER PWA shell: never cache chat, API responses, credentials or private data. */
"use strict";
self.addEventListener("install", (event) => { event.waitUntil(self.skipWaiting()); });
self.addEventListener("activate", (event) => { event.waitUntil(self.clients.claim()); });
self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;
  event.respondWith(fetch(request, { cache: "no-store" }).catch(() => {
    if (request.mode === "navigate") {
      return new Response(`<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#05090d"><title>EMBER çevrimdışı</title><body style="margin:0;background:#05090d;color:#d9e8ee;font:16px system-ui;display:grid;min-height:100vh;place-items:center"><main style="max-width:28rem;padding:2rem"><h1>EMBER bağlantısı yok</h1><p>Bilgisayar kapalı, uyku modunda, internete bağlı değil veya Tailscale erişimi kesilmiş olabilir.</p><p>Bu ekranda sohbet ve özel veriler çevrimdışı önbellekten gösterilmez.</p></main></body></html>`, { status: 503, headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" } });
    }
    return Response.error();
  }));
});
