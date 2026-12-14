/* El temps · service worker
   - Sempre demana primer la versió del servidor (així surt l'última previsió) i la desa.
   - Sense connexió, mostra l'última còpia desada; amb poca cobertura no es queda esperant:
     als 4 segons obre la còpia desada i la nova es desa per a la propera vegada.
   - versio.json no es desa mai: és el que l'app mira per saber si hi ha una previsió més nova. */
const C = 'temps-v1';
const CORE = ['./', 'manifest.webmanifest', 'icon-192.png', 'icon-512.png', 'icon-maskable-512.png', 'apple-touch-icon.png'];
const ARREL = new URL('./', self.location).href;

self.addEventListener('install', e => {
  e.waitUntil(caches.open(C).then(c => c.addAll(CORE)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(k => Promise.all(k.filter(x => x.startsWith('temps-') && x !== C).map(x => caches.delete(x))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  if (req.cache === 'only-if-cached' && req.mode !== 'same-origin') return;
  const url = new URL(req.url);
  if (url.protocol !== 'http:' && url.protocol !== 'https:') return;
  const mateix = url.origin === self.location.origin;
  if (mateix && /\/versio\.json$/.test(url.pathname)) return;
  const pagina = req.mode === 'navigate' && mateix && (url.href.split(/[?#]/)[0] === ARREL || /\/index\.html$/.test(url.pathname));
  /* la pàgina es desa sempre amb la mateixa clau, s'hagi obert com s'hagi obert */
  const clau = pagina ? ARREL : req;

  let desat = null;
  const xarxa = fetch(req, mateix ? { cache: 'no-cache' } : undefined).then(r => {
    if (r.ok || r.type === 'opaque') {
      const cp = r.clone();
      desat = caches.open(C).then(c => c.put(clau, cp)).catch(() => {});
    }
    return r;
  });
  const copia = () => caches.match(clau, { ignoreSearch: true })
    .then(r => r || (req.mode === 'navigate' ? caches.match(ARREL) : undefined));

  if (!pagina) {
    e.respondWith(xarxa.catch(() => copia().then(r => r || Response.error())));
    return;
  }
  e.respondWith(new Promise(ok => {
    let fet = false;
    const respon = r => { if (!fet && r) { fet = true; clearTimeout(t); ok(r); } };
    const t = setTimeout(() => copia().then(respon), 4000);
    xarxa.then(r => (r.ok ? respon(r) : copia().then(c => respon(c || r))),
      () => copia().then(c => respon(c || Response.error())));
  }));
  e.waitUntil(xarxa.then(() => desat, () => {}));
});
