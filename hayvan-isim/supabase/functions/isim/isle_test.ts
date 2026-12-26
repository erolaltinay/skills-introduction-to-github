import { PGlite } from "npm:@electric-sql/pglite@0.3";
import Anthropic from "@anthropic-ai/sdk";
import { isimIste, type Istek, type Sonuc } from "./claude.ts";
import { type Hak, isle, type Ortam } from "./isle.ts";

const esit = (a: unknown, b: unknown, ne = "") => {
  if (JSON.stringify(a) !== JSON.stringify(b)) throw new Error(`${ne} beklenen ${JSON.stringify(b)}, gelen ${JSON.stringify(a)}`);
};
const FOTO = "/9j/" + "A".repeat(800);
const CIHAZ = "11111111-2222-4333-8444-555555555555";
const iyi = { foto: FOTO, cihaz: CIHAZ, cinsiyet: "Dişi", tarz: "Komik", not: "uykucu", eski: ["Pamuk"] };
const oneri = { hayvan: true, gordugum: "Gri kedi.", isimler: [{ isim: "Duman", neden: "Tüyleri duman gibi." }] };

const pg = new PGlite();
await pg.exec("create role anon; create role authenticated; create role service_role bypassrls;");
await pg.exec(await Deno.readTextFile(new URL("../../migrations/20261226210000_isim.sql", import.meta.url)));

async function kur(iste: (i: Istek) => Promise<Sonuc>, sinir: [number, number, number] = [3, 30, 50]) {
  await pg.exec("delete from public.isim_kullanim; delete from public.isim_bildirimler; set role service_role");
  const o: Ortam = {
    tuz: "t", sinir, iste,
    depo: {
      hakAl: async (t, c, i, s) => (await pg.query<{ r: Hak }>("select public.isim_hak_al($1,$2,$3,$4,$5,$6) r", [t, c, i, ...s])).rows[0].r,
      hakIade: async (t, c, i) => void await pg.query("select public.isim_hak_iade($1,$2,$3)", [t, c, i]),
      bildir: async (b) => void await pg.query("insert into public.isim_bildirimler(isim,neden,aciklama) values($1,$2,$3)", [b.isim, b.neden, b.aciklama]),
    },
  };
  return async (yol: string, govde: unknown, h: Record<string, string> = {}) => {
    const r = await isle(new Request("https://x.co/isim/" + yol, {
      method: "POST", headers: { origin: "https://localhost", ...h }, body: typeof govde === "string" ? govde : JSON.stringify(govde),
    }), o);
    return { d: r.status, v: await r.json(), h: r.headers };
  };
}
const tamam = () => Promise.resolve<Sonuc>({ tur: "tamam", oneri, model: "m", girdi: 1, cikti: 1 });

Deno.test("öneri verir, cihaz sınırında durur", async () => {
  const ist: Istek[] = [];
  const cagir = await kur((i) => (ist.push(i), tamam()));
  const a = await cagir("oner", iyi);
  esit([a.d, a.v.kalan, a.v.isimler[0].isim, a.h.get("access-control-allow-origin")], [200, 2, "Duman", "https://localhost"]);
  esit([ist[0].not, ist[0].eski], ["uykucu", ["Pamuk"]]);
  await cagir("oner", iyi);
  esit((await cagir("oner", iyi)).v.kalan, 0);
  const d = await cagir("oner", iyi);
  esit([d.d, d.v.hata, ist.length], [429, "kota_cihaz", 3]);
});

Deno.test("aynı anda gelen istekler sınırı aşamaz; genel ve IP tavanı çalışır", async () => {
  let n = 0;
  let cagir = await kur(() => (n++, tamam()), [100, 100, 5]);
  const r = await Promise.all(Array.from({ length: 12 }, () => cagir("oner", { ...iyi, cihaz: crypto.randomUUID() })));
  esit([n, r.filter((x) => x.v.hata === "kota_toplam").length], [5, 7]);
  cagir = await kur(tamam, [100, 1, 100]);
  await cagir("oner", iyi, { "x-forwarded-for": "1.1.1.1" });
  esit((await cagir("oner", iyi, { "x-forwarded-for": "1.1.1.1" })).v.hata, "kota_ip");
  esit((await cagir("oner", iyi, { "x-forwarded-for": "2.2.2.2" })).d, 200);
});

