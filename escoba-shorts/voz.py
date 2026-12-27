#!/usr/bin/env python3
"""İspanyolca seslendirme (Kokoro TTS, ücretsiz ve yerel).

Her bulmaca JSON'u için metni otomatik yazar, ses dosyalarını üretir ve
sürelerini JSON'a 'voz' alanı olarak ekler. Video zamanlaması bu sürelere göre
kendini ayarlar.

Kurulum (bir kez):
  pip install kokoro-onnx soundfile
  modeller: https://github.com/thewh1teagle/kokoro-onnx/releases (model-files-v1.0)
  kokoro-v1.0.onnx ve voices-v1.0.bin dosyalarını models/ klasörüne koy.

Kullanım:
  python voz.py public/puzzles/reto_001.json [--voz ef_dora] [--velocidad 1.08]
Sesler: ef_dora (kadın), em_alex (erkek), em_santa (erkek, kalın)
"""
import argparse, json, math, pathlib, sys

NUM = ["cero", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve",
       "diez", "once", "doce", "trece", "catorce", "quince"]
FIG = {10: "sota", 11: "caballo", 12: "rey"}
FPS = 30


def valor(c):
    return c["rango"] if c["rango"] <= 7 else c["rango"] - 2


def nombre_hablado(c):
    r, p = c["rango"], c["palo"]
    if r in FIG:
        return f"{'la' if r == 10 else 'el'} {FIG[r]} de {p}"
    return f"el {'as' if r == 1 else NUM[r]} de {p}"


def guion(p, corto=False):
    mano, mesa, h, cap = p["mano"], p["mesa"], p["respuesta"], p["captura"]
    partes = [valor(mano[h])] + [valor(mesa[i]) for i in cap]
    pregunta = {
        "escoba": "¿Con qué carta haces escoba?",
        "siete": "¿Cómo te llevas el siete de oros?",
        "maximo": "¿Qué jugada se lleva más cartas?",
    }[p["tipo"]]
    logro = {
        "escoba": "¡Escoba!",
        "siete": "¡El siete de oros es tuyo!",
        "maximo": f"¡{NUM[len(cap) + 1].capitalize()} cartas!",
    }[p["tipo"]]
    import re
    trampas = []
    pares = []  # (kart adı, alınan kart sayısı)
    for t in p["trampas"]:
        m = re.match(r"Con (.+?) (?:solo )?te llevas (\d+) carta", t)
        if m:
            pares.append((m.group(1), int(m.group(2))))
        else:
            trampas.append(t)
    def cuantas(n):
        return "una carta" if n == 1 else f"{NUM[n]} cartas"
    if p["tipo"] == "siete" and pares:
        partes_t = [f"con {k} te llevas {cuantas(n)}" if i == 0 else f"con {k}, {cuantas(n).replace(' cartas', '').replace('una carta', 'una')}"
                    for i, (k, n) in enumerate(pares)]
        trampas.insert(0, (", y ".join(partes_t) + ", pero ninguna es el siete de oros.").capitalize())
    else:
        for k, n in pares:
            trampas.insert(0, f"Con {k} solo te llevas {cuantas(n)}.")
        trampas = [t for t in trampas if "te llevas" in t and "carta" in t] + [t for t in trampas if "nada" in t]
    # kart adlarındaki rakamları da sesli oku
    def hablar(s):
        for i in range(7, 0, -1):
            s = s.replace(f"el {i} de", f"el {NUM[i]} de")
        return s
    if corto:
        # tek tuzak: en çok kart alan yanlış hamle (yoksa "nada" cümlesi)
        if pares:
            k_, n_ = max(pares, key=lambda x: x[1])
            fin = ", pero no el siete de oros." if p["tipo"] == "siete" else "."
            t_voz = f"Ojo: con {k_} solo te llevas {cuantas(n_)}{fin}".replace("solo te llevas", "te llevas" if fin != "." else "solo te llevas")
            t_pant = f"Con {k_} solo te llevas {n_} carta{'s' if n_ > 1 else ''}{fin}".replace("solo te llevas", "te llevas" if fin != "." else "solo te llevas")
        else:
            t_pant = p["trampas"][0]
            t_voz = "Ojo: " + t_pant[0].lower() + t_pant[1:]
        p["trampas"] = [t_pant]
        return {
            "hook": pregunta,
            "cuenta": "Tres segundos.",
            "solucion": f"Juega {nombre_hablado(mano[h])}.",
            "ecuacion": " más ".join(NUM[x] for x in partes) + ": ¡quince!",
            "logro": logro,
            "trampa": hablar(t_voz),
            "cta": "¿Cuántos segundos tardaste?",
        }
    return {
        "hook": pregunta,
        "cuenta": "Tienes cinco segundos.",
        "solucion": f"¡Tiempo! Juega {nombre_hablado(mano[h])}.",
        "ecuacion": " más ".join(NUM[x] for x in partes) + ": ¡quince!",
        "logro": logro,
        "trampa": "Cuidado con la trampa. " + " ".join(hablar(t) for t in trampas),
        "cta": "¿Cuántos segundos tardaste? Escríbelo en los comentarios.",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("puzzles", nargs="+")
    ap.add_argument("--voz", default="ef_dora")
    ap.add_argument("--velocidad", type=float, default=1.08)
    ap.add_argument("--modelos", default="models")
    ap.add_argument("--corto", action="store_true", help="16-18 sn kısa versiyon (3 sn geri sayım, tek tuzak)")
    ap.add_argument("--salida", help="kısa versiyon JSON'larının yazılacağı klasör (varsayılan: public/puzzles/corto)")
    a = ap.parse_args()
    try:
        from kokoro_onnx import Kokoro
        import soundfile as sf
        import numpy as np
    except ImportError:
        sys.exit("Eksik paket: pip install kokoro-onnx soundfile")
    m = pathlib.Path(a.modelos)
    k = Kokoro(str(m / "kokoro-v1.0.onnx"), str(m / "voices-v1.0.bin"))
    out_dir = pathlib.Path("public/voz")
    out_dir.mkdir(parents=True, exist_ok=True)
    for f in a.puzzles:
        f = pathlib.Path(f)
        p = json.loads(f.read_text())
        num = f"{p['numero']:03d}" + ("c" if a.corto else "")
        voz = {}
        if a.corto:
            p["corto"] = True
            dst = pathlib.Path(a.salida or "public/puzzles/corto")
            dst.mkdir(parents=True, exist_ok=True)
            f = dst / f.name
        for seg, texto in guion(p, a.corto).items():
            audio, sr = k.create(texto, voice=a.voz, speed=a.velocidad, lang="es")
            # baş/son sessizliği kırp, hafif normalize et
            idx = np.where(np.abs(audio) > 0.01)[0]
            if len(idx):
                audio = audio[max(0, idx[0] - int(sr * 0.03)): idx[-1] + int(sr * 0.08)]
            audio = audio / (np.abs(audio).max() + 1e-9) * 0.9
            nombre = f"reto_{num}_{seg}.wav"
            sf.write(out_dir / nombre, audio, sr)
            voz[seg] = {"archivo": f"voz/{nombre}", "frames": math.ceil(len(audio) / sr * FPS), "texto": texto}
            print(f"{num} {seg:9s} {len(audio)/sr:4.1f}s  {texto}")
        p["voz"] = voz
        f.write_text(json.dumps(p, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
