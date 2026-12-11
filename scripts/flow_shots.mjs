// Flow driver: serves a build, loads it fresh, sends keys one at a time with a canvas screenshot after each.
// Usage: node scripts/flow_shots.mjs <web-dir> <out-prefix> <key[:waitMs]>,...   (screenshots <prefix>-NN-<key>.png)
import { chromium } from 'playwright';
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
const dir = path.resolve(process.argv[2]), prefix = process.argv[3], steps = (process.argv[4] || '').split(',').filter(Boolean);
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.zip': 'application/zip', '.wasm': 'application/wasm' };
const srv = http.createServer((q, r) => {
  const f = path.join(dir, q.url.split('?')[0] === '/' ? 'index.html' : q.url.split('?')[0]);
  if (!f.startsWith(dir) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r);
}).listen(0);
await new Promise(r => srv.on('listening', r));
const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 960, height: 720 } });
const log = []; pg.on('console', m => log.push(`${m.type()}: ${m.text()}`)); pg.on('pageerror', e => log.push('pageerror: ' + e.message));
await pg.goto(`http://127.0.0.1:${srv.address().port}/`); await pg.waitForTimeout(6000);
const shot = n => pg.locator('canvas').screenshot({ path: `${prefix}-${n}.png` });
await shot('00-load');
let i = 1;
for (const s of steps) {
  const [k, w] = s.split(':'); const n = String(i++).padStart(2, '0');
  if (k === 'wait') await pg.waitForTimeout(+w || 1000);
  else { await pg.keyboard.down(k); await pg.waitForTimeout(+(process.env.HOLD || 150)); await pg.keyboard.up(k); await pg.waitForTimeout(+w || 1500); }
  await shot(`${n}-${k}`);
}
fs.writeFileSync(`${prefix}-console.log`, log.join('\n') + '\n');
await b.close(); srv.close();
