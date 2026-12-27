import React from "react";

export type CartaT = { rango: number; palo: "oros" | "copas" | "espadas" | "bastos" };

const COLOR: Record<CartaT["palo"], { a: string; b: string; tinta: string }> = {
  oros: { a: "#f6c94a", b: "#b07a12", tinta: "#8a5a00" },
  copas: { a: "#e8505b", b: "#8f1d2a", tinta: "#a3162a" },
  espadas: { a: "#7fb2ff", b: "#2a4f9a", tinta: "#1f4794" },
  bastos: { a: "#7fcf7a", b: "#2f6b2a", tinta: "#2c6a2a" },
};

const FIGURA: Record<number, string> = { 10: "SOTA", 11: "CABALLO", 12: "REY" };

export const valor = (c: CartaT) => (c.rango <= 7 ? c.rango : c.rango - 2);

// Özgün palo ikonları (100x100 viewBox)
export const Palo: React.FC<{ palo: CartaT["palo"]; size: number; id: string }> = ({ palo, size, id }) => {
  const c = COLOR[palo];
  const g = `g-${id}`;
  return (
    <svg width={size} height={size} viewBox="0 0 100 100" style={{ overflow: "visible" }}>
      <defs>
        <radialGradient id={g} cx="38%" cy="32%" r="75%">
          <stop offset="0%" stopColor="#fff" stopOpacity={0.85} />
          <stop offset="35%" stopColor={c.a} />
          <stop offset="100%" stopColor={c.b} />
        </radialGradient>
      </defs>
      {palo === "oros" && (
        <g>
          <circle cx="50" cy="50" r="42" fill={`url(#${g})`} stroke={c.b} strokeWidth="4" />
          <circle cx="50" cy="50" r="29" fill="none" stroke={c.b} strokeWidth="3" opacity={0.7} />
          {Array.from({ length: 8 }).map((_, i) => (
            <path
              key={i}
              d="M50 26 L54 44 L50 50 L46 44 Z"
              fill={c.b}
              opacity={0.75}
              transform={`rotate(${i * 45} 50 50)`}
            />
          ))}
          <circle cx="50" cy="50" r="6" fill={c.b} />
        </g>
      )}
      {palo === "copas" && (
        <g>
          <path d="M18 14 H82 Q84 56 54 62 L54 76 Q54 80 62 82 L70 84 Q72 92 50 92 Q28 92 30 84 L38 82 Q46 80 46 76 L46 62 Q16 56 18 14 Z" fill={`url(#${g})`} stroke={c.b} strokeWidth="3.5" strokeLinejoin="round" />
          <path d="M22 22 H78" stroke="#fff" strokeOpacity={0.55} strokeWidth="4" strokeLinecap="round" />
          <circle cx="50" cy="38" r="7" fill={c.b} opacity={0.6} />
        </g>
      )}
      {palo === "espadas" && (
        <g>
          <path d="M50 2 L58 16 L58 64 L42 64 L42 16 Z" fill={`url(#${g})`} stroke={c.b} strokeWidth="3" strokeLinejoin="round" />
          <path d="M50 8 L50 62" stroke="#fff" strokeOpacity={0.6} strokeWidth="2.5" />
          <rect x="24" y="63" width="52" height="9" rx="4.5" fill={c.b} />
          <rect x="45" y="72" width="10" height="17" rx="3" fill="#6b4a2b" />
          <circle cx="50" cy="93" r="6" fill={c.b} />
        </g>
      )}
      {palo === "bastos" && (
        <g>
          <path d="M43 95 Q38 56 32 18 Q34 4 50 3 Q66 4 68 18 Q62 56 57 95 Z" fill={`url(#${g})`} stroke={c.b} strokeWidth="3.5" strokeLinejoin="round" />
          {[
            [40, 26],
            [60, 36],
            [42, 50],
            [57, 64],
            [46, 78],
          ].map(([x, y], i) => (
            <ellipse key={i} cx={x} cy={y} rx="5.5" ry="4" fill={c.b} opacity={0.8} />
          ))}
          <path d="M44 12 Q42 40 46 88" stroke="#fff" strokeOpacity={0.45} strokeWidth="3" fill="none" />
        </g>
      )}
    </svg>
  );
};

