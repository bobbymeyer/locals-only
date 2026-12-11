// Which keyboard keys make the placeholder fighter jump / attack in the web build? Usage: node scripts/probe_keys.mjs <web-dir>
// Walks to the level (flow build: title -> select -> level), then taps each key and reports the fighter's vertical shift and sprite change.
import { chromium } from 'playwright';
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
const dir = path.resolve(process.argv[2] || 'build/web-debug');
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.zip': 'application/zip', '.wasm': 'application/wasm' };
const srv = http.createServer((q, r) => {
  const f = path.join(dir, q.url.split('?')[0] === '/' ? 'index.html' : q.url.split('?')[0]);
  if (!f.startsWith(dir) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r);
}).listen(0);
await new Promise(r => srv.on('listening', r));
const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 960, height: 720 } });
await pg.goto(`http://127.0.0.1:${srv.address().port}/`); await pg.waitForTimeout(6000);
const press = async (k, ms = 80) => { await pg.keyboard.down(k); await pg.waitForTimeout(ms); await pg.keyboard.up(k); };
for (let i = 0; i < 3; i++) { await press('Enter', 400); await pg.waitForTimeout(1500); }
await pg.waitForTimeout(3000);
const feet = async () => {
  const buf = await pg.locator('canvas').screenshot();
  return pg.evaluate(async b64 => {
    const img = await createImageBitmap(await (await fetch('data:image/png;base64,' + b64)).blob());
    const c = new OffscreenCanvas(img.width, img.height), x = c.getContext('2d'); x.drawImage(img, 0, 0);
    const d = x.getImageData(0, 0, img.width, img.height).data; let top = 1e9, bot = -1, n = 0;
    for (let y = 0; y < img.height; y++) for (let xx = 0; xx < img.width; xx++) { const i = (y * img.width + xx) * 4; if (d[i] > 240 && d[i + 1] < 20 && d[i + 2] > 240) { top = Math.min(top, y); bot = Math.max(bot, y); n++; } }
    return { top, bot, n };
  }, buf.toString('base64'));
};
const base = await feet(); console.log('base', JSON.stringify(base));
for (const k of ['a', 's', 'd', 'z', 'x', 'c', 'Space', 'Shift', 'Control', 'Alt', 'f', 'q', 'e']) {
  await pg.waitForTimeout(800); const b0 = await feet(); await press(k); await pg.waitForTimeout(120); const b1 = await feet(); await pg.waitForTimeout(100); const b2 = await feet();
  console.log(k.padEnd(8), 'dy', b1.top - b0.top, b2.top - b0.top, 'pixels', b0.n, b1.n, b2.n);
}
await b.close(); srv.close();
