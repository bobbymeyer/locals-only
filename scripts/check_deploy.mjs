// Phase 8 check: serve build/web under /locals-only/ (as Pages and the bobbymeyer.com proxy do) with a
// case-SENSITIVE file lookup (macOS is not, GitHub's Linux runners are), load it headless and require a clean console
// and no 404s. Usage: node scripts/check_deploy.mjs [dir]
import { chromium } from 'playwright';
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
const dir = path.resolve(process.argv[2] || 'build/web'), BASE = '/locals-only/';
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.zip': 'application/zip', '.wasm': 'application/wasm' };
function exactCase(rel) {  // walk segment by segment, listing the directory, so 'Game.zip' never matches 'game.zip'
  let cur = dir;
  for (const seg of rel.split('/').filter(Boolean)) {
    if (!fs.existsSync(cur) || !fs.statSync(cur).isDirectory() || !fs.readdirSync(cur).includes(seg)) return null;
    cur = path.join(cur, seg);
  }
  return fs.statSync(cur).isDirectory() ? exactCase(rel + '/index.html') : cur;
}
const misses = [];
const srv = http.createServer((q, r) => {
  const u = decodeURIComponent(q.url.split('?')[0]);
  const f = u.startsWith(BASE) ? exactCase(u.slice(BASE.length)) : null;
  if (!f) { misses.push(u); r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r);
}).listen(0);
await new Promise(r => srv.on('listening', r));
const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 960, height: 720 } });
const log = []; pg.on('console', m => log.push(`${m.type()}: ${m.text()}`)); pg.on('pageerror', e => log.push('pageerror: ' + e.message));
await pg.goto(`http://127.0.0.1:${srv.address().port}${BASE}`); await pg.waitForTimeout(6000);
const bad = log.filter(l => /^(error|pageerror)/.test(l) || /An Error Occurred/.test(l));
const painted = await pg.evaluate(() => { const c = document.querySelector('canvas'); return !!c && c.width > 0; });
await b.close(); srv.close();
if (misses.length) console.log('404s:', misses);
if (bad.length) console.log('console problems:', bad);
if (!painted) console.log('no canvas');
if (misses.length || bad.length || !painted) { console.log('check_deploy: FAIL'); process.exit(1); }
console.log('check_deploy: served under ' + BASE + ' with exact-case lookup, no 404s, console clean');
