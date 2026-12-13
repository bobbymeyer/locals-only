// Phase 7 check: loads the Ojai check build (real level, invincible Sterling), walks right fighting with scripted keys, reads the OJAI log lines.
// Passes when the console is clean, the camera reaches the boss screen, every enemy type appears, and the Broker appears and dies.
// Usage: node scripts/check_level.mjs [build-dir] [out-prefix]   (env ROUNDS, default 140)
import { chromium } from 'playwright';
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
const dir = path.resolve(process.argv[2] || 'build/web-flow-ojai'), prefix = process.argv[3] || 'checks/level';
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
const shot = async n => pg.locator('canvas').screenshot({ path: `${prefix}-${n}.png` });
const tap = async (k, ms = 120) => { await pg.keyboard.down(k); await pg.waitForTimeout(ms); await pg.keyboard.up(k); await pg.waitForTimeout(110); };
for (let i = 0; i < 4; i++) { await tap('Enter', 200); await pg.waitForTimeout(1500); }
await tap('a', 200); await pg.waitForTimeout(4000);
const ROUNDS = +(process.env.ROUNDS || 140);
for (let round = 0; round < ROUNDS; round++) {
  await pg.keyboard.down('ArrowRight'); await pg.waitForTimeout(500); await pg.keyboard.up('ArrowRight');
  await pg.keyboard.down(round % 4 < 2 ? 'ArrowUp' : 'ArrowDown'); await pg.waitForTimeout(150); await pg.keyboard.up(round % 4 < 2 ? 'ArrowUp' : 'ArrowDown');
  for (let i = 0; i < 6; i++) await tap('a');
  if (round % 8 === 0) await shot(`r${String(round).padStart(3, '0')}`);
}
await shot('z-end');
fs.writeFileSync(`${prefix}-console.log`, log.join('\n') + '\n');
const lines = log.map(l => l.replace(/^log: /, '')).filter(l => l.startsWith('OJAI'));
const cams = lines.map(l => l.match(/xpos=(-?\d+)/)).filter(Boolean).map(m => +m[1]);
const hp = {}; for (const l of lines) { const m = l.match(/OJAI (\d+) (\S+) hp=(-?\d+)/); if (m) (hp[m[2]] ||= []).push([+m[1], +m[3]]); }
const last = Math.max(...lines.map(l => +l.match(/OJAI (\d+)/)[1]));
const bad = log.filter(l => /^(error|pageerror)/.test(l) || /An Error Occurred|not understood|Can't (?!play music)|script compile/i.test(l));
let fail = bad.length > 0; if (fail) console.log('PROBLEMS:\n' + bad.join('\n'));
const maxCam = Math.max(0, ...cams); console.log('camera max x', maxCam, '(boss screen needs >= 900)'); if (maxCam < 900) fail = true;
for (const name of ['Surfer', 'Runner', 'Rancher', 'Broker']) {
  const h = hp[name] || []; const dead = h.length && (Math.min(...h.map(x => x[1])) <= 0 || h[h.length - 1][0] < last);
  console.log(name.padEnd(8), h.length ? `seen ${h.length}x, ${dead ? 'defeated' : 'still alive'}` : 'never seen');
  if (!h.length || (name === 'Broker' && !dead)) { fail = true; console.log('FAIL: ' + name); }
}
await b.close(); srv.close(); process.exit(fail ? 1 : 0);
