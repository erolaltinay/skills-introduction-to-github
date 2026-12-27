// Kanal logosu (800x800) ve banner (2560x1440) üretir.
// Kullanım: node marca/marca.mjs "Reto de Cartas" "Un reto de escoba cada día"
import { createRequire } from "module";
const { chromium } = createRequire(import.meta.url)("playwright");
import { fileURLToPath } from "url";
import path from "path";

const dir = path.dirname(fileURLToPath(import.meta.url));
const NOMBRE = process.argv[2] || "Reto de Cartas";
const LEMA = process.argv[3] || "Un reto de escoba cada día";
const C = { verde: "#0d3b2e", verde2: "#06231b", fieltro: "#14684f", oro: "#f2c14e", crema: "#fff8e7" };

const palo = (p, s) => {
  const col = { oros: ["#f6c94a", "#b07a12"], copas: ["#e8505b", "#8f1d2a"], espadas: ["#7fb2ff", "#2a4f9a"], bastos: ["#7fcf7a", "#2f6b2a"] }[p];
  const g = `g${p}${Math.round(s)}`;
  const defs = `<defs><radialGradient id="${g}" cx="38%" cy="32%" r="75%"><stop offset="0%" stop-color="#fff" stop-opacity=".85"/><stop offset="35%" stop-color="${col[0]}"/><stop offset="100%" stop-color="${col[1]}"/></radialGradient></defs>`;
  const body = {
    oros: `<circle cx="50" cy="50" r="42" fill="url(#${g})" stroke="${col[1]}" stroke-width="4"/><circle cx="50" cy="50" r="29" fill="none" stroke="${col[1]}" stroke-width="3" opacity=".7"/>${[...Array(8)].map((_, i) => `<path d="M50 26 L54 44 L50 50 L46 44 Z" fill="${col[1]}" opacity=".75" transform="rotate(${i * 45} 50 50)"/>`).join("")}<circle cx="50" cy="50" r="6" fill="${col[1]}"/>`,
    copas: `<path d="M18 14 H82 Q84 56 54 62 L54 76 Q54 80 62 82 L70 84 Q72 92 50 92 Q28 92 30 84 L38 82 Q46 80 46 76 L46 62 Q16 56 18 14 Z" fill="url(#${g})" stroke="${col[1]}" stroke-width="3.5" stroke-linejoin="round"/><path d="M22 22 H78" stroke="#fff" stroke-opacity=".55" stroke-width="4" stroke-linecap="round"/>`,
    espadas: `<path d="M50 2 L58 16 L58 64 L42 64 L42 16 Z" fill="url(#${g})" stroke="${col[1]}" stroke-width="3" stroke-linejoin="round"/><path d="M50 8 L50 62" stroke="#fff" stroke-opacity=".6" stroke-width="2.5"/><rect x="24" y="63" width="52" height="9" rx="4.5" fill="${col[1]}"/><rect x="45" y="72" width="10" height="17" rx="3" fill="#6b4a2b"/><circle cx="50" cy="93" r="6" fill="${col[1]}"/>`,
    bastos: `<path d="M43 95 Q38 56 32 18 Q34 4 50 3 Q66 4 68 18 Q62 56 57 95 Z" fill="url(#${g})" stroke="${col[1]}" stroke-width="3.5" stroke-linejoin="round"/>${[[40, 26], [60, 36], [42, 50], [57, 64], [46, 78]].map(([x, y]) => `<ellipse cx="${x}" cy="${y}" rx="5.5" ry="4" fill="${col[1]}" opacity=".8"/>`).join("")}`,
  }[p];
  return `<svg width="${s}" height="${s}" viewBox="0 0 100 100" style="overflow:visible">${defs}${body}</svg>`;
};

const carta = (p, num, w, rot, x, y, tinta) => `
  <div style="position:absolute;left:${x}px;top:${y}px;width:${w}px;height:${w * 1.5}px;rotate:${rot}deg;transform-origin:50% 110%;
    border-radius:${w * 0.09}px;background:linear-gradient(160deg,#fffdf6,#f2e7cc);box-shadow:0 ${w * 0.08}px ${w * 0.18}px rgba(0,0,0,.45)">
    <div style="position:absolute;inset:${w * 0.055}px;border-radius:${w * 0.06}px;border:${w * 0.02}px solid ${tinta};opacity:.55"></div>
    <div style="position:absolute;left:${w * 0.1}px;top:${w * 0.06}px;font:800 ${w * 0.26}px 'Inter Display',Inter,sans-serif;color:${tinta}">${num}</div>
    <div style="position:absolute;left:0;right:0;top:${w * 0.42}px;display:flex;justify-content:center;filter:drop-shadow(0 4px 4px rgba(0,0,0,.2))">${palo(p, w * 0.6)}</div>
  </div>`;

