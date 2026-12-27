#!/usr/bin/env python3
"""Escoba del 15 bulmaca üreticisi.

Her bulmacayı tüm olası hamleleri deneyerek doğrular: cevap tek olmalı,
tuzak kartlar da masadan bir şeyler alabilmeli (yoksa soru fazla kolay olur).

Kullanım:
  python generar.py --adet 3 --tohum 7          -> puzzles/*.json
  python generar.py --tur escoba --adet 10
"""
import argparse, itertools, json, random, pathlib

PALOS = ["oros", "copas", "espadas", "bastos"]
RANGOS = [1, 2, 3, 4, 5, 6, 7, 10, 11, 12]
FIGURA = {10: "sota", 11: "caballo", 12: "rey"}


def valor(c):
    return c["rango"] if c["rango"] <= 7 else c["rango"] - 2


def nombre(c, articulo=True):
    r, p = c["rango"], c["palo"]
    if r in FIGURA:
        base = f"{FIGURA[r]} de {p}"
        art = "la " if r == 10 else "el "
    else:
        base = f"{'as' if r == 1 else r} de {p}"
        art = "el "
    return (art + base) if articulo else base


def corto(c):
    """Kısa ad: '7', 'sota', 'as'."""
    r = c["rango"]
    return FIGURA.get(r, "as" if r == 1 else str(r))


BARAJA = [{"rango": r, "palo": p} for p in PALOS for r in RANGOS]


def capturas(carta, mesa):
    """carta ile 15 eden tüm masa alt kümeleri (indeks listeleri)."""
    hedef = 15 - valor(carta)
    out = []
    for n in range(1, len(mesa) + 1):
        for idx in itertools.combinations(range(len(mesa)), n):
            if sum(valor(mesa[i]) for i in idx) == hedef:
                out.append(list(idx))
    return out


def jugadas(mano, mesa):
    return [(h, cap) for h, c in enumerate(mano) for cap in capturas(c, mesa)]


def es_siete_oros(c):
    return c["rango"] == 7 and c["palo"] == "oros"


def repartir(rng, n_mesa, forzar=None):
    baraja = [c for c in BARAJA if c != forzar]
    rng.shuffle(baraja)
    mesa = baraja[:n_mesa]
    if forzar:
        mesa[rng.randrange(n_mesa)] = forzar
    return mesa, baraja[n_mesa:n_mesa + 3]


def mejor_por_carta(mano, mesa):
    """Her el kartı için en çok kart alan yakalama (yoksa None)."""
    out = []
    for c in mano:
        caps = capturas(c, mesa)
        out.append(max(caps, key=len) if caps else None)
    return out


def gen_escoba(rng):
    while True:
        mesa, mano = repartir(rng, rng.choice([4, 4, 5]))
        js = jugadas(mano, mesa)
        esc = [(h, cap) for h, cap in js if len(cap) == len(mesa)]
        if len({h for h, _ in esc}) != 1:
            continue
        h = esc[0][0]
        otros = [i for i in range(3) if i != h]
        # tuzak: diğer kartların en az biri de bir şey alabilmeli
        if sum(1 for i in otros if capturas(mano[i], mesa)) < 1:
            continue
        # cevap figür ya da büyük kart olsun diye hafif ağırlık: çok kolay olmasın
        if sum(valor(c) for c in mesa) < 6:
            continue
        return dict(tipo="escoba", mesa=mesa, mano=mano, respuesta=h, captura=list(range(len(mesa))))


def gen_siete(rng):
    siete = {"rango": 7, "palo": "oros"}
    while True:
        mesa, mano = repartir(rng, rng.choice([4, 5]), forzar=siete)
        js = jugadas(mano, mesa)
        if any(len(cap) == len(mesa) for _, cap in js):
            continue  # escoba varsa soru karışır
        con = [(h, cap) for h, cap in js if any(es_siete_oros(mesa[i]) for i in cap)]
        if len(con) != 1:
            continue  # tek bir yol olsun
        h, cap = con[0]
        otros = [i for i in range(3) if i != h]
        if sum(1 for i in otros if capturas(mano[i], mesa)) < 1:
            continue
        return dict(tipo="siete", mesa=mesa, mano=mano, respuesta=h, captura=cap)


def gen_maximo(rng):
    while True:
        mesa, mano = repartir(rng, 5)
        js = jugadas(mano, mesa)
        if not js or any(len(cap) == len(mesa) for _, cap in js):
            continue
        tam = sorted({len(cap) for _, cap in js}, reverse=True)
        mejores = [(h, cap) for h, cap in js if len(cap) == tam[0]]
        if tam[0] < 3 or len(mejores) != 1 or len(tam) < 2:
            continue
        h, cap = mejores[0]
        otros = [i for i in range(3) if i != h]
        if sum(1 for i in otros if capturas(mano[i], mesa)) < 1:
            continue
        return dict(tipo="maximo", mesa=mesa, mano=mano, respuesta=h, captura=cap)


GEN = {"escoba": gen_escoba, "siete": gen_siete, "maximo": gen_maximo}

