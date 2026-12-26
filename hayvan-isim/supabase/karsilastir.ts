// Aynı fotoğrafları üç modele gösterip isimleri ve maliyeti yan yana yazar. Ücretlidir.
// Kullanım: ANTHROPIC_API_KEY=... deno run -A --config functions/isim/deno.json karsilastir.ts foto1.jpg foto2.jpg
import Anthropic from "@anthropic-ai/sdk";
import { encodeBase64 } from "jsr:@std/encoding@1/base64";
import { isimIste } from "./functions/isim/claude.ts";

// 1 milyon token başına dolar (girdi, çıktı); Aralık 2026 liste fiyatları.
const FIYAT: Record<string, [number, number]> = {
  "claude-opus-5-6": [4, 20], "claude-sonnet-5-6": [2, 10], "claude-haiku-5-5": [0.1, 0.5],
};
const istemci = new Anthropic();
const toplam: Record<string, number> = {};
for (const dosya of Deno.args) {
  const foto = encodeBase64(await Deno.readFile(dosya));
  console.log(`\n## ${dosya}`);
  await Promise.all(Object.entries(FIYAT).map(async ([model, [g, c]]) => {
    const t = Date.now();
    try {
      const s = await isimIste(istemci, model, { foto, cinsiyet: "Bilmiyorum", tarz: "Karışık", not: "", eski: [] });
      if (s.tur !== "tamam") return console.log(`\n${model}: ${s.tur}`);
      const dolar = (s.girdi * g + s.cikti * c) / 1e6;
      toplam[model] = (toplam[model] ?? 0) + dolar;
      console.log(`\n${model} (${((Date.now() - t) / 1000).toFixed(1)} sn, ${dolar.toFixed(5)} $)\n${s.oneri.gordugum}\n` +
        s.oneri.isimler.map((n) => `- ${n.isim}: ${n.neden}`).join("\n"));
    } catch (e) {
      console.log(`\n${model}: hata ${(e as Error).message}`);
    }
  }));
}
console.log("\nToplam ($):", toplam);
