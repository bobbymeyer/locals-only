// Phase 9: records scripted gameplay footage (960x720, no audio) from the Ojai check build with Playwright's video recorder,
// and saves still frames for the image posts. Usage: node scripts/record_social.mjs [build-dir] [out-dir]   (env ROUNDS, default 45)
import { chromium } from 'playwright';
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
const dir = path.resolve(process.argv[2] || 'build/web-flow-ojai'), out = path.resolve(process.argv[3] || 'social/work');
fs.mkdirSync(out, { recursive: true });
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.zip': 'application/zip', '.wasm': 'application/wasm' };
const srv = http.createServer((q, r) => {
  const f = path.join(dir, q.url.split('?')[0] === '/' ? 'index.html' : q.url.split('?')[0]);
  if (!f.startsWith(dir) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r);
}).listen(0);
await new Promise(r => srv.on('listening', r));
const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 960, height: 720 }, recordVideo: { dir: out, size: { width: 960, height: 720 } } });
const pg = await ctx.newPage();
const log = []; pg.on('console', m => log.push(`${m.type()}: ${m.text()}`)); pg.on('pageerror', e => log.push('pageerror: ' + e.message));
await pg.goto(`http://127.0.0.1:${srv.address().port}/`); await pg.waitForTimeout(6000);
const shot = n => pg.locator('canvas').screenshot({ path: path.join(out, `still-${n}.png`) });
const tap = async (k, ms = 120) => { await pg.keyboard.down(k); await pg.waitForTimeout(ms); await pg.keyboard.up(k); await pg.waitForTimeout(110); };
const t0 = Date.now(); const marks = {};
for (let i = 0; i < 4; i++) { if (i === 0) await shot('title'); await tap('Enter', 200); await pg.waitForTimeout(1500); if (i === 1) await shot('select'); }
await tap('a', 200); await pg.waitForTimeout(4000); marks.level = (Date.now() - t0) / 1000;
const ROUNDS = +(process.env.ROUNDS || 45);
for (let round = 0; round < ROUNDS; round++) {
  await pg.keyboard.down('ArrowRight'); await pg.waitForTimeout(500); await pg.keyboard.up('ArrowRight');
  const k = round % 4 < 2 ? 'ArrowUp' : 'ArrowDown';
  await pg.keyboard.down(k); await pg.waitForTimeout(150); await pg.keyboard.up(k);
  for (let i = 0; i < 6; i++) await tap('a');
  if (round % 6 === 3) await shot(`play${String(round).padStart(3, '0')}`);
}
marks.end = (Date.now() - t0) / 1000;
const vid = await pg.video().path(); await ctx.close(); await b.close(); srv.close();
fs.renameSync(vid, path.join(out, 'raw.webm'));
fs.writeFileSync(path.join(out, 'marks.json'), JSON.stringify(marks));
const bad = log.filter(l => /^(error|pageerror)/.test(l)); console.log(bad.length ? 'PROBLEMS:\n' + bad.join('\n') : 'console clean', JSON.stringify(marks));
