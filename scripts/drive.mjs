// Playwright driver for the browser build. Usage: node scripts/drive.mjs <web-dir> [out-prefix]
// Serves the dir, loads it headless, logs console, takes screenshots, sends scripted keys.
import { chromium } from 'playwright';
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
const dir = path.resolve(process.argv[2] || 'build/web'), prefix = process.argv[3] || 'checks/spike';
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.zip': 'application/zip', '.wasm': 'application/wasm' };
const srv = http.createServer((q, r) => {
  const f = path.join(dir, q.url.split('?')[0] === '/' ? 'index.html' : q.url.split('?')[0]);
  if (!f.startsWith(dir) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r);
}).listen(0);
await new Promise(r => srv.on('listening', r));
const url = `http://127.0.0.1:${srv.address().port}/`;
const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 960, height: 720 } });
const log = []; pg.on('console', m => log.push(`${m.type()}: ${m.text()}`)); pg.on('pageerror', e => log.push('pageerror: ' + e.message));
await pg.goto(url); await pg.waitForTimeout(6000);
const shot = async n => { await pg.locator('canvas').screenshot({ path: `${prefix}-${n}.png` }); };
await shot('0-load');
const press = async (k, ms = 200) => { await pg.keyboard.down(k); await pg.waitForTimeout(ms); await pg.keyboard.up(k); await pg.waitForTimeout(300); };
for (const k of (process.env.KEYS || 'Enter').split(',')) { await press(k); await pg.waitForTimeout(1500); }
await shot('1-start');
const hold = async (k, ms, n) => { await pg.keyboard.down(k); await pg.waitForTimeout(ms); await pg.keyboard.up(k); await pg.waitForTimeout(400); await shot(n); };
await hold('ArrowRight', 1500, '2-right');
await hold('ArrowUp', 2500, '3-up');
await hold('ArrowDown', 4000, '4-down');
fs.writeFileSync(`${prefix}-console.log`, log.join('\n') + '\n');
const bad = log.filter(l => /^(error|pageerror)/.test(l) || /An Error Occurred|not understood/.test(l)); console.log(bad.length ? 'PROBLEMS:\n' + bad.join('\n') : 'console clean (no errors)');
await b.close(); srv.close(); process.exit(bad.some(l => !/not understood/.test(l)) ? 1 : 0);