Deno.test("hatada kullanıcı hakkı geri verilir, genel sayaç kalır", async () => {
  let hata = 529;
  const cagir = await kur(() => Promise.reject({ status: hata }), [1, 30, 3]);
  for (const _ of [1, 2]) esit((await cagir("oner", iyi)).v.hata, "gecici");
  hata = 400;
  esit((await cagir("oner", iyi)).v.hata, "foto");
  esit((await cagir("oner", iyi)).v.hata, "kota_toplam");
});

Deno.test("bozuk istekler Claude'a gitmez ve hak harcamaz", async () => {
  let n = 0;
  const cagir = await kur(() => (n++, tamam()));
  for (const [g, kod] of [
    ["{", 400], [[], 400], [{ ...iyi, cihaz: "x" }, 400], [{ ...iyi, foto: "iVBOR" + "A".repeat(800) }, 400],
    [{ ...iyi, foto: FOTO + "<" }, 400], [{ ...iyi, tarz: "kötü" }, 400], [{ ...iyi, foto: "/9j/" + "A".repeat(1_700_000) }, 413],
  ] as [unknown, number][]) esit((await cagir("oner", g)).d, kod);
  esit((await cagir("baska", iyi)).d, 404);
  esit((await cagir("oner", iyi, { origin: "https://kotu.example" })).h.get("access-control-allow-origin"), null);
  esit(n, 1);
});

Deno.test("bildirim kaydedilir; anon tablolara ve fonksiyonlara erişemez", async () => {
  const cagir = await kur(tamam);
  esit((await cagir("bildir", { cihaz: CIHAZ, isim: "Kötü", neden: "n", aciklama: "a" })).d, 200);
  esit((await pg.query("select isim,neden,aciklama from public.isim_bildirimler")).rows, [{ isim: "Kötü", neden: "n", aciklama: "a" }]);
  await pg.exec("reset role; set role anon");
  for (const q of ["select * from public.isim_kullanim", "select * from public.isim_bildirimler", "select public.isim_hak_al('a','b','c',1,1,1)"]) {
    let engellendi = false;
    try { await pg.query(q); } catch { engellendi = true; }
    esit(engellendi, true, q);
  }
  await pg.exec("reset role");
});

Deno.test("Claude isteğinin biçimi ve yanıtın okunması", async () => {
  const giden: { url: string; g: Record<string, unknown>; h: Headers }[] = [];
  let yanit: Record<string, unknown> = {};
  const istemci = new Anthropic({
    apiKey: "k", maxRetries: 0,
    fetch: async (u: unknown, i?: RequestInit) => {
      giden.push({ url: String(u), g: JSON.parse(String(i!.body)), h: new Headers(i!.headers) });
      return Response.json({ id: "m", type: "message", role: "assistant", model: "x", usage: { input_tokens: 5, output_tokens: 6 }, ...yanit });
    },
  });
  const i: Istek = { foto: FOTO, cinsiyet: "Dişi", tarz: "Komik", not: "", eski: ["Pamuk"] };
  const metin = (v: unknown) => [{ type: "thinking", thinking: "", signature: "s" }, { type: "text", text: JSON.stringify(v) }];
  yanit = { stop_reason: "end_turn", content: metin({ hayvan: true, gordugum: "g", isimler: [{ isim: "pamuk", neden: "" }, { isim: "Duman", neden: "n" }, { isim: "DUMAN", neden: "n" }] }) };
  const a = await isimIste(istemci, "claude-opus-5-6", i);
  esit(a.tur === "tamam" && a.oneri.isimler, [{ isim: "Duman", neden: "n" }]);
  esit([giden[0].g.fallbacks, giden[0].h.get("anthropic-beta")?.includes("server-side-fallback-2026-07-01")], ["default", true]);
  await isimIste(istemci, "claude-haiku-5-5", i);
  esit(giden[1].g.fallbacks, undefined);
  yanit = { stop_reason: "refusal", content: [] };
  esit((await isimIste(istemci, "claude-opus-5-6", i)).tur, "reddedildi");
  yanit = { stop_reason: "max_tokens", content: [{ type: "text", text: '{"hayvan":tr' }] };
  esit((await isimIste(istemci, "claude-opus-5-6", i)).tur, "bozuk");
});
