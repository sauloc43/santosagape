// Santos Agape — service worker
// Páginas: busca na rede primeiro (o Evangelho muda todo dia) e usa a cópia guardada sem internet.
// Demais arquivos do site (Bíblia, ícones, scripts): usa a cópia guardada e atualiza em segundo plano.
const VERSAO = "sa-v3";
const BASICOS = ["./", "index.html", "app.html", "politica.html", "instalar.html", "livros.js", "oracoes.js",
  "manifest.webmanifest", "icons/icon-192.png", "icons/icon-512.png"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(VERSAO).then(c => c.addAll(BASICOS)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(caches.keys()
    .then(ks => Promise.all(ks.filter(k => k !== VERSAO).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", e => {
  const req = e.request;
  const url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== location.origin) return; // mural (Supabase) e fontes passam direto

  if (req.mode === "navigate") {
    e.respondWith(fetch(req).then(r => {
      const copia = r.clone();
      caches.open(VERSAO).then(c => c.put(req, copia));
      return r;
    }).catch(() => caches.match(req, { ignoreSearch: true }).then(r => r || caches.match("index.html"))));
    return;
  }

  e.respondWith(caches.open(VERSAO).then(c => c.match(req).then(guardado => {
    const rede = fetch(req).then(r => { if (r.ok) c.put(req, r.clone()); return r; }).catch(() => guardado);
    return guardado || rede;
  })));
});
