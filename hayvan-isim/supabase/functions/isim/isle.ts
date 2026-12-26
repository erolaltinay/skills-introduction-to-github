// HTTP isteklerini denetler. Claude ve veritabanı dışarıdan verilir, böylece test edilebilir.
import { CINSIYET, type Istek, type Sonuc, TARZ } from "./claude.ts";

export interface Hak { durum: "tamam" | "cihaz" | "ip" | "toplam"; kalan: number }
export interface Depo {
  hakAl(tur: string, cihaz: string, ip: string, sinir: [number, number, number]): Promise<Hak>;
  hakIade(tur: string, cihaz: string, ip: string): Promise<void>;
  bildir(b: { isim: string; neden: string; aciklama: string }): Promise<void>;
}
export interface Ortam {
  depo: Depo;
  iste(istek: Istek): Promise<Sonuc>;
  tuz: string;
  sinir: [cihaz: number, ip: number, toplam: number];
}

const EN_BUYUK = 1_600_000; // bayt; uygulama fotoğrafı 1024 piksele küçültüp yollar
const KOKENLER = ["https://localhost", "http://localhost:8100"]; // Android uygulaması ve yerel deneme
const BILDIRIM_SINIRI: [number, number, number] = [20, 100, 500];

const metin = (v: unknown, n: number) => typeof v === "string" ? v.trim().slice(0, n) : "";

async function ozet(tuz: string, deger: string) {
  const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(`${tuz}:${deger}`));
  return [...new Uint8Array(b)].slice(0, 16).map((x) => x.toString(16).padStart(2, "0")).join("");
}

// Gövdeyi okurken sınırlar: Content-Length yalan söyleyebilir ya da hiç gelmeyebilir.
async function govde(req: Request): Promise<Record<string, unknown> | "buyuk" | null> {
  if (!req.body) return null;
  const parcalar: Uint8Array[] = [];
  let n = 0;
  const okur = req.body.getReader();
  for (;;) {
    const { done, value } = await okur.read();
    if (done) break;
    n += value.byteLength;
    if (n > EN_BUYUK) {
      await okur.cancel();
      return "buyuk";
    }
    parcalar.push(value);
  }
  const hepsi = new Uint8Array(n);
  let i = 0;
  for (const p of parcalar) {
    hepsi.set(p, i);
    i += p.byteLength;
  }
  try {
    const v = JSON.parse(new TextDecoder().decode(hepsi));
    return v && typeof v === "object" && !Array.isArray(v) ? v : null;
  } catch {
    return null;
  }
}

export async function isle(req: Request, o: Ortam): Promise<Response> {
  const koken = req.headers.get("origin") ?? "";
  const baslik: Record<string, string> = {
    "content-type": "application/json; charset=utf-8",
    "cache-control": "no-store",
    vary: "origin",
  };
  if (KOKENLER.includes(koken)) baslik["access-control-allow-origin"] = koken;
  const yanit = (durum: number, veri: unknown) => new Response(JSON.stringify(veri), { status: durum, headers: baslik });

  if (req.method === "OPTIONS") {
    return new Response(null, {
      status: 204,
      headers: {
        ...baslik,
        "access-control-allow-methods": "POST",
        "access-control-allow-headers": "content-type, apikey, authorization, x-client-info",
        "access-control-max-age": "86400",
      },
    });
  }
  if (req.method !== "POST") return yanit(405, { hata: "yontem" });

  const yol = new URL(req.url).pathname.split("/").pop();
  if (yol !== "oner" && yol !== "bildir") return yanit(404, { hata: "yol" });
  const g = await govde(req);
  if (g === "buyuk") return yanit(413, { hata: "foto" });
  if (!g || typeof g.cihaz !== "string" || !/^[0-9a-f-]{36}$/i.test(g.cihaz)) return yanit(400, { hata: "istek" });
  const cihaz = await ozet(o.tuz, g.cihaz.toLowerCase());
  const ip = await ozet(o.tuz, req.headers.get("x-forwarded-for")?.split(",")[0].trim() || "bilinmiyor");

  if (yol === "bildir") {
    const isim = metin(g.isim, 30);
    if (!isim) return yanit(400, { hata: "istek" });
    const hak = await o.depo.hakAl("bildir", cihaz, ip, BILDIRIM_SINIRI);
    if (hak.durum !== "tamam") return yanit(429, { hata: "kota_" + hak.durum });
    await o.depo.bildir({ isim, neden: metin(g.neden, 160), aciklama: metin(g.aciklama, 300) });
    return yanit(200, { tamam: true });
  }

  const foto = typeof g.foto === "string" ? g.foto : "";
  // "/9j/" JPEG dosyasının ilk üç baytının base64 karşılığıdır.
  if (!foto.startsWith("/9j/") || foto.length < 400 || !/^[A-Za-z0-9+/]+={0,2}$/.test(foto)) {
    return yanit(400, { hata: "foto" });
  }
  const cinsiyet = CINSIYET.find((c) => c === g.cinsiyet);
  const tarz = TARZ.find((t) => t === g.tarz);
  if (!cinsiyet || !tarz) return yanit(400, { hata: "istek" });
  const eski = (Array.isArray(g.eski) ? g.eski : []).map((i) => metin(i, 30)).filter(Boolean).slice(-60);

  const hak = await o.depo.hakAl("oner", cihaz, ip, o.sinir);
  if (hak.durum !== "tamam") return yanit(429, { hata: "kota_" + hak.durum, kalan: 0 });
  const iade = () => o.depo.hakIade("oner", cihaz, ip).catch((e) => console.error("iade olmadı", e?.message));

  let s: Sonuc;
  try {
    s = await o.iste({ foto, cinsiyet, tarz, not: metin(g.not, 200), eski });
  } catch (e) {
    // Fotoğraf ve not günlüğe yazılmaz.
    const h = e as { status?: number; name?: string };
    console.error("claude hatası", h.status ?? "", h.name ?? "");
    await iade();
    return h.status === 400 ? yanit(400, { hata: "foto" }) : yanit(503, { hata: "gecici" });
  }
  if (s.tur === "bozuk") {
    await iade();
    return yanit(502, { hata: "gecici" });
  }
  if (s.tur === "reddedildi") return yanit(422, { hata: "reddedildi", kalan: hak.kalan });
  console.log("öneri", s.model, s.girdi, s.cikti);
  return yanit(200, { ...s.oneri, kalan: hak.kalan });
}
