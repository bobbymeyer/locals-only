// Phase 9: renders the branded backgrounds (title and tagline text) as PNGs with headless Chromium. Usage: node scripts/make_social_bg.mjs [out-dir]
import { chromium } from 'playwright'; import path from 'node:path'; import fs from 'node:fs';
const out = path.resolve(process.argv[2] || 'social/work'); fs.mkdirSync(out, { recursive: true });
const page = (w, h, top, bottom) => `<body style="margin:0;width:${w}px;height:${h}px;position:relative;overflow:hidden;background:linear-gradient(160deg,#f2a65a 0%,#d9644a 55%,#6b3a5e 100%);font-family:Impact,'Arial Black',sans-serif;color:#fff7e6;text-align:center">
<div style="position:absolute;left:0;right:0;top:${top}px;font-size:120px;letter-spacing:6px;text-shadow:6px 6px 0 #2b1a33">LOCALS ONLY</div>
<div style="position:absolute;left:0;right:0;bottom:${bottom}px;font-size:46px;letter-spacing:3px;text-shadow:3px 3px 0 #2b1a33">A WEEKEND IN OJAI GOES WRONG</div></body>`;
const sizes = { 'bg-reel': [1080, 1920, 300, 330], 'bg-4x5': [1080, 1350, 50, 40], 'bg-square': [1080, 1080, 4, 4] };
const b = await chromium.launch();
for (const [n, [w, h, t, bt]] of Object.entries(sizes)) {
  const p = await b.newPage({ viewport: { width: w, height: h } });
  await p.setContent(n === 'bg-square' ? page(w, h, 8, 8).replace('font-size:120px', 'font-size:70px').replace('font-size:46px', 'font-size:34px') : page(w, h, t, bt));
  await p.screenshot({ path: path.join(out, n + '.png') }); await p.close();
}
await b.close();