PREGUNTA = {
    "escoba": ("¿Con qué carta", "haces ESCOBA?"),
    "siete": ("¿Cómo te llevas", "el 7 de OROS?"),
    "maximo": ("¿Qué jugada se lleva", "MÁS CARTAS?"),
}

LOGRO = {"escoba": "¡ESCOBA!", "siete": "¡7 DE OROS!", "maximo": "¡{n} CARTAS!"}


def explicar(p):
    """Doğrulanmış çözümden İspanyolca açıklama ve tuzak cümleleri üretir."""
    mano, mesa, h, cap = p["mano"], p["mesa"], p["respuesta"], p["captura"]
    partes = [valor(mano[h])] + [valor(mesa[i]) for i in cap]
    p["ecuacion"] = " + ".join(str(x) for x in partes) + " = 15"
    trampas = []
    mejores = mejor_por_carta(mano, mesa)
    for i, c in enumerate(mano):
        if i == h:
            continue
        m = mejores[i]
        if m is None:
            trampas.append(f"Con {nombre(c)} no te llevas nada.")
        elif p["tipo"] == "siete":
            trampas.append(f"Con {nombre(c)} te llevas {len(m)} carta{'s' if len(m) > 1 else ''}, pero no el 7 de oros.")
        else:
            trampas.append(f"Con {nombre(c)} solo te llevas {len(m)} carta{'s' if len(m) > 1 else ''}.")
    p["trampas"] = trampas
    p["pregunta"] = PREGUNTA[p["tipo"]]
    p["logro"] = LOGRO[p["tipo"]].format(n=len(cap) + 1)
    p["solucion"] = f"Juega {nombre(mano[h])}"
    return p


def metadatos(p, numero):
    h = p["mano"][p["respuesta"]]
    titulo = {
        "escoba": f"¿Ves la ESCOBA? 🧹 Reto de Escoba #{numero}",
        "siete": f"¿Cómo te llevas el 7 de oros? Reto de Escoba #{numero}",
        "maximo": f"¿Qué jugada se lleva más cartas? Reto de Escoba #{numero}",
    }[p["tipo"]]
    desc = {
        "escoba": "Tienes tres cartas en la mano y solo una limpia la mesa. ¿La encontraste antes de que acabe el tiempo?",
        "siete": "El 7 de oros vale un punto entero. Solo hay una jugada que te lo lleva: ¿cuál es?",
        "maximo": "En la escoba, llevarse más cartas también cuenta. ¿Qué carta de tu mano se lleva más?",
    }[p["tipo"]]
    tags = {
        "escoba": ["#escoba", "#escobadel15", "#cartasespañolas", "#reto"],
        "siete": ["#escoba", "#sietedeoros", "#barajaespañola", "#juegosdecartas"],
        "maximo": ["#escoba", "#escobadel15", "#juegosdecartas", "#acertijo"],
    }[p["tipo"]]
    return dict(
        titulo=titulo,
        descripcion=f"{desc}\n\nSolución: {nombre(h)} ({p['ecuacion']}).\nEscribe en los comentarios cuántos segundos tardaste.",
        hashtags=tags,
    )


TEMAS = [
    dict(id="verde", fondo1="#0d3b2e", fondo2="#06231b", fieltro="#14684f", acento="#f2c14e", texto="#fff8e7"),
    dict(id="granate", fondo1="#4a1020", fondo2="#240710", fieltro="#7a1f33", acento="#ffd166", texto="#fff4ec"),
    dict(id="noche", fondo1="#122042", fondo2="#070d1f", fieltro="#1f3a73", acento="#7ee0c3", texto="#f2f6ff"),
    dict(id="tierra", fondo1="#4a2c12", fondo2="#22140a", fieltro="#7a4c21", acento="#ffb84d", texto="#fff6e8"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--adet", type=int, default=3)
    ap.add_argument("--tur", choices=list(GEN) + ["karisik"], default="karisik")
    ap.add_argument("--tohum", type=int, default=2027)
    ap.add_argument("--baslangic", type=int, default=1, help="ilk reto numarası")
    ap.add_argument("--cikti", default="puzzles")
    a = ap.parse_args()
    rng = random.Random(a.tohum)
    out = pathlib.Path(a.cikti)
    out.mkdir(exist_ok=True)
    tipos = list(GEN)
    for k in range(a.adet):
        tipo = tipos[k % 3] if a.tur == "karisik" else a.tur
        p = explicar(GEN[tipo](rng))
        num = a.baslangic + k
        p["numero"] = num
        p["tema"] = TEMAS[(num - 1) % len(TEMAS)]
        p["semilla"] = rng.randrange(10**6)
        p["meta"] = metadatos(p, num)
        f = out / f"reto_{num:03d}.json"
        f.write_text(json.dumps(p, ensure_ascii=False, indent=2))
        mano = ", ".join(nombre(c, False) for c in p["mano"])
        mesa = ", ".join(nombre(c, False) for c in p["mesa"])
        print(f"{f.name}  [{tipo}]  mesa: {mesa}  |  mano: {mano}")
        print(f"   -> {p['solucion']}  ({p['ecuacion']})")
        for t in p["trampas"]:
            print("      trampa:", t)


if __name__ == "__main__":
    main()