export const CaraCarta: React.FC<{ c: CartaT; w: number; id: string }> = ({ c, w, id }) => {
  const h = w * 1.5;
  const col = COLOR[c.palo];
  const fig = FIGURA[c.rango];
  const num = String(c.rango);
  return (
    <div
      style={{
        position: "absolute",
        inset: 0,
        borderRadius: w * 0.09,
        background: "linear-gradient(160deg,#fffdf6 0%,#f5ecd6 100%)",
        boxShadow: "inset 0 0 0 2px rgba(0,0,0,0.08)",
        overflow: "hidden",
        backfaceVisibility: "hidden",
      }}
    >
      {/* iç çerçeve */}
      <div
        style={{
          position: "absolute",
          inset: w * 0.055,
          borderRadius: w * 0.06,
          border: `${Math.max(3, w * 0.018)}px solid ${col.tinta}`,
          opacity: 0.55,
        }}
      />
      {/* köşe numaraları */}
      {[0, 1].map((k) => (
        <div
          key={k}
          style={{
            position: "absolute",
            left: k ? undefined : w * 0.1,
            right: k ? w * 0.1 : undefined,
            top: k ? undefined : w * 0.07,
            bottom: k ? w * 0.07 : undefined,
            rotate: k ? "180deg" : "0deg",
            fontFamily: "Inter Display, Inter, sans-serif",
            fontWeight: 800,
            fontSize: w * (num.length > 1 ? 0.22 : 0.26),
            lineHeight: 1,
            color: col.tinta,
            letterSpacing: -1,
          }}
        >
          {num}
        </div>
      ))}
      {/* ana ikon */}
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          top: fig ? h * 0.2 : h * 0.24,
          display: "flex",
          justifyContent: "center",
          filter: "drop-shadow(0 6px 6px rgba(0,0,0,0.18))",
        }}
      >
        <Palo palo={c.palo} size={w * (fig ? 0.5 : 0.58)} id={id} />
      </div>
      {fig && (
        <>
          <div
            style={{
              position: "absolute",
              left: 0,
              right: 0,
              top: h * 0.6,
              textAlign: "center",
              fontFamily: "Inter Display, Inter, sans-serif",
              fontWeight: 800,
              fontSize: w * (fig.length > 4 ? 0.13 : 0.16),
              letterSpacing: 1,
              color: col.tinta,
            }}
          >
            {fig}
          </div>
          <div
            style={{
              position: "absolute",
              left: "50%",
              top: h * 0.73,
              translate: "-50% 0",
              padding: `${w * 0.015}px ${w * 0.07}px`,
              borderRadius: 999,
              background: col.tinta,
              color: "#fff",
              fontFamily: "Inter Display, Inter, sans-serif",
              fontWeight: 800,
              fontSize: w * 0.12,
              whiteSpace: "nowrap",
            }}
          >
            vale {valor(c)}
          </div>
        </>
      )}
    </div>
  );
};

export const DorsoCarta: React.FC<{ w: number; color: string; acento: string }> = ({ w, color, acento }) => (
  <div
    style={{
      position: "absolute",
      inset: 0,
      borderRadius: w * 0.09,
      background: `repeating-linear-gradient(45deg, ${color} 0 ${w * 0.06}px, rgba(255,255,255,0.06) ${w * 0.06}px ${w * 0.12}px)`,
      boxShadow: `inset 0 0 0 ${w * 0.04}px #fbf3df, inset 0 0 0 ${w * 0.055}px ${acento}`,
      backfaceVisibility: "hidden",
      transform: "rotateY(180deg)",
      display: "flex",
      alignItems: "center",
      justifyContent: "center",
    }}
  >
    <div
      style={{
        width: w * 0.42,
        height: w * 0.42,
        rotate: "45deg",
        border: `${w * 0.025}px solid ${acento}`,
        borderRadius: w * 0.05,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
      }}
    >
      <div
        style={{
          rotate: "-45deg",
          color: acento,
          fontFamily: "Inter Display, Inter, sans-serif",
          fontWeight: 800,
          fontSize: w * 0.15,
        }}
      >
        15
      </div>
    </div>
  </div>
);
