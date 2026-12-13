// Phase 10 check: a bot plays from a fresh load, walking right and mashing attack, saving screenshots at fixed points.
// Usage: node scripts/check_final.mjs <invincible|normal> <web-dir> [shots-prefix]
//   invincible (build/web-flow-full): splash > title > select > street card > level > Broker > ending card > title, console clean
//   normal     (build/web, the shipped build): the bot takes hits, loses its one life, game over card > title
// Env: FIGHTER=Sterling|Juniper (default Sterling), MAX_S (level time limit in seconds, default 240 normal, 600 invincible).
import { chromium } from 'playwright';
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
const mode = process.argv[2], dir = path.resolve(process.argv[3]);
const fighter = process.env.FIGHTER || 'Sterling', maxS = +(process.env.MAX_S || (mode === 'normal' ? 240 : 600));
const prefix = process.argv[4] || `checks/final/${mode}-${fighter}`;
fs.mkdirSync(path.dirname(prefix), { recursive: true });
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.zip': 'application/zip', '.wasm': 'application/wasm' };
const srv = http.createServer((q, r) => {
  const f = path.join(dir, q.url.split('?')[0] === '/' ? 'index.html' : q.url.split('?')[0]);
  if (!f.startsWith(dir) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r);
}).listen(0);
await new Promise(r => srv.on('listening', r));
const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 960, height: 720 } });
const log = []; pg.on('console', m => log.push(`${m.type()}: ${m.text()}`)); pg.on('pageerror', e => log.push('pageerror: ' + e.message));
await pg.goto(`http://127.0.0.1:${srv.address().port}/`);

// Colour keys measured from the cards (teal is the real ending card, not check_flow's placeholder); tolerance 30, anything else is the level.
async function classify(save) {
  const buf = await pg.locator('canvas').screenshot({ path: save });
  return pg.evaluate(async b64 => {
    const img = await createImageBitmap(await (await fetch('data:image/png;base64,' + b64)).blob());
    const c = new OffscreenCanvas(img.width, img.height), x = c.getContext('2d'); x.drawImage(img, 0, 0);
    const d = x.getImageData(0, 0, img.width, img.height).data, n = d.length / 4, cnt = {};
    const near = (r, g, b, R, G, B) => Math.abs(r - R) < 30 && Math.abs(g - G) < 30 && Math.abs(b - B) < 30;
    const keys = { cream: [235, 225, 190], dark: [30, 30, 30], brown: [120, 100, 80], teal: [0, 163, 163], red: [200, 40, 40] };
    for (let i = 0; i < d.length; i += 4) for (const k in keys) if (near(d[i], d[i + 1], d[i + 2], ...keys[k])) cnt[k] = (cnt[k] || 0) + 1;
    for (const k in keys) cnt[k] = (cnt[k] || 0) / n;
    if (cnt.cream > 0.5) {
      // select card: the fighter stands bottom-left, menu text sits elsewhere
      let m = 0;
      for (let i = 0; i < d.length; i += 4) { const px = (i / 4) % img.width, py = Math.floor(i / 4 / img.width); if (px > 100 && px < 380 && py > 300 && py < 700 && !near(d[i], d[i + 1], d[i + 2], ...keys.cream) && d[i] + d[i + 1] + d[i + 2] > 150) m++; }
      return m > 1500 ? 'select' : 'cream';
    }
    if (cnt.red > 0.5) return 'gameover';
    if (cnt.brown > 0.5) return 'street';
    if (cnt.teal > 0.5) return 'ending';
    if (cnt.dark > 0.5) return 'splash';
    return 'level';
  }, buf.toString('base64'));
}
const press = async (k, ms = 150) => { await pg.keyboard.down(k); await pg.waitForTimeout(ms); await pg.keyboard.up(k); await pg.waitForTimeout(100); };
const seen = []; let n = 0; const t0 = Date.now();
const snap = async tag => {
  const s = await classify(`${prefix}-${String(n++).padStart(3, '0')}-${tag}.png`);
  if (seen[seen.length - 1] !== s) seen.push(s); return s;
};
const fails = []; let hits = 0;
try {
  // title and select are both cream; Enter (spaced) walks through them, Right picks Juniper
  for (let t = 0; t < 20000; t += 500) { if (await snap('load') !== 'level') await pg.waitForTimeout(500); else break; if (seen.includes('splash') || t > 6000) break; }
  for (let i = 0; i < 12 && (await snap('menu')) !== 'select'; i++) { await press('Enter', 200); await pg.waitForTimeout(1500); }
  if (seen[seen.length - 1] !== 'select') throw new Error('never reached the select screen; saw ' + seen.join(' > '));
  if (fighter === 'Juniper') { await press('ArrowRight', 300); await pg.waitForTimeout(1000); await snap('juniper-selected'); }
  for (let i = 0; i < 8; i++) { await press('Enter', 200); await pg.waitForTimeout(1200); if ((await snap('pick')) === 'street') break; }
  // the street card times out on its own
  let s = 'street'; for (let t = 0; t < 12000 && s === 'street'; t += 500) { await pg.waitForTimeout(500); s = await snap('card'); }
  if (s !== 'level') throw new Error('never reached the level; saw ' + seen.join(' > '));
  // the bot: walk right, mash attack, drift up and down, shot every 10 s
  let round = 0, lastShot = Date.now(), done = null;
  while (!done && (Date.now() - t0) / 1000 < maxS + 30) {
    await pg.keyboard.down('ArrowRight'); await pg.waitForTimeout(350); await pg.keyboard.up('ArrowRight');
    const v = round % 4 < 2 ? 'ArrowUp' : 'ArrowDown';
    await pg.keyboard.down(v); await pg.waitForTimeout(120); await pg.keyboard.up(v);
    for (let i = 0; i < 5 && !done; i++) {
      await press('a', 100);
      // look at the screen after every tap: the game over card waits for a key, and a tap would skip it
      const k = await classify(`${prefix}-probe.png`);
      if (k === 'ending' || k === 'gameover') done = k;
    }
    round++;
    if (done) await snap('end');
    else if (Date.now() - lastShot > 10000) { lastShot = Date.now(); await snap('play'); }
  }
  if (mode === 'invincible' && done !== 'ending') throw new Error(`no ending card within ${maxS}s; saw ${seen.join(' > ')}`);
  if (mode === 'normal' && done !== 'gameover') throw new Error(`no game over within ${maxS}s; saw ${seen.join(' > ')}`);
  await pg.waitForTimeout(1500); await snap('end-card');
  // from the end card back to the title (Enter, spaced), the title is the cream card again
  for (let i = 0; i < 10; i++) { await press('Enter', 200); await pg.waitForTimeout(1500); if (['cream', 'select'].includes(await snap('back'))) break; }
  if (!['cream', 'select'].includes(seen[seen.length - 1])) throw new Error('did not return to the title; saw ' + seen.join(' > '));
} catch (e) { fails.push(e.message); }
fs.writeFileSync(`${prefix}-console.log`, log.join('\n') + '\n');
const bad = log.filter(l => /^(error|pageerror)/.test(l) || /An Error Occurred|not understood|Can't load|can't load/.test(l)).filter(l => !/data\/sounds\//.test(l));
if (bad.length) fails.push('console problems:\n' + bad.join('\n'));
console.log(`${mode} ${fighter}: ${((Date.now() - t0) / 1000) | 0}s, ${n} shots, saw ${seen.join(' > ')}`);
await b.close(); srv.close();
if (fails.length) { console.log('FAIL\n' + fails.join('\n')); process.exit(1); }
console.log(`check_final ${mode} ${fighter}: PASS`);
