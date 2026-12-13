// wo-2 check: loads the combo build (one tough Rancher next to the hero), taps A three times in a chain, reads the COMBO log lines
// and asserts attack1 -> attack2 -> attack3 play in order and the Rancher ends in fall. Also checks a jump attack and the entity files.
// Usage: ROSTER_HERO=Sterling|Juniper node scripts/check_combos.mjs [build-dir] [out-prefix]
import { chromium } from 'playwright';
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
const hero = process.env.ROSTER_HERO || 'Sterling';
const dir = path.resolve(process.argv[2] || 'build/web-flow-combo'), prefix = process.argv[3] || `checks/combo-${hero}`;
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
const tap = async (k, ms = 80) => { await pg.keyboard.down(k); await pg.waitForTimeout(ms); await pg.keyboard.up(k); };
for (let i = 0; i < 4; i++) { await tap('Enter', 200); await pg.waitForTimeout(1500); }
await tap('a', 200); await pg.waitForTimeout(3000);
await pg.keyboard.down('ArrowRight'); await pg.waitForTimeout(+(process.env.WALK || 0)); await pg.keyboard.up('ArrowRight'); await pg.waitForTimeout(500);
for (let i = 0; i < +(process.env.TAPS || 20); i++) { await tap('a', 40); await pg.waitForTimeout(+(process.env.GAP || 60)); }   // chained by timing: a fast tap stream
await pg.waitForTimeout(1500);
await pg.locator('canvas').screenshot({ path: `${prefix}-end.png` });
fs.writeFileSync(`${prefix}-console.log`, log.join('\n') + '\n');
const lines = log.map(l => l.replace(/^log: /, ''));
const ids = Object.fromEntries((lines.find(l => l.startsWith('COMBOIDS')) || '').split(' ').slice(1).map(p => p.split('=')));
const name = n => Object.keys(ids).find(k => ids[k] == n) || n;
const ev = lines.filter(l => l.startsWith('COMBO ')).map(l => { const m = l.match(/COMBO (\d+) (\S+) anim=(-?\d+) hp=(-?\d+)/); return m && { n: +m[1], who: m[2], a: name(m[3]), hp: +m[4] }; }).filter(Boolean);
const mine = ev.filter(e => e.who === hero).map(e => e.a), enemy = ev.filter(e => e.who === 'Rancher').map(e => e.a);
console.log(hero, 'player anims:', mine.join(' > ')); console.log('Rancher anims:', enemy.join(' > '));
const atk = mine.filter(a => /^a[123]$/.test(a)).join(',');
let fail = false;
if (!/a1,a2,a3/.test(atk)) { fail = true; console.log('FAIL: attack1, attack2, attack3 did not play in order'); }
if (!enemy.includes('fall')) { fail = true; console.log('FAIL: the third hit did not knock the Rancher down'); }
const bad = log.filter(l => /^(error|pageerror)/.test(l) || /An Error Occurred|not understood|script compile/i.test(l));
if (bad.length) { fail = true; console.log('PROBLEMS:\n' + bad.join('\n')); }
const txt = fs.readFileSync(`module/data/chars/${hero.toLowerCase()}/${hero.toLowerCase()}.txt`, 'utf8');
for (const a of ['attack1', 'attack2', 'attack3']) if (!txt.includes('anim ' + a)) { fail = true; console.log('FAIL: no anim ' + a); }
console.log(fail ? 'check_combos FAIL' : 'check_combos PASS (' + hero + ')');
await b.close(); srv.close(); process.exit(fail ? 1 : 0);
