import Anthropic from "@anthropic-ai/sdk";
import { createClient } from "@supabase/supabase-js";
import { isimIste } from "./claude.ts";
import { type Hak, isle, type Ortam } from "./isle.ts";

const gerekli = (ad: string) => {
  const v = Deno.env.get(ad);
  if (!v) throw new Error(`${ad} tanımlı değil`);
  return v;
};
const sayi = (ad: string, yoksa: number) => {
  const n = Number(Deno.env.get(ad) ?? yoksa);
  if (!Number.isInteger(n) || n < 0) throw new Error(`${ad} sıfır ya da pozitif tam sayı olmalı`);
  return n;
};

const gizli = JSON.parse(gerekli("SUPABASE_SECRET_KEYS")).default;
const db = createClient(gerekli("SUPABASE_URL"), gizli, {
  auth: { persistSession: false },
});
// Ücretsiz planda fonksiyon 150 saniyede kesilir; iki deneme bunun altında kalmalı.
const anahtar = Deno.env.get("ANTHROPIC_API_KEY");
const claude = new Anthropic({ apiKey: anahtar ?? "yok", timeout: 60_000, maxRetries: 1 });
const model = Deno.env.get("CLAUDE_MODEL") || "claude-opus-5-6";

const ortam: Ortam = {
  // Ayrı tuz verilmezse sunucunun gizli anahtarı kullanılır; anahtar değişirse yalnızca o günün sayaçları sıfırlanır.
  tuz: Deno.env.get("ISIM_OZET_TUZU") || gizli,
  sinir: [sayi("GUNLUK_CIHAZ", 3), sayi("GUNLUK_IP", 30), sayi("GUNLUK_TOPLAM", 50)],
  iste: async (istek) => {
    if (!anahtar) throw Object.assign(new Error(), { name: "ANTHROPIC_API_KEY tanımlı değil" });
    return await isimIste(claude, model, istek);
  },
  depo: {
    async hakAl(tur, cihaz, ip, [c, i, t]) {
      const { data, error } = await db.rpc("isim_hak_al", {
        p_tur: tur, p_cihaz: cihaz, p_ip: ip, p_cihaz_siniri: c, p_ip_siniri: i, p_toplam_siniri: t,
      });
      if (error) throw new Error(error.message);
      return data as Hak;
    },
    async hakIade(tur, cihaz, ip) {
      const { error } = await db.rpc("isim_hak_iade", { p_tur: tur, p_cihaz: cihaz, p_ip: ip });
      if (error) throw new Error(error.message);
    },
    async bildir(b) {
      const { error } = await db.from("isim_bildirimler").insert(b);
      if (error) throw new Error(error.message);
    },
  },
};

Deno.serve(async (req) => {
  try {
    return await isle(req, ortam);
  } catch (e) {
    console.error("beklenmeyen hata", (e as Error).message);
    const koken = req.headers.get("origin") === "https://localhost" ? { "access-control-allow-origin": "https://localhost" } : undefined;
    return Response.json({ hata: "gecici" }, { status: 500, headers: koken });
  }
});
