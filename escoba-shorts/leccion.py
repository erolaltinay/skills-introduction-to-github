#!/usr/bin/env python3
"""Lección videoları için seslendirme, müzik ve zamanlama.

public/lecciones/leccion_NN.json dosyasını okur. Her sahnenin 'voz' metnini
(tek metin ya da cümle listesi) Kokoro ile seslendirir, müziği üretir ve
sahnelerin başlangıç/süre bilgisini aynı JSON'a yazar. Video bu bilgiye göre
çizilir (src/Leccion.tsx).

Kullanım:
  python leccion.py public/lecciones/leccion_01.json [--voz ef_dora] [--modelos models]
Render:
  npx remotion render Leccion out/leccion_01.mp4 --props=public/lecciones/leccion_01.json
"""
import argparse, json, math, pathlib, sys

FPS = 30
LEAD, LEAD0, GAP, TAIL, TAIL_FIN = 10, 20, 8, 16, 50


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lecciones", nargs="+")
    ap.add_argument("--voz", default="ef_dora")
    ap.add_argument("--velocidad", type=float, default=1.05)
    ap.add_argument("--modelos", default="models")
    a = ap.parse_args()
    try:
        from kokoro_onnx import Kokoro
        import soundfile as sf
        import numpy as np
    except ImportError:
        sys.exit("Eksik paket: pip install kokoro-onnx soundfile")
    sys.path.insert(0, str(pathlib.Path(__file__).parent))
    from sonido import musica, guardar

    m = pathlib.Path(a.modelos)
    k = Kokoro(str(m / "kokoro-v1.0.onnx"), str(m / "voices-v1.0.bin"))
    vdir, mdir = pathlib.Path("public/voz"), pathlib.Path("public/musica")
    vdir.mkdir(parents=True, exist_ok=True)
    mdir.mkdir(parents=True, exist_ok=True)

    for f in map(pathlib.Path, a.lecciones):
        L = json.loads(f.read_text())
        n = f"{L['numero']:02d}"
        t = 0
        for si, e in enumerate(L["escenas"]):
            textos = e["voz"] if isinstance(e["voz"], list) else [e["voz"]]
            lead = LEAD0 if si == 0 else LEAD
            rel = lead
            segs = []
            for j, texto in enumerate(textos):
                audio, sr = k.create(texto, voice=a.voz, speed=a.velocidad, lang="es")
                idx = np.where(np.abs(audio) > 0.01)[0]
                if len(idx):
                    audio = audio[max(0, idx[0] - int(sr * 0.03)): idx[-1] + int(sr * 0.08)]
                audio = audio / (np.abs(audio).max() + 1e-9) * 0.9
                nombre = f"leccion_{n}_s{si}_{j}.wav"
                sf.write(vdir / nombre, audio, sr)
                fr = math.ceil(len(audio) / sr * FPS)
                segs.append({"archivo": f"voz/{nombre}", "inicio": rel, "frames": fr, "texto": texto})
                rel += fr + GAP
            dur = rel - GAP + (TAIL_FIN if si == len(L["escenas"]) - 1 else TAIL)
            e["segs"], e["inicio"], e["dur"] = segs, t, dur
            print(f"L{n} s{si} {dur / FPS:4.1f}s  {' | '.join(textos)[:90]}")
            t += dur
        L["total"] = t
        guardar(mdir / f"leccion_{n}.wav", musica(t / FPS + 0.5, L.get("semilla", L["numero"])))
        f.write_text(json.dumps(L, ensure_ascii=False, indent=2))
        print(f"L{n} toplam {t / FPS:.1f} sn")


if __name__ == "__main__":
    main()
