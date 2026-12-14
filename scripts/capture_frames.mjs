// Phase 3 frame capture. Drives a visible, installed Google Chrome (headed, no disguises) to
// Street View points along a route, hides the page UI with CSS, screenshots the view.
// Usage: node scripts/capture_frames.mjs <route.json> <outdir>
// route.json: {name, lat, lng0, lng1, lat1?, step_m, heading, fov, pitch, width, height}
import { chromium } from 'playwright';
import fs from 'node:fs';
const [routeFile, outdir] = process.argv.slice(2);
const r = JSON.parse(fs.readFileSync(routeFile, 'utf8'));
fs.mkdirSync(outdir, { recursive: true });
const mPerDegLng = 111320 * Math.cos(r.lat * Math.PI / 180);
const n = Math.ceil(Math.abs(r.lng1 - r.lng0) * mPerDegLng / r.step_m) + 1;
const browser = await chromium.launch({ channel: 'chrome', headless: false });
const page = await browser.newPage({ viewport: { width: r.width, height: r.height } });
const seen = new Set(), frames = [];
for (let i = 0; i < n; i++) {
  const t = n > 1 ? i / (n - 1) : 0;
  const lat = r.lat + (r.lat1 ?? r.lat) * 0 + ((r.lat1 ?? r.lat) - r.lat) * t;
  const lng = r.lng0 + (r.lng1 - r.lng0) * t;
  await page.goto(`https://www.google.com/maps/@${lat.toFixed(6)},${lng.toFixed(6)},3a,${r.fov}y,${r.heading}h,${r.pitch}t/data=!3m1!1e1`, { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(7000);
  const u = page.url();
  const pano = (u.match(/!1s([\w-]{22})/) || [])[1];
  const c = u.match(/@([-\d.]+),([-\d.]+)/);
  const title = await page.title();
  if (!pano || seen.has(pano)) { console.log(i, 'skip', pano || 'no pano', title); continue; }
  if (/^(\d+ )?(.*\b(St|Rd|Dr|Ln|Way|Blvd))( - Google Maps)$|^default|^Ojai, California/.test(title) && !/Ojai Ave|CA-150/.test(title)) { console.log(i, 'skip off Ojai Ave', title); continue; }
  seen.add(pano);
  await page.addStyleTag({ content: 'body *{visibility:hidden!important} canvas{visibility:visible!important}' });
  await page.waitForTimeout(600);
  const file = `f${String(frames.length).padStart(3, '0')}.png`;
  await page.screenshot({ path: `${outdir}/${file}` });
  frames.push({ file, pano, lat: +c[1], lng: +c[2], heading: r.heading, fov: r.fov, pitch: r.pitch, title });
  console.log(i, file, pano, c[1], c[2], title);
}
await browser.close();
fs.writeFileSync(`${outdir}/manifest.json`, JSON.stringify({ route: r, frames }, null, 1));
