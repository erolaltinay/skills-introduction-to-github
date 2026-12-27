# Escoba Shorts (prototip)

İspanyol iskambil oyunu **Escoba del 15** için otomatik bulmaca Shorts'u üretir:
bulmaca bilgisayarla üretilip doğrulanır (tek doğru cevap), kartlar animasyonla
dağıtılır, 5 sn geri sayım, çözüm, tuzak açıklaması ve CTA. Kart çizimleri,
müzik ve ses efektleri tamamen burada üretilir (telif yok).

## Kurulum
```
npm i
```
Python 3 + numpy gerekir (`pip install numpy`).

## Yeni video üretme
```
python generar.py --adet 3 --baslangic 4 --tohum 99 --cikti public/puzzles   # bulmaca
python sonido.py                                                            # efektler (bir kez)
python sonido.py --musica 4 <semilla>     # her reto için müzik (semilla json'da)
npx remotion render Reto out/reto_004.mp4 --props=public/puzzles/reto_004.json
```
Bulmaca türleri: `escoba` (masayı temizle), `siete` (7 de oros'u al),
`maximo` (en çok kartı alan hamle). Başlık/açıklama/etiketler her json'un `meta` alanında.

Önizleme: `npm run dev` (Remotion Studio).
