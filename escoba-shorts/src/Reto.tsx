import React from "react";
import {
  AbsoluteFill,
  Easing,
  interpolate,
  Sequence,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { Audio } from "@remotion/media";
import { CaraCarta, CartaT, DorsoCarta, valor } from "./Carta";

export type Tema = { id: string; fondo1: string; fondo2: string; fieltro: string; acento: string; texto: string };

export type Puzzle = {
  tipo: "escoba" | "siete" | "maximo";
  numero: number;
  mesa: CartaT[];
  mano: CartaT[];
  respuesta: number;
  captura: number[];
  ecuacion: string;
  trampas: string[];
  pregunta: [string, string];
  logro: string;
  solucion: string;
  tema: Tema;
  voz?: Voz;
  corto?: boolean;
};

type Seg = { archivo: string; frames: number; texto: string };
export type Voz = Partial<Record<"hook" | "cuenta" | "solucion" | "ecuacion" | "logro" | "trampa" | "cta", Seg>>;

// Zaman çizelgesi (kare, 30 fps). Seslendirme varsa süreler ona göre uzar.
export const timeline = (p: Pick<Puzzle, "captura" | "voz" | "corto">) => {
  const c = !!p.corto;
  const v = p.voz ?? {};
  const len = (k: keyof Voz) => v[k]?.frames ?? 0;
  const dealStart = 14;
  const dealStep = c ? 5 : 7;
  const hl0 = c ? 26 : 34;
  const hlStep = c ? 5 : 7;
  const hookAt = 6;
  const countdown = Math.max(c ? 66 : 100, hookAt + len("hook") + (c ? 4 : 10));
  const secs = c ? 3 : 5;
  const countdownLen = secs * 30;
  const reveal = countdown + countdownLen;
  const solucionAt = reveal + 2;
  const eqStart = Math.max(reveal + hl0 + 6 + p.captura.length * hlStep, solucionAt + len("solucion") + 2);
  const capture = Math.max(reveal + (c ? 70 : 108), eqStart + len("ecuacion") + 8);
  const logroAt = capture + 10;
  const trampa = Math.max(capture + (c ? 40 : 72), logroAt + len("logro") + (c ? 6 : 12));
  const trampaVozAt = trampa + 8;
  const cta = Math.max(trampa + (c ? 60 : 130), trampaVozAt + len("trampa") + (c ? 8 : 15));
  const ctaVozAt = cta + 6;
  const total = cta + Math.max(c ? 55 : 95, len("cta") + (c ? 28 : 40));
  return { dealStart, dealStep, hl0, hlStep, secs, hookAt, countdown, countdownLen, reveal, solucionAt, eqStart, capture, logroAt, trampa, trampaVozAt, cta, ctaVozAt, total };
};

const FONT = "Inter Display, Inter, sans-serif";
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const easeOut = Easing.bezier(0.16, 1, 0.3, 1);

const FELT = { x: 60, y: 560, w: 960, h: 500 };
const HAND = { y: 1290, w: 236, gap: 44 };

const sfx = (name: string, from: number, volume = 1, key?: string) => (
  <Sequence key={key ?? `${name}-${from}`} from={Math.max(0, Math.round(from))} durationInFrames={60} layout="none">
    <Audio src={staticFile(`sfx/${name}.wav`)} volume={volume} />
  </Sequence>
);

export const Reto: React.FC<Puzzle> = (p) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const T = timeline(p);
  const th = p.tema;
  const n = p.mesa.length;
  const cw = n >= 5 ? 160 : 180;
  const gap = n >= 5 ? 22 : 30;
  const rowW = n * cw + (n - 1) * gap;
  const tableX0 = (FELT.w - rowW) / 2;
  const tableY = (FELT.h - cw * 1.5) / 2 + 10;
  const handX0 = (1080 - (3 * HAND.w + 2 * HAND.gap)) / 2;
  const handStart = T.dealStart + n * T.dealStep + 8;
  const R = T.reveal;
  const C = T.capture;
  const capSet = new Set(p.captura);
  const pop = (start: number, damping = 12) =>
    spring({ frame: frame - start, fps, config: { damping, stiffness: 170, mass: 0.7 } });

  // geri sayım
  const secsLeft = Math.ceil(interpolate(frame, [T.countdown, R], [T.secs, 0], clamp));
  const ringProg = interpolate(frame, [T.countdown, R], [1, 0], clamp);
  const timerIn = pop(T.countdown - 10, 14);
  const timerOut = interpolate(frame, [R + 4, R + 16], [1, 0], clamp);

  const eqStart = T.eqStart;
  const eqPop = pop(eqStart, 11);
  const eqOut = interpolate(frame, [T.trampa - 6, T.trampa + 6], [1, 0], clamp);
  const logroPop = pop(C + 10, 9);
  const logroOut = interpolate(frame, [T.trampa - 8, T.trampa + 4], [1, 0], clamp);
  const trampaIn = interpolate(frame, [T.trampa, T.trampa + 14], [0, 1], { ...clamp, easing: easeOut });
  const ctaIn = interpolate(frame, [T.cta, T.cta + 14], [0, 1], { ...clamp, easing: easeOut });

  const trampaGap = p.voz?.trampa ? Math.round(p.voz.trampa.frames / (p.trampas.length + 0.6)) : 22;
  const lineAt = (i: number) => T.trampaVozAt + 10 + i * trampaGap;
  const bgShift = interpolate(frame, [0, T.total], [0, 1]);

  return (
    <AbsoluteFill style={{ fontFamily: FONT, color: th.texto, overflow: "hidden" }}>
      {/* Arka plan */}
      <AbsoluteFill
        style={{
          background: `radial-gradient(120% 80% at ${30 + bgShift * 40}% 20%, ${th.fondo1} 0%, ${th.fondo2} 70%)`,
        }}
      />
      <AbsoluteFill
        style={{
          background: `repeating-linear-gradient(135deg, rgba(255,255,255,0.025) 0 2px, transparent 2px 22px)`,
        }}
      />

      {/* Üst etiket */}
      <div
        style={{
          position: "absolute",
          top: 118,
          left: 0,
          right: 0,
          display: "flex",
          justifyContent: "center",
                  }}
      >
        <div
          style={{
            padding: "12px 30px",
            borderRadius: 999,
            border: `3px solid ${th.acento}`,
            color: th.acento,
            fontWeight: 800,
            fontSize: 38,
            letterSpacing: 3,
          }}
        >
          RETO #{p.numero} · ESCOBA DEL 15
        </div>
      </div>

      {/* Soru */}
      <div style={{ position: "absolute", top: 200, left: 70, right: 70, textAlign: "center" }}>
        {p.pregunta.map((line, i) => (
          <div
            key={i}
            style={{
              fontSize: i === 0 ? 76 : 104,
              fontWeight: 800,
              lineHeight: 1.08,
              letterSpacing: -1.5,
              color: i === 1 ? th.acento : th.texto,
              textShadow: "0 6px 24px rgba(0,0,0,0.45)",
              scale: String(interpolate(frame, [0, 16 + i * 4], [1.08, 1], { ...clamp, easing: easeOut })),
            }}
          >
            {line}
          </div>
        ))}
      </div>

      {/* Masa (2.5D) */}
      <div style={{ position: "absolute", left: FELT.x, top: FELT.y, width: FELT.w, height: FELT.h, perspective: 1600 }}>
        <div
          style={{
            position: "absolute",
            inset: 0,
            transformStyle: "preserve-3d",
            transform: `rotateX(${interpolate(frame, [0, 30], [26, 14], { ...clamp, easing: easeOut })}deg)`,
            transformOrigin: "50% 60%",
          }}
        >
          <div
            style={{
              position: "absolute",
              inset: 0,
              borderRadius: 56,
              background: `radial-gradient(90% 90% at 50% 40%, ${th.fieltro} 0%, ${th.fondo2} 140%)`,
              boxShadow: `0 40px 80px rgba(0,0,0,0.55), inset 0 0 0 10px rgba(0,0,0,0.25), inset 0 0 0 14px ${th.acento}55, inset 0 0 120px rgba(0,0,0,0.45)`,
            }}
          />
          {p.mesa.map((c, i) => {
            const st = T.dealStart + i * T.dealStep;
            const d = spring({ frame: frame - st, fps, config: { damping: 16, stiffness: 120, mass: 0.8 } });
            const flip = interpolate(frame, [st + 8, st + 22], [180, 0], { ...clamp, easing: easeOut });
            const x = tableX0 + i * (cw + gap);
            const fromX = FELT.w + 120;
            const fromY = -260;
            const inCap = capSet.has(i);
            const hl = inCap ? pop(R + T.hl0 + p.captura.indexOf(i) * T.hlStep, 12) : 0;
            const fly = inCap
              ? interpolate(frame, [C + p.captura.indexOf(i) * 3, C + 22 + p.captura.indexOf(i) * 3], [0, 1], {
                  ...clamp,
                  easing: Easing.bezier(0.6, 0, 0.8, 0.4),
                })
              : 0;
            const dim = !inCap ? interpolate(frame, [R + 30, R + 44], [1, 0.45], clamp) : 1;
            const restoreDim = interpolate(frame, [T.trampa, T.trampa + 10], [0, 1], clamp);
            const tx = interpolate(d, [0, 1], [fromX, x]) + fly * (FELT.w + 200 - x);
            const ty = interpolate(d, [0, 1], [fromY, tableY]) - hl * 18 + fly * -420;
            const rot = interpolate(d, [0, 1], [-28, (i - (n - 1) / 2) * 1.5]) + fly * 40;
            return (
              <div
                key={i}
                style={{
                  position: "absolute",
                  left: 0,
                  top: 0,
                  width: cw,
                  height: cw * 1.5,
                  translate: `${tx}px ${ty}px`,
                  rotate: `${rot}deg`,
                  scale: String(1 + hl * 0.06 - fly * 0.4),
                  opacity: frame < st ? 0 : (1 - fly * 0.9) * (dim + (1 - dim) * restoreDim),
                }}
              >
                <div
                  style={{
                    position: "absolute",
                    inset: 0,
                    transformStyle: "preserve-3d",
                    transform: `rotateY(${flip}deg)`,
                    borderRadius: cw * 0.09,
                    boxShadow: `0 ${14 + hl * 16}px ${26 + hl * 20}px rgba(0,0,0,0.45)${hl > 0.05 ? `, 0 0 0 ${6 * hl}px ${th.acento}` : ""}`,
                  }}
                >
                  <CaraCarta c={c} w={cw} id={`m${i}`} />
                  <DorsoCarta w={cw} color={th.fondo2} acento={th.acento} />
                </div>
                {inCap && hl > 0.02 && (
                  <div
                    style={{
                      position: "absolute",
                      left: "50%",
                      top: -58,
                      translate: "-50% 0",
                      scale: String(hl),
                      width: 76,
                      height: 76,
                      borderRadius: 999,
                      background: th.acento,
                      color: th.fondo2,
                      fontWeight: 800,
                      fontSize: 44,
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      boxShadow: "0 8px 18px rgba(0,0,0,0.4)",
                    }}
                  >
                    {valor(c)}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Geri sayım halkası */}
      {frame >= T.countdown - 10 && timerOut > 0 && (
        <div
          style={{
            position: "absolute",
            left: 540 - 82,
            top: 1105,
            width: 164,
            height: 164,
            scale: String(timerIn * timerOut),
          }}
        >
          <svg width={164} height={164} viewBox="0 0 164 164">
            <circle cx="82" cy="82" r="70" fill="rgba(0,0,0,0.45)" stroke="rgba(255,255,255,0.15)" strokeWidth="12" />
            <circle
              cx="82"
              cy="82"
              r="70"
              fill="none"
              stroke={secsLeft <= 2 ? "#ff6b6b" : th.acento}
              strokeWidth="12"
              strokeLinecap="round"
              strokeDasharray={2 * Math.PI * 70}
              strokeDashoffset={2 * Math.PI * 70 * (1 - ringProg)}
              transform="rotate(-90 82 82)"
            />
          </svg>
          <div
            style={{
              position: "absolute",
              inset: 0,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              fontSize: 78,
              fontWeight: 800,
              scale: String(1 + 0.18 * Math.max(0, 1 - ((frame - T.countdown) % 30) / 8)),
            }}
          >
            {Math.max(secsLeft, 0)}
          </div>
        </div>
      )}
      {/* Pausa ipucu */}
      <div
        style={{
          position: "absolute",
          top: 1140,
          left: 70,
          width: 300,
          fontSize: 40,
          fontWeight: 700,
          lineHeight: 1.1,
          opacity: interpolate(frame, [T.countdown, T.countdown + 10, R - 4, R + 6], [0, 0.9, 0.9, 0], clamp),
        }}
      >
        Pausa
        <br />y piensa
      </div>
      <div
        style={{
          position: "absolute",
          top: 1140,
          right: 70,
          width: 300,
          textAlign: "right",
          fontSize: 40,
          fontWeight: 700,
          lineHeight: 1.1,
          opacity: interpolate(frame, [T.countdown, T.countdown + 10, R - 4, R + 6], [0, 0.9, 0.9, 0], clamp),
        }}
      >
        Tu mano
        <br />
        <span style={{ color: th.acento }}>↓</span>
      </div>

      {/* El kartları */}
      {p.mano.map((c, j) => {
        const st = handStart + j * T.dealStep;
        const d = spring({ frame: frame - st, fps, config: { damping: 15, stiffness: 120, mass: 0.8 } });
        const ok = j === p.respuesta;
        const lift = ok ? pop(R + 12, 13) : 0;
        const wrong = !ok ? interpolate(frame, [R + 4, R + 16], [0, 1], clamp) : 0;
        const xPop = !ok ? pop(R + 8, 10) : 0;
        const fly = ok ? interpolate(frame, [C, C + 22], [0, 1], { ...clamp, easing: Easing.bezier(0.6, 0, 0.8, 0.4) }) : 0;
        const fadeT = interpolate(frame, [T.trampa, T.trampa + 12], [1, 0.08], clamp);
        const x = handX0 + j * (HAND.w + HAND.gap);
        const baseRot = (j - 1) * 5;
        const baseY = HAND.y + Math.abs(j - 1) * 18;
        return (
          <div
            key={j}
            style={{
              position: "absolute",
              left: 0,
              top: 0,
              width: HAND.w,
              height: HAND.w * 1.5,
              translate: `${x + fly * (1080 - x)}px ${interpolate(d, [0, 1], [1950, baseY]) - lift * 70 - fly * 900}px`,
              rotate: `${baseRot * (1 - lift) + fly * 30}deg`,
              scale: String(1 + lift * 0.08 - fly * 0.5),
              opacity: frame < st ? 0 : (1 - fly) * (1 - wrong * 0.6) * fadeT,
              filter: wrong > 0 ? `saturate(${1 - wrong * 0.8})` : undefined,
            }}
          >
            <div
              style={{
                position: "absolute",
                inset: 0,
                borderRadius: HAND.w * 0.09,
                boxShadow: `0 22px 40px rgba(0,0,0,0.5)${lift > 0.05 ? `, 0 0 0 ${8 * lift}px ${th.acento}, 0 0 ${60 * lift}px ${th.acento}` : ""}`,
              }}
            >
              <CaraCarta c={c} w={HAND.w} id={`h${j}`} />
            </div>
            {!ok && xPop > 0.01 && frame < T.trampa && (
              <svg
                width={HAND.w}
                height={HAND.w * 1.5}
                viewBox="0 0 100 150"
                style={{ position: "absolute", inset: 0, scale: String(xPop) }}
              >
                <path d="M22 42 L78 108 M78 42 L22 108" stroke="#ff4d4d" strokeWidth="12" strokeLinecap="round" />
              </svg>
            )}
          </div>
        );
      })}

      {/* Ecuación */}
      {frame >= eqStart && (
        <div
          style={{
            position: "absolute",
            top: 1112,
            left: 0,
            right: 0,
            display: "flex",
            justifyContent: "center",
            scale: String(eqPop),
            opacity: eqOut,
          }}
        >
          <div
            style={{
              padding: "18px 44px",
              borderRadius: 999,
              background: th.acento,
              color: th.fondo2,
              fontSize: 76,
              fontWeight: 800,
              letterSpacing: -1,
              boxShadow: "0 14px 40px rgba(0,0,0,0.5)",
            }}
          >
            {p.ecuacion}
          </div>
        </div>
      )}

      {/* Logro */}
      {frame >= C + 10 && (
        <div
          style={{
            position: "absolute",
            top: FELT.y + 150,
            left: 0,
            right: 0,
            textAlign: "center",
            fontSize: p.logro.length > 10 ? 124 : 150,
            fontWeight: 900,
            letterSpacing: -2,
            color: th.acento,
            WebkitTextStroke: `4px ${th.fondo2}`,
            textShadow: `0 10px 0 ${th.fondo2}, 0 24px 50px rgba(0,0,0,0.6)`,
            scale: String(logroPop),
            rotate: `${interpolate(logroPop, [0, 1], [-14, -5])}deg`,
            opacity: logroOut,
          }}
        >
          {p.logro}
        </div>
      )}

      {/* Çözüm + tuzak */}
      {frame >= T.trampa && (
        <div
          style={{
            position: "absolute",
            left: 70,
            right: 70,
            top: 1090,
            padding: "40px 44px",
            borderRadius: 40,
            background: "rgba(0,0,0,0.62)",
            border: `3px solid ${th.acento}66`,
            opacity: trampaIn * (1 - ctaIn),
            translate: `0px ${(1 - trampaIn) * 60}px`,
          }}
        >
          <div style={{ fontSize: 54, fontWeight: 800, color: th.acento, marginBottom: 18 }}>{p.solucion}</div>
          <div style={{ fontSize: 40, fontWeight: 800, letterSpacing: 2, opacity: 0.75, marginBottom: 12 }}>LA TRAMPA</div>
          {p.trampas.map((t, i) => (
            <div
              key={i}
              style={{
                fontSize: 44,
                fontWeight: 600,
                lineHeight: 1.25,
                marginTop: 14,
                opacity: interpolate(frame, [lineAt(i), lineAt(i) + 12], [0, 1], clamp),
              }}
            >
              {t}
            </div>
          ))}
        </div>
      )}

      {/* Değer hatırlatıcı */}
      <div
        style={{
          position: "absolute",
          bottom: 118,
          left: 0,
          right: 0,
          display: "flex",
          justifyContent: "center",
          opacity: interpolate(frame, [handStart + 20, handStart + 32], [0, 0.95], clamp) * (1 - ctaIn),
        }}
      >
        <div
          style={{
            padding: "14px 34px",
            borderRadius: 999,
            background: "rgba(0,0,0,0.4)",
            fontSize: 40,
            fontWeight: 700,
          }}
        >
          Sota <b style={{ color: th.acento }}>8</b> · Caballo <b style={{ color: th.acento }}>9</b> · Rey{" "}
          <b style={{ color: th.acento }}>10</b>
        </div>
      </div>

      {/* CTA */}
      {frame >= T.cta && (
        <AbsoluteFill
          style={{
            background: `linear-gradient(180deg, ${th.fondo2}00 0%, ${th.fondo2}ee 35%, ${th.fondo2} 100%)`,
            opacity: ctaIn,
            display: "flex",
            alignItems: "center",
            justifyContent: "flex-end",
            flexDirection: "column",
            paddingBottom: 260,
            textAlign: "center",
          }}
        >
          <div style={{ fontSize: 92, fontWeight: 800, lineHeight: 1.08, letterSpacing: -1.5, padding: "0 80px" }}>
            ¿Cuántos segundos <span style={{ color: th.acento }}>tardaste?</span>
          </div>
          <div style={{ fontSize: 50, fontWeight: 600, marginTop: 30, opacity: 0.85 }}>Escríbelo en los comentarios</div>
          <div
            style={{
              marginTop: 60,
              padding: "20px 44px",
              borderRadius: 999,
              background: th.acento,
              color: th.fondo2,
              fontSize: 48,
              fontWeight: 800,
              scale: String(pop(T.cta + 16, 10)),
            }}
          >
            Un reto nuevo cada día
          </div>
        </AbsoluteFill>
      )}

      {/* Ses */}
      <Audio src={staticFile(`musica/reto_${String(p.numero).padStart(3, "0")}.wav`)} volume={(f) => (p.voz ? 0.18 : 0.32) * interpolate(f, [T.total - 25, T.total - 2], [1, 0], clamp)} />
      {sfx("whoosh", 0, 0.7)}
      {p.mesa.map((_, i) => sfx("reparto", T.dealStart + i * T.dealStep, 0.8, `r${i}`))}
      {p.mesa.map((_, i) => sfx("giro", T.dealStart + i * T.dealStep + 12, 0.6, `g${i}`))}
      {p.mano.map((_, j) => sfx("reparto", handStart + j * T.dealStep, 0.8, `h${j}`))}
      {Array.from({ length: T.secs }, (_, k) => k).map((k) => sfx(k >= T.secs - 2 ? "tac" : "tic", T.countdown + k * 30, k >= T.secs - 2 ? 0.9 : 0.7, `t${k}`))}
      {sfx("error", R + 8, 0.7)}
      {p.captura.map((_, k) => sfx("pop", R + T.hl0 + k * T.hlStep, 0.6, `p${k}`))}
      {sfx("pop", eqStart, 0.8, "eq")}
      {sfx("barrido", C, 0.9)}
      {sfx("acierto", C + 8, 0.9)}
      {sfx("whoosh", T.cta, 0.5, "cta")}
      {(
        [
          ["hook", T.hookAt],
          ["cuenta", T.countdown + 2],
          ["solucion", T.solucionAt],
          ["ecuacion", T.eqStart],
          ["logro", T.logroAt],
          ["trampa", T.trampaVozAt],
          ["cta", T.ctaVozAt],
        ] as const
      ).map(([k, at]) =>
        p.voz?.[k] ? (
          <Sequence key={`voz-${k}`} from={at} durationInFrames={p.voz[k]!.frames + 10} layout="none">
            <Audio src={staticFile(p.voz[k]!.archivo)} volume={1} />
          </Sequence>
        ) : null,
      )}
    </AbsoluteFill>
  );
};
