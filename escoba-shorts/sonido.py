#!/usr/bin/env python3
"""Özgün ses efektleri ve müzik sentezi (telifsiz, her şey burada üretiliyor).

python sonido.py                 -> public/sfx/*.wav
python sonido.py --musica 3 7    -> public/musica/reto_003.wav (tohum 7)
"""
import argparse, pathlib, wave
import numpy as np

SR = 44100


def guardar(path, x):
    path.parent.mkdir(parents=True, exist_ok=True)
    x = np.clip(x, -1, 1)
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def t(sec):
    return np.arange(int(SR * sec)) / SR


def env(n, a=0.005, d=0.2):
    tt = np.arange(n) / SR
    return np.minimum(tt / max(a, 1e-4), 1) * np.exp(-tt / d)


def bandpass_noise(n, lo, hi, rng):
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    spec[(f < lo) | (f > hi)] = 0
    y = np.fft.irfft(spec, n)
    return y / (np.abs(y).max() + 1e-9)


def sweep_noise(sec, f0, f1, rng, q=0.35):
    """Frekansı zamanla kayan gürültü (whoosh / süpürge)."""
    n = int(SR * sec)
    out = np.zeros(n)
    seg = 1024
    for s in range(0, n, seg):
        k = s / n
        fc = f0 * (f1 / f0) ** k
        m = min(seg, n - s)
        out[s:s + m] = bandpass_noise(seg, fc * (1 - q), fc * (1 + q), rng)[:m]
    return out


def sfx(dst):
    rng = np.random.default_rng(15)
    # kart dağıtma: kısa kağıt sürtünmesi
    n = int(SR * 0.16)
    x = bandpass_noise(n, 1800, 9000, rng) * env(n, 0.004, 0.035) * 0.55
    guardar(dst / "reparto.wav", x)
    # kart çevirme: tok tık + hışırtı
    n = int(SR * 0.12)
    tok = np.sin(2 * np.pi * 900 * t(0.12)) * env(n, 0.001, 0.012)
    x = 0.5 * tok + 0.35 * bandpass_noise(n, 3000, 10000, rng) * env(n, 0.002, 0.02)
    guardar(dst / "giro.wav", x)
    # saat tıkı (tahta blok)
    for nombre, f, g in (("tic", 1650, 0.45), ("tac", 2300, 0.6)):
        n = int(SR * 0.09)
        x = (np.sin(2 * np.pi * f * t(0.09)) + 0.4 * np.sin(2 * np.pi * f * 2.7 * t(0.09))) * env(n, 0.0007, 0.014) * g
        guardar(dst / f"{nombre}.wav", x)
    # açılış whoosh
    x = sweep_noise(0.55, 300, 4500, rng) * np.hanning(int(SR * 0.55)) * 0.5
    guardar(dst / "whoosh.wav", x)
    # süpürme (kartlar toplanırken)
    s = sweep_noise(0.5, 5000, 900, rng, 0.5)
    x = s * np.hanning(len(s)) ** 0.7 * 0.55
    guardar(dst / "barrido.wav", x)
    # doğru cevap: çan arpeji (Mi majör, flamenko kadansının çözümü)
    out = np.zeros(int(SR * 1.6))
    for k, f in enumerate([659.25, 830.61, 987.77, 1318.5]):
        st = int(SR * 0.075 * k)
        tt = t(1.6)[: len(out) - st]
        tone = sum(a * np.sin(2 * np.pi * f * h * tt) for h, a in ((1, 1), (2, .35), (3, .18), (4.2, .08)))
        out[st:] += tone * env(len(tt), 0.002, 0.45) * 0.18
    guardar(dst / "acierto.wav", out)
    # yanlış kart: düşük boğuk "tuk"
    n = int(SR * 0.25)
    f = np.linspace(220, 120, n)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.07) * 0.5
    guardar(dst / "error.wav", x)
    # pop (etiket çıkınca)
    n = int(SR * 0.1)
    f = np.linspace(500, 1400, n)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.03) * 0.35
    guardar(dst / "pop.wav", x)


def karplus(f, sec, rng, brillo=0.5):
    n = int(SR * sec)
    p = int(SR / f)
    buf = rng.uniform(-1, 1, p) * 0.8
    out = np.empty(n)
    for i in range(n):
        out[i] = buf[i % p]
        buf[i % p] = 0.5 * (buf[i % p] + buf[(i + 1) % p]) * (0.993 + 0.005 * brillo)
    return out


def musica(sec, semilla):
    """Endülüs kadansı (Lam-Sol-Fa-Mi) üstünde gitar arpeji + yumuşak ped."""
    rng = np.random.default_rng(semilla)
    bpm = rng.choice([92, 100, 108])
    trans = rng.choice([0, 2, -2, 3])
    beat = 60 / bpm
    acordes = [  # MIDI notaları
        [45, 52, 57, 60, 64], [43, 50, 55, 59, 62], [41, 48, 53, 57, 60], [40, 47, 52, 56, 59]]
    patron = rng.choice([[0, 2, 3, 4, 3, 2, 1, 3], [0, 3, 2, 4, 1, 3, 2, 4], [0, 2, 4, 3, 1, 2, 3, 4]])
    n = int(SR * sec)
    out = np.zeros(n + SR * 3)
    pad = np.zeros_like(out)
    cache = {}
    step = beat / 2
    i = 0
    tpos = 0.0
    while tpos < sec:
        ac = acordes[(i // 8) % 4]
        nota = ac[patron[i % 8]] + trans + 12
        if nota not in cache:
            cache[nota] = karplus(440 * 2 ** ((nota - 69) / 12), 1.8, rng)
        s = int(tpos * SR)
        v = 0.22 if i % 8 == 0 else 0.14
        seg = cache[nota]
        out[s:s + len(seg)] += seg * v
        if i % 8 == 0:  # her akorda ped
            L = int(SR * beat * 4)
            tt = np.arange(L) / SR
            p = sum(np.sin(2 * np.pi * 440 * 2 ** ((m + trans - 69) / 12) * tt) for m in ac[:3])
            pad[s:s + L] += p * np.sin(np.pi * np.arange(L) / L) * 0.025
        tpos += step
        i += 1
    x = (out + pad)[:n]
    fade = int(SR * 1.2)
    x[:int(SR * .3)] *= np.linspace(0, 1, int(SR * .3))
    x[-fade:] *= np.linspace(1, 0, fade)
    x = x / (np.abs(x).max() + 1e-9) * 0.55
    # basit stereo genişlik
    d = int(SR * 0.012)
    r = np.concatenate([np.zeros(d), x[:-d]])
    return np.stack([x, 0.85 * r + 0.15 * x], 1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--musica", nargs=2, type=int, metavar=("NUMERO", "SEMILLA"))
    ap.add_argument("--segundos", type=float, default=22)
    a = ap.parse_args()
    base = pathlib.Path("public")
    if a.musica:
        num, sem = a.musica
        guardar(base / "musica" / f"reto_{num:03d}.wav", musica(a.segundos, sem))
        print("musica", num)
    else:
        sfx(base / "sfx")
        print("sfx ok")
