// Phase 7b check: from a fresh load, walk the game flow in the browser and assert each screen appears.
// Usage: node scripts/check_flow.mjs <win|lose> <web-dir> [shots-prefix]
//   win : logo/title -> select (Sterling, Juniper cycle) -> street card -> level -> ending card -> title
//   release: the shipped build, up to the level (its Dummy has to be fought, so it stops there)
//   lose: ... -> street card -> level -> hero dies -> game over card -> title
// Screens are told apart by dominant colour (the placeholder cards each have their own ground, see build_web.py SCENES).
import { chromium } from 'playwright';
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
const mode = process.argv[2], dir = path.resolve(process.argv[3]), prefix = process.argv[4] || `checks/flow/${mode}`;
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

// classify the canvas: fractions of palette colours -> screen name
async function classify(save) {
  const buf = await pg.locator('canvas').screenshot(save ? { path: save } : {});
  const f = await pg.evaluate(async b64 => {
    const img = await createImageBitmap(await (await fetch('data:image/png;base64,' + b64)).blob());
    const c = new OffscreenCanvas(img.width, img.height), x = c.getContext('2d'); x.drawImage(img, 0, 0);
    const d = x.getImageData(0, 0, img.width, img.height).data, n = d.length / 4, cnt = {};
    const near = (r, g, b, R, G, B) => Math.abs(r - R) < 14 && Math.abs(g - G) < 14 && Math.abs(b - B) < 14;
    const keys = { cream: [235, 225, 190], dark: [30, 30, 30], brown: [120, 100, 80], teal: [0, 200, 200], red: [200, 40, 40], sky: [120, 190, 240], magenta: [255, 0, 255] };
    // fighter sprites (phase 6b art) are told apart by the mean colour of every pixel that is neither cream ground nor dark text
    let m = [0, 0, 0], mc = 0;
    for (let i = 0; i < d.length; i += 4) {
      for (const k in keys) if (near(d[i], d[i + 1], d[i + 2], ...keys[k])) cnt[k] = (cnt[k] || 0) + 1;
      const px = (i / 4) % img.width, py = Math.floor(i / 4 / img.width);
      // the select screen shows the fighter bottom-left; menu text sits right of x 380
      if (px > 150 && px < 380 && py > 300 && py < 700 && !near(d[i], d[i + 1], d[i + 2], ...keys.cream) && d[i] + d[i + 1] + d[i + 2] > 150) { m[0] += d[i]; m[1] += d[i + 1]; m[2] += d[i + 2]; mc++; }
    }
    for (const k in keys) cnt[k] = (cnt[k] || 0) / n;
    cnt.other = mc / n; cnt.sig = mc > 200 ? m.map(v => Math.round(v / mc / 40)).join('-') : null; return cnt;
  }, buf.toString('base64'));
  let s = 'other';
  if (f.cream > 0.5) s = f.other > 0.006 ? 'select' : 'title';
  else if (f.red > 0.5) s = 'gameover';
  else if (f.brown > 0.5) s = 'street';
  else if (f.teal > 0.5) s = 'ending';
  else if (f.dark > 0.5) s = 'splash';
  else if (f.cream < 0.2 && f.dark < 0.5 && f.red < 0.5 && f.brown < 0.5 && f.teal < 0.5) s = 'level'; // real plates: anything that is not one of the flat cards
  return { s, f, sprite: f.other > 0.006 ? f.sig : null };
}
const press = async (k, ms = 400) => { await pg.keyboard.down(k); await pg.waitForTimeout(ms); await pg.keyboard.up(k); };
const seen = []; let n = 0;
const snap = async tag => { const c = await classify(`${prefix}-${String(n++).padStart(2, '0')}-${tag}.png`); if (seen[seen.length - 1] !== c.s) seen.push(c.s); return c; };
// press Enter (spaced) until the screen becomes `target`; fail after `tries`
async function enterUntil(target, tries = 12, gap = 1500) {
  for (let i = 0; i < tries; i++) { const c = await snap('wait'); if (c.s === target) return c; await press('Enter'); await pg.waitForTimeout(gap); }
  throw new Error(`never reached ${target}; seen ${seen.join(' > ')}`);
}
async function waitFor(target, ms = 25000) {
  for (let t = 0; t < ms; t += 500) { const c = await snap('wait'); if (c.s === target) return c; await pg.waitForTimeout(500); }
  throw new Error(`never reached ${target}; seen ${seen.join(' > ')}`);
}
const fails = [];
try {
  await waitFor('splash', 20000);   // polls from page load, so a slow or fast engine start both see the card
  await enterUntil('title', 4); await enterUntil('select');
  // fighter select: right/left cycle Sterling <-> Juniper
  let c = await snap('select'); const first = c.sprite;
  await press('ArrowRight'); await pg.waitForTimeout(800); c = await snap('right'); const second = c.sprite;
  await press('ArrowLeft'); await pg.waitForTimeout(800); c = await snap('left'); const third = c.sprite;
  console.log(`select sprites: ${first} -> ${second} -> ${third}`);
  if (!first || !second || first === second || third !== first) throw new Error('fighter select does not cycle two fighters');
  await press('ArrowRight'); await pg.waitForTimeout(800); // pick Juniper to prove her path runs too
  for (let i = 0; i < 8; i++) { await press('Enter'); await pg.waitForTimeout(1200); if ((await snap('pick')).s !== 'select') break; }
  await waitFor('street', 8000);
  // the card times out on its own (Enter during the level would pause)
  await waitFor('level', 12000);
  if (mode === 'win') { await waitFor('ending'); await press('Enter'); }
  else if (mode === 'lose') { await waitFor('gameover', 30000); await press('Enter'); }
  if (mode !== 'release') await waitFor('title', 20000);
} catch (e) { fails.push(e.message); }
const order = { win: ['splash', 'title', 'select', 'street', 'level', 'ending', 'title'], lose: ['splash', 'title', 'select', 'street', 'level', 'gameover', 'title'], release: ['splash', 'title', 'select', 'street', 'level'] }[mode];
const compact = seen.filter(s => s !== 'other');
let i = 0; for (const s of compact) if (s === order[i]) i++;
if (i < order.length) fails.push(`screen order wanted ${order.join(' > ')}, saw ${compact.join(' > ')}`);
fs.writeFileSync(`${prefix}-console.log`, log.join('\n') + '\n');
const bad = log.filter(l => /^(error|pageerror)/.test(l) || /An Error Occurred|not understood|Can't load|can't load/.test(l)).filter(l => !/data\/sounds\//.test(l));
if (bad.length) fails.push('console problems:\n' + bad.join('\n'));
console.log(`${mode}: saw ${compact.join(' > ')}`);
await b.close(); srv.close();
if (fails.length) { console.log('FAIL\n' + fails.join('\n')); process.exit(1); }
console.log(`check_flow ${mode}: PASS`);
