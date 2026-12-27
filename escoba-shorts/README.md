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
python voz.py public/puzzles/reto_004.json   # İspanyolca seslendirme (Kokoro, ücretsiz)
npx remotion render Reto out/reto_004.mp4 --props=public/puzzles/reto_004.json
```
Bulmaca türleri: `escoba` (masayı temizle), `siete` (7 de oros'u al),
`maximo` (en çok kartı alan hamle). Başlık/açıklama/etiketler her json'un `meta` alanında.

Önizleme: `npm run dev` (Remotion Studio).

## Seslendirme
`voz.py` metni bulmacadan otomatik yazar ve Kokoro TTS ile yerelde seslendirir.
Kurulum: `pip install kokoro-onnx soundfile`, ardından
https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0 adresinden
`kokoro-v1.0.onnx` ve `voices-v1.0.bin` dosyalarını `models/` klasörüne indir.
Sesler: `--voz ef_dora` (kadın, varsayılan), `em_alex`, `em_santa`. Video süresi seslendirmeye göre kendini ayarlar.

## Kısa versiyon (16–18 sn)
```
python voz.py public/puzzles/reto_004.json --corto          # public/puzzles/corto/ altına yazar
npx remotion render Reto out/corto_004.mp4 --props=public/puzzles/corto/reto_004.json
```
3 sn geri sayım, tek tuzak cümlesi, kısa kapanış.

## Lección videoları (2. format, 30–40 sn)

Kural ve strateji anlatan, sahne sahne seslendirilmiş videolar. Krem zemin ve
altyazıyla Reto'lardan görsel olarak ayrışır. YouTube'un "şablondan seri üretim"
riskine karşı kanalın ikinci formatı budur.

1. İçeriği yaz: `public/lecciones/leccion_NN.json`. Her sahnede `texto` (ekrandaki
   başlık, vurgu `**...**` ile), `voz` (seslendirme; tek metin ya da cümle listesi)
   ve `visual` var. Görsel türleri: `cartas`, `abanico`, `mesa` (masa toplamı, eksik
   kart `falta`, `escoba`, `etiqueta`), `lista`, `numero`.
2. Ses, müzik ve zamanlama: `python leccion.py public/lecciones/leccion_NN.json --modelos models`
3. Render: `npx remotion render Leccion out/leccion_NN.mp4 --props=public/lecciones/leccion_NN.json`

Mevcut dersler: 1) Los 5 puntos · 2) La regla del 5 al 14 · 3) El 7 de oros ·
4) Las sotas cazan sietes · 5) La escoba de reparto · 6) Las cartas que sobran.
