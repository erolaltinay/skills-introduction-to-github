// Uygulama simgesini, açılış görselini ve mağaza simgesini www/index.html içindeki kediden üretir.
// Kullanım: node simge.mjs (Playwright gerekir)
import { createRequire } from 'node:module';
import fs from 'node:fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const kedi = fs.readFileSync('www/index.html', 'utf8').match(/<svg id="cat"[^>]*>([\s\S]*?)<\/svg>/)[1].replace(/<rect[^>]*>\s*<circle[^>]*>\s*<path[^>]*>/, '').replace(/^\s*<circle[^>]*>\s*<path[^>]*>/, '');
const res = 'android/app/src/main/res/';
const t = await chromium.launch(), s = await t.newPage();
// k: kedinin kısa kenara oranı
async function ciz(yol, w, h, k, zemin = '#ffd23f') {
  const b = Math.min(w, h) * k;
  await s.setViewportSize({ width: w, height: h });
  await s.setContent(`<style>*{margin:0}body{width:${w}px;height:${h}px;display:grid;place-items:center;background:${zemin}}</style><svg width="${b}" height="${b}" viewBox="46 46 208 208">${kedi}</svg>`);
  await s.evaluate(() => { document.documentElement.style.background = 'transparent'; });
  await s.screenshot({ path: yol, omitBackground: true, clip: { x: 0, y: 0, width: w, height: h } });
}
for (const [ad, x] of [['mdpi', 1], ['hdpi', 1.5], ['xhdpi', 2], ['xxhdpi', 3], ['xxxhdpi', 4]]) {
  await ciz(`${res}mipmap-${ad}/ic_launcher.png`, 48 * x, 48 * x, .8);
  await ciz(`${res}mipmap-${ad}/ic_launcher_round.png`, 48 * x, 48 * x, .68);
  await ciz(`${res}mipmap-${ad}/ic_launcher_foreground.png`, 108 * x, 108 * x, .46, 'transparent');
  await ciz(`${res}drawable-port-${ad}/splash.png`, 320 * x, 480 * x, .45);
  await ciz(`${res}drawable-land-${ad}/splash.png`, 480 * x, 320 * x, .45);
}
await ciz(`${res}drawable/splash.png`, 480, 320, .45);
fs.mkdirSync('magaza', { recursive: true });
await ciz('magaza/simge-512.png', 512, 512, .74);
await t.close();
