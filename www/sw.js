/* Offline cache for the installable web version. Bump CACHE when files change. */
const CACHE = 'gymlog-v11';
const AVATARS = ['luffy','zoro','sanji','nami','robin','ace','sabo','shanks','blackbeard','dragon','bartolomeo','loki','law','kid','yamato',
  'jinbe','doflamingo','katakuri','mihawk','crocodile','whitebeard','roger','garp','rayleigh','hancock','marco','enel','aokiji','akainu','kizaru',
  'fujitora','greenbull','buggy','perona','rebecca','kuma','sengoku','shirahoshi','vivi','yasopp'].map(n => 'img/av/' + n + '.webp');
const THEMES = ['luffy','zoro','sanji','shanks','mihawk','ace','sabo','law','buggy','usopp','loki','brook','doflamingo']
  .flatMap(t => ['log', 'progress', 'me'].map(k => 'img/theme/' + t + '-' + k + '.webp'));
const FILES = ['./', 'index.html', 'manifest.webmanifest', 'icons/icon-192.png', 'icons/icon-512.png', 'icons/maskable-512.png', 'icons/mark.png', 'icons/apple-touch-icon.png',
  'img/hero-crew.webp', 'img/hero-active.webp', 'img/hero-progress.webp', 'img/face.webp', ...AVATARS, ...THEMES, 'media/rest.mp3', 'media/complete.mp3', 'media/intro-poster.webp',
  'fonts/Bangers-400.woff2', 'fonts/Barlow-400.woff2', 'fonts/Barlow-500.woff2', 'fonts/Barlow-600.woff2',
  'fonts/BarlowCondensed-600.woff2', 'fonts/BarlowCondensed-700.woff2'];
self.addEventListener('install', e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting())); });
self.addEventListener('activate', e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  /* the intro video streams with range requests: leave it to the network */
  if (e.request.method !== 'GET' || u.origin !== location.origin || u.pathname.endsWith('.mp4')) return;
  /* network first for the page so updates arrive, cache first for everything else */
  if (e.request.mode === 'navigate') {
    e.respondWith(fetch(e.request).then(r => { const c = r.clone(); caches.open(CACHE).then(x => x.put('index.html', c)); return r; }).catch(() => caches.match('index.html')));
    return;
  }
  e.respondWith(caches.match(e.request).then(r => r || fetch(e.request)));
});
