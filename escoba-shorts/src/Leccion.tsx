import React from "react";
import {
  AbsoluteFill,
  Audio,
  Easing,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { CaraCarta, CartaT, valor } from "./Carta";

type Seg = { archivo: string; inicio: number; frames: number; texto: string };
type Etiqueta = { texto: string; color: "rojo" | "verde" | "oro" };
type Visual =
  | { tipo: "cartas"; cartas: CartaT[]; marcar?: number[] }
  | { tipo: "abanico"; cartas: CartaT[] }
  | { tipo: "mesa"; mesa: CartaT[]; falta?: CartaT; escoba?: boolean; suma?: boolean; etiqueta?: Etiqueta }
  | { tipo: "lista"; items: string[] }
  | { tipo: "numero"; valor: string; sub: string; color?: "rojo" };
type Escena = { texto: string; voz: string | string[]; visual: Visual; segs: Seg[]; inicio: number; dur: number };
export type LeccionT = { numero: number; escenas: Escena[]; total: number };

const C = { papel: "#fff8e7", papel2: "#f3e9cf", tinta: "#0d3b2e", verde: "#14684f", oro: "#f2c14e", rojo: "#c0392b", ok: "#2e9e5b" };
const COL = { rojo: C.rojo, verde: C.ok, oro: C.oro };
const FONT = "Inter Display, Inter, sans-serif";
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const easeOut = Easing.bezier(0.16, 1, 0.3, 1);
const PANEL = { x: 60, y: 610, w: 960, h: 620 };

const sfx = (name: string, from: number, volume: number, key: string) => (
  <Sequence key={key} from={Math.max(0, Math.round(from))} durationInFrames={60}>
    <Audio src={staticFile(`sfx/${name}.wav`)} volume={volume} />
  </Sequence>
);

const Titular: React.FC<{ texto: string; f: number; dur: number }> = ({ texto, f, dur }) => {
  const inn = interpolate(f, [0, 12], [0, 1], { ...clamp, easing: easeOut });
  const out = interpolate(f, [dur - 8, dur], [1, 0], clamp);
  const marker = interpolate(f, [10, 26], [0, 100], { ...clamp, easing: easeOut });
  const partes = texto.split("**");
  return (
    <div
      style={{
        position: "absolute", top: 230, left: 70, right: 70, height: 340, display: "flex",
        alignItems: "center", justifyContent: "center", textAlign: "center",
        opacity: inn * out, translate: `0 ${(1 - inn) * 30}px`,
      }}
    >
      <div style={{ fontSize: texto.length > 26 ? 84 : 96, fontWeight: 900, lineHeight: 1.08, letterSpacing: -2, color: C.tinta }}>
        {partes.map((p, i) =>
          i % 2 ? (
            <span
              key={i}
              style={{
                backgroundImage: `linear-gradient(${C.oro}, ${C.oro})`, backgroundRepeat: "no-repeat",
                backgroundSize: `${marker}% 38%`, backgroundPosition: "0 88%", padding: "0 6px",
              }}
            >
              {p}
            </span>
          ) : (
            <span key={i}>{p}</span>
          ),
        )}
      </div>
    </div>
  );
};

const fila = (n: number, maxW: number, w: number, gap: number) => {
  const cw = Math.min(w, (maxW - (n - 1) * gap) / n);
  const total = n * cw + (n - 1) * gap;
  return { cw, x0: (PANEL.w - total) / 2, step: cw + gap };
};

const VisualEscena: React.FC<{ e: Escena; f: number; si: number }> = ({ e, f, si }) => {
  const { fps } = useVideoConfig();
  const v = e.visual;
  const pop = (start: number, damping = 12) => spring({ frame: f - start, fps, config: { damping, stiffness: 170, mass: 0.7 } });
  const seg2 = e.segs[1]?.inicio ?? Math.round(e.dur * 0.45);
  const id = (k: string) => `l${si}-${k}`;

  if (v.tipo === "cartas" || v.tipo === "abanico") {
    const n = v.cartas.length;
    const w = n === 1 ? 300 : n === 2 ? 250 : n === 3 ? 220 : 190;
    const { cw, x0, step } = fila(n, 880, w, v.tipo === "abanico" ? -40 : 30);
    const marcar = new Set(v.tipo === "cartas" ? v.marcar ?? [] : []);
    const markAt = Math.round(e.dur * 0.3);
    const glow = interpolate(f, [markAt, markAt + 12], [0, 1], clamp);
    return (
      <>
        {v.cartas.map((c, i) => {
          const p = pop(4 + i * 5);
          const rot = v.tipo === "abanico" ? (i - (n - 1) / 2) * 16 : 0;
          const lift = marcar.has(i) ? glow * 40 : 0;
          const dim = marcar.size && !marcar.has(i) ? 1 - glow * 0.45 : 1;
          return (
            <div
              key={i}
              style={{
                position: "absolute", left: x0 + i * step, top: (PANEL.h - cw * 1.5) / 2 - lift + (v.tipo === "abanico" ? Math.abs(i - (n - 1) / 2) * 30 : 0),
                width: cw, height: cw * 1.5, scale: String(p), rotate: `${rot}deg`, transformOrigin: "50% 120%", opacity: dim,
                filter: marcar.has(i) ? `drop-shadow(0 0 ${28 * glow}px ${C.oro})` : "drop-shadow(0 16px 20px rgba(0,0,0,.35))",
              }}
            >
              <CaraCarta c={c} w={cw} id={id(`c${i}`)} />
            </div>
          );
        })}
      </>
    );
  }

  if (v.tipo === "mesa") {
    const n = v.mesa.length + (v.falta ? 1 : 0);
    const { cw, x0, step } = fila(n, 880, 180, 26);
    const top = 56;
    const suma = v.mesa.reduce((s, c) => s + valor(c), 0);
    const llega = seg2 + 6;
    const fly = v.falta ? interpolate(f, [llega, llega + 14], [0, 1], { ...clamp, easing: easeOut }) : 0;
    const res = v.falta ? pop(llega + 14, 10) : 0;
    const showSuma = v.suma !== false;
    const sumaShown = Math.round(interpolate(f, [8, 26], [0, suma], clamp));
    const etAt = e.segs[1] ? e.segs[1].inicio + 4 : Math.round(e.dur * 0.45);
    const etPop = v.etiqueta ? pop(etAt, 10) : 0;
    return (
      <>
        {v.mesa.map((c, i) => (
          <div key={i} style={{ position: "absolute", left: x0 + i * step, top, width: cw, height: cw * 1.5, scale: String(pop(3 + i * 4)), filter: "drop-shadow(0 14px 16px rgba(0,0,0,.35))" }}>
            <CaraCarta c={c} w={cw} id={id(`m${i}`)} />
          </div>
        ))}
        {v.falta && (
          <>
            <div
              style={{
                position: "absolute", left: x0 + v.mesa.length * step, top, width: cw, height: cw * 1.5, borderRadius: cw * 0.09,
                border: `5px dashed ${C.oro}`, display: "flex", alignItems: "center", justifyContent: "center",
                color: C.oro, fontWeight: 900, fontSize: cw * 0.5, opacity: 1 - fly,
              }}
            >
              ?
            </div>
            <div
              style={{
                position: "absolute", left: x0 + v.mesa.length * step, top: top + (1 - fly) * 700, width: cw, height: cw * 1.5, opacity: fly,
                rotate: `${(1 - fly) * 14}deg`, filter: `drop-shadow(0 0 ${24 * res}px ${C.oro})`,
              }}
            >
              <CaraCarta c={v.falta} w={cw} id={id("f")} />
            </div>
          </>
        )}
        {showSuma && (
          <div style={{ position: "absolute", left: 0, right: 0, top: top + cw * 1.5 + 34, display: "flex", justifyContent: "center", gap: 20 }}>
            <div style={{ background: C.papel, color: C.tinta, borderRadius: 999, padding: "14px 40px", fontWeight: 900, fontSize: 64, scale: String(pop(8)) }}>
              {v.falta && res > 0.05 ? `${suma} + ${valor(v.falta)} = 15` : `Mesa: ${sumaShown}`}
            </div>
          </div>
        )}
        {v.falta && v.escoba && (
          <div
            style={{
              position: "absolute", left: 0, right: 0, top: top + cw * 1.5 + 150, textAlign: "center", fontWeight: 900, fontSize: 88,
              color: C.oro, letterSpacing: 2, scale: String(res), textShadow: "0 8px 24px rgba(0,0,0,.45)",
            }}
          >
            ¡ESCOBA!
          </div>
        )}
        {v.etiqueta && (
          <div style={{ position: "absolute", left: 0, right: 0, top: top + cw * 1.5 + (showSuma ? 158 : 70), display: "flex", justifyContent: "center" }}>
            <div
              style={{
                background: COL[v.etiqueta.color], color: v.etiqueta.color === "oro" ? C.tinta : "#fff", borderRadius: 18,
                padding: "12px 34px", fontWeight: 900, fontSize: 64, letterSpacing: 2, scale: String(etPop), rotate: `${(1 - etPop) * -8}deg`,
              }}
            >
              {v.etiqueta.texto}
            </div>
          </div>
        )}
      </>
    );
  }

  if (v.tipo === "lista") {
    const off = e.segs.length - v.items.length;
    const at = (i: number) => (e.segs[i + off]?.inicio ?? 10 + i * 20) - 2;
    const h = Math.min(118, (PANEL.h - 80) / v.items.length);
    return (
      <div style={{ position: "absolute", left: 70, right: 70, top: (PANEL.h - h * v.items.length) / 2 }}>
        {v.items.map((it, i) => {
          const p = interpolate(f, [at(i), at(i) + 10], [0, 1], { ...clamp, easing: easeOut });
          return (
            <div key={i} style={{ height: h, display: "flex", alignItems: "center", gap: 30, opacity: p, translate: `${(1 - p) * -60}px 0` }}>
              <div
                style={{
                  width: h * 0.72, height: h * 0.72, borderRadius: "50%", background: C.oro, color: C.tinta, flexShrink: 0,
                  display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 900, fontSize: h * 0.4,
                }}
              >
                {i + 1}
              </div>
              <div style={{ color: C.papel, fontWeight: 800, fontSize: Math.min(62, h * 0.52) }}>{it}</div>
            </div>
          );
        })}
      </div>
    );
  }

  // numero
  const p = pop(4, 9);
  return (
    <div style={{ position: "absolute", inset: 0, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center" }}>
      <div
        style={{
          fontWeight: 900, fontSize: v.valor.length > 4 ? 190 : 300, lineHeight: 1, letterSpacing: -6,
          color: v.color === "rojo" ? "#ff7b6b" : C.oro, scale: String(p), textShadow: "0 12px 40px rgba(0,0,0,.4)",
        }}
      >
        {v.valor}
      </div>
      <div style={{ marginTop: 26, color: C.papel, fontWeight: 700, fontSize: 56, opacity: interpolate(f, [12, 24], [0, 1], clamp) }}>{v.sub}</div>
    </div>
  );
};

export const Leccion: React.FC<LeccionT> = (L) => {
  const frame = useCurrentFrame();
  const si = Math.max(0, L.escenas.findIndex((e) => frame >= e.inicio && frame < e.inicio + e.dur));
  const e = L.escenas[si];
  const f = frame - e.inicio;
  const panelIn = interpolate(frame, [0, 16], [0, 1], { ...clamp, easing: easeOut });
  const visIn = interpolate(f, [0, 8], [0, 1], clamp) * interpolate(f, [e.dur - 8, e.dur], [1, 0], clamp);
  const seg = [...e.segs].reverse().find((s) => f >= s.inicio - 2) ?? e.segs[0];
  const capIn = interpolate(f, [seg.inicio - 2, seg.inicio + 6], [0, 1], clamp) * interpolate(f, [e.dur - 6, e.dur], [1, 0], clamp);
  const last = L.escenas.length - 1;

  return (
    <AbsoluteFill style={{ fontFamily: FONT, overflow: "hidden", background: `radial-gradient(120% 90% at 50% 20%, ${C.papel} 0%, ${C.papel2} 100%)` }}>
      <AbsoluteFill style={{ background: "repeating-linear-gradient(0deg, rgba(13,59,46,.035) 0 2px, transparent 2px 56px)" }} />

      {/* İlerleme çubuğu */}
      <div style={{ position: "absolute", top: 70, left: 90, right: 90, height: 12, borderRadius: 6, background: "rgba(13,59,46,.12)" }}>
        <div style={{ width: `${(frame / L.total) * 100}%`, height: "100%", borderRadius: 6, background: C.verde }} />
      </div>

      {/* Üst etiket (filigran) */}
      <div style={{ position: "absolute", top: 118, left: 0, right: 0, display: "flex", justifyContent: "center" }}>
        <div style={{ padding: "12px 30px", borderRadius: 999, background: C.tinta, color: C.oro, fontWeight: 800, fontSize: 36, letterSpacing: 3 }}>
          LECCIÓN #{L.numero} · @RETODECARTAS
        </div>
      </div>

      <Titular key={`t${si}`} texto={e.texto} f={f} dur={si === last ? e.dur + 20 : e.dur} />

      {/* Görsel panel */}
      <div
        style={{
          position: "absolute", left: PANEL.x, top: PANEL.y, width: PANEL.w, height: PANEL.h, borderRadius: 44, overflow: "hidden",
          background: `radial-gradient(110% 90% at 50% 30%, ${C.verde} 0%, ${C.tinta} 75%)`,
          boxShadow: "0 30px 60px rgba(13,59,46,.35), inset 0 0 0 8px rgba(242,193,78,.35)", scale: String(0.9 + 0.1 * panelIn), opacity: panelIn,
        }}
      >
        <AbsoluteFill style={{ background: "repeating-linear-gradient(135deg, rgba(255,255,255,.03) 0 3px, transparent 3px 26px)" }} />
        <AbsoluteFill style={{ opacity: si === last ? interpolate(f, [0, 8], [0, 1], clamp) : visIn }}>
          <VisualEscena key={`v${si}`} e={e} f={f} si={si} />
        </AbsoluteFill>
      </div>

      {/* Altyazı */}
      <div style={{ position: "absolute", top: 1290, left: 80, right: 80, display: "flex", justifyContent: "center", opacity: capIn }}>
        <div style={{ background: "rgba(13,59,46,.92)", color: "#fff", borderRadius: 26, padding: "20px 34px", fontSize: 44, fontWeight: 700, lineHeight: 1.25, textAlign: "center" }}>
          {seg.texto}
        </div>
      </div>

      {/* Ses */}
      <Audio
        src={staticFile(`musica/leccion_${String(L.numero).padStart(2, "0")}.wav`)}
        volume={(fr) => 0.13 * interpolate(fr, [L.total - 30, L.total - 2], [1, 0], clamp)}
      />
      {L.escenas.map((es, i) => (
        <React.Fragment key={i}>
          {i > 0 && sfx("whoosh", es.inicio - 4, 0.25, `w${i}`)}
          {es.visual.tipo === "mesa" && es.visual.falta && sfx("acierto", es.inicio + (es.segs[1]?.inicio ?? Math.round(es.dur * 0.45)) + 18, 0.4, `a${i}`)}
          {es.visual.tipo === "mesa" && es.visual.etiqueta && sfx("pop", es.inicio + (es.segs[1] ? es.segs[1].inicio + 4 : Math.round(es.dur * 0.45)), 0.45, `e${i}`)}
          {es.segs.map((s, j) => (
            <Sequence key={j} from={es.inicio + s.inicio} durationInFrames={s.frames + 4}>
              <Audio src={staticFile(s.archivo)} volume={1} />
            </Sequence>
          ))}
        </React.Fragment>
      ))}
    </AbsoluteFill>
  );
};