const fondo = `background:radial-gradient(110% 90% at 50% 35%, ${C.fieltro} 0%, ${C.verde} 55%, ${C.verde2} 100%);`;
const textura = `<div style="position:absolute;inset:0;background:repeating-linear-gradient(135deg,rgba(255,255,255,.03) 0 3px,transparent 3px 28px)"></div>`;

const logo = `<html><body style="margin:0"><div style="position:relative;width:800px;height:800px;overflow:hidden;${fondo}">
  ${textura}
  <div style="position:absolute;inset:34px;border-radius:50%;box-shadow:inset 0 0 0 10px ${C.oro}55"></div>
  ${carta("copas", 7, 230, -24, 150, 150, "#a3162a")}
  ${carta("espadas", 3, 230, 24, 420, 150, "#1f4794")}
  ${carta("oros", 5, 250, 0, 275, 120, "#8a5a00")}
  <div style="position:absolute;left:50%;top:505px;translate:-50% 0;width:250px;height:250px;border-radius:50%;background:${C.oro};
    box-shadow:0 18px 40px rgba(0,0,0,.5), inset 0 0 0 10px ${C.verde2}22;display:flex;align-items:center;justify-content:center;
    font:900 150px 'Inter Display',Inter,sans-serif;letter-spacing:-6px;color:${C.verde2}">15</div>
</div></body></html>`;

const banner = `<html><body style="margin:0"><div style="position:relative;width:2560px;height:1440px;overflow:hidden;${fondo}">
  ${textura}
  <!-- güvenli alan: 1546x423, ortada (507..2053, 508..931) -->
  ${carta("bastos", 1, 140, -30, 625, 600, "#2c6a2a")}
  ${carta("copas", 4, 140, -12, 710, 578, "#a3162a")}
  ${carta("oros", 7, 150, 6, 800, 570, "#8a5a00")}
  ${carta("espadas", 3, 140, 22, 893, 588, "#1f4794")}
  <div style="position:absolute;left:1110px;top:590px;width:990px;color:${C.crema};font-family:'Inter Display',Inter,sans-serif;white-space:nowrap">
    <div style="font-weight:900;font-size:124px;letter-spacing:-3px;line-height:1;text-shadow:0 10px 30px rgba(0,0,0,.45)">${NOMBRE}</div>
    <div style="margin-top:22px;font-weight:700;font-size:54px;color:${C.oro}">${LEMA}</div>
    <div style="margin-top:16px;font-weight:600;font-size:36px;opacity:.85">1 + 4 + 7 + 3 = 15 · ¿lo ves en 3 segundos?</div>
  </div>
</div></body></html>`;

// Video filigranı (YouTube: 150x150, kare, şeffaf PNG)
const filigran = `<html><body style="margin:0;background:transparent"><div style="position:relative;width:150px;height:150px">
  <div style="position:absolute;inset:8px;border-radius:50%;background:radial-gradient(circle at 50% 35%, ${C.fieltro}, ${C.verde2});
    box-shadow:0 0 0 5px ${C.oro}, 0 4px 10px rgba(0,0,0,.35)"></div>
  <div style="position:absolute;left:43px;top:22px;width:64px;height:92px;border-radius:7px;rotate:-10deg;
    background:linear-gradient(160deg,#fffdf6,#f2e7cc);box-shadow:0 3px 6px rgba(0,0,0,.4)">
    <div style="position:absolute;left:12px;top:24px">${palo("oros", 40)}</div></div>
  <div style="position:absolute;left:50%;bottom:10px;translate:-50% 0;width:62px;height:62px;border-radius:50%;background:${C.oro};
    box-shadow:0 3px 8px rgba(0,0,0,.45);display:flex;align-items:center;justify-content:center;
    font:900 34px 'Inter Display',Inter,sans-serif;letter-spacing:-1.5px;color:${C.verde2}">15</div>
</div></body></html>`;

const browser = await chromium.launch();
const page = await browser.newPage({ deviceScaleFactor: 1 });
await page.setViewportSize({ width: 800, height: 800 });
await page.setContent(logo);
await page.screenshot({ path: path.join(dir, "logo.png") });
await page.setViewportSize({ width: 2560, height: 1440 });
await page.setContent(banner);
await page.screenshot({ path: path.join(dir, "banner.png") });
await page.setViewportSize({ width: 150, height: 150 });
await page.setContent(filigran);
await page.screenshot({ path: path.join(dir, "filigran.png"), omitBackground: true });
await browser.close();
console.log("ok");
