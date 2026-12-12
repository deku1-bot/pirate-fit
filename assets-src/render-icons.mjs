// Renders app icons and splash screens from mark.svg using headless Chrome (no npm deps).
// Usage: node assets-src/render-icons.mjs   (run from the gym-log folder)
import { spawn } from 'node:child_process';
import { readFileSync, writeFileSync, mkdirSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const CHROME = process.env.CHROME || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const mark = readFileSync(new URL('./mark.svg', import.meta.url), 'utf8').replace(/<!--.*?-->/gs, '');
const sea = `<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0a2c48"/><stop offset=".6" stop-color="#0e3a5c"/><stop offset="1" stop-color="#17608f"/></linearGradient></defs>
<rect width="1024" height="1024" fill="url(#g)"/>
<path d="M0 860q64-40 128 0t128 0 128 0 128 0 128 0 128 0 128 0 128 0V1024H0z" fill="#ffffff" opacity=".08"/>
<path d="M0 930q64-40 128 0t128 0 128 0 128 0 128 0 128 0 128 0 128 0V1024H0z" fill="#ffffff" opacity=".1"/>`;
const svg = (bg, scale) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024">${bg ? sea : ''}<g transform="translate(512 512) scale(${scale}) translate(-512 -512)">${mark}</g></svg>`;
const splash = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024"><rect width="1024" height="1024" fill="#0e3a5c"/><g transform="translate(512 512) scale(.3) translate(-512 -512)">${mark}</g></svg>`;

const jobs = [
  ['www/icons/icon-192.png', 192, svg(true, .92)],
  ['www/icons/icon-512.png', 512, svg(true, .92)],
  ['www/icons/maskable-512.png', 512, svg(true, .7)],
  ['assets/icon-only.png', 1024, svg(true, .92)],
  ['assets/icon-foreground.png', 1024, svg(false, .62)],
  ['assets/icon-background.png', 1024, `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024">${sea}</svg>`],
  ['assets/splash.png', 2732, splash],
  ['assets/splash-dark.png', 2732, splash],
];

const prof = join(tmpdir(), 'gymlog-icons-' + Date.now());
const port = 9400 + Math.floor(Math.random() * 400);
const chrome = spawn(CHROME, ['--headless=new', `--remote-debugging-port=${port}`, '--user-data-dir=' + prof, '--no-first-run', 'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));
let tgt;
for (let i = 0; i < 60 && !tgt; i++) { try { tgt = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(t => t.type === 'page'); } catch { } if (!tgt) await sleep(250); }
const ws = new WebSocket(tgt.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
let id = 0; const cbs = {};
ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id && cbs[d.id]) { cbs[d.id](d); delete cbs[d.id]; } };
const cdp = (method, params = {}) => new Promise(r => { const i = ++id; cbs[i] = r; ws.send(JSON.stringify({ id: i, method, params })); });
await cdp('Page.enable');
await cdp('Emulation.setDefaultBackgroundColorOverride', { color: { r: 0, g: 0, b: 0, a: 0 } });
for (const [out, size, s] of jobs) {
  await cdp('Emulation.setDeviceMetricsOverride', { width: size, height: size, deviceScaleFactor: 1, mobile: false });
  const html = `<!doctype html><html><head><style>html,body{margin:0;background:transparent}svg{display:block;width:${size}px;height:${size}px}</style></head><body>${s}</body></html>`;
  await cdp('Page.navigate', { url: 'data:text/html;base64,' + Buffer.from(html).toString('base64') });
  await sleep(400);
  const r = await cdp('Page.captureScreenshot', { format: 'png', clip: { x: 0, y: 0, width: size, height: size, scale: 1 } });
  mkdirSync(out.split('/').slice(0, -1).join('/'), { recursive: true });
  writeFileSync(out, Buffer.from(r.result.data, 'base64'));
  console.log('wrote', out);
}
ws.close(); chrome.kill(); await sleep(500);
try { rmSync(prof, { recursive: true, force: true }); } catch { }
process.exit(0);
