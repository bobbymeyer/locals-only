// Phase 6b check: loads the roster build, fights every entity with scripted keys, reads the ROSTER log lines the check-only level script prints.
// Usage: node scripts/check_roster.mjs [build-dir] [out-prefix]. Fails on console errors, or if an entity never takes damage or never dies.
import { chromium } from 'playwright';
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
const dir = path.resolve(process.argv[2] || 'build/web-flow-roster'), prefix = process.argv[3] || 'checks/roster';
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
// Four Enters get to the Choose Mode card (logo, title, menu, set); then A (attack = confirm) picks New Game. A menu card is a flat cream PNG, a few KB; the level is far bigger.
for (let i = 0; i < 4; i++) { await tap('Enter', 200); await pg.waitForTimeout(1500); }
await tap('a', 200);
for (let k = 0; k < 40; k++) { await shot(`a-${String(k).padStart(2, '0')}`); await pg.waitForTimeout(100); }   // dense shots through the level start: the Surfer's shout and bubble are in here
const script = (process.env.PLAN || 'fight').split(',');
// fight: walk right, mash A, step toward enemies; special: press F once the level is busy
const ROUNDS = +(process.env.ROUNDS || 60);
for (let round = 0; round < ROUNDS; round++) {
  await pg.keyboard.down('ArrowRight'); await pg.waitForTimeout(350); await pg.keyboard.up('ArrowRight');
  for (let i = 0; i < 6; i++) await tap('a');
  if ([3, 20, 35].includes(round) || round === +(process.env.SPECIAL_AT || 20)) { await tap('f', 200); for (let k = 0; k < 8; k++) { await shot(`b-special-r${round}-${k}`); await pg.waitForTimeout(250); } }
  if (round % 10 === 0) await shot(`c-${round}`);
}
await shot('z-end');
fs.writeFileSync(`${prefix}-console.log`, log.join('\n') + '\n');
const lines = log.map(l => l.replace(/^log: /, '')).filter(l => l.startsWith('ROSTER'));
const hp = {}; for (const l of lines) { const m = l.match(/ROSTER (\d+) (\S+) hp=(-?\d+)/); if (m) (hp[m[2]] ||= []).push([+m[1], +m[3]]); }
const last = Math.max(...lines.map(l => +l.match(/ROSTER (\d+)/)[1]));
const bad = log.filter(l => /^(error|pageerror)/.test(l) || /An Error Occurred|not understood|Can't (?!play music)|script compile/i.test(l));
let fail = bad.length > 0; if (fail) console.log('PROBLEMS:\n' + bad.join('\n'));
for (const name of [process.env.ROSTER_HERO || 'Sterling', 'Surfer', 'Runner', 'Rancher', 'Broker', 'Bubble', 'Patrol']) {
  const h = hp[name] || [];
  const first = h[0]?.[1], min = Math.min(...h.map(x => x[1])), gone = h.length && h[h.length - 1][0] < last;
  const need = ['Surfer', 'Runner', 'Rancher', 'Broker'].includes(name) ? (min <= 0 && min < first) : (['Bubble', 'Patrol'].includes(name) ? h.length > 0 : true);
  if (!need) { fail = true; console.log('FAIL: ' + name + ' did not ' + (['Bubble', 'Patrol'].includes(name) ? 'appear' : 'take damage and die')); }
  console.log(name.padEnd(9), h.length ? `seen ${h.length}x, hp ${first} -> min ${min}, ${gone ? 'gone by end' : 'still present'}` : 'never seen');
}
await b.close(); srv.close(); process.exit(fail ? 1 : 0);
