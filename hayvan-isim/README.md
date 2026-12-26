# Patiye İsim Bul

Evcil hayvanın fotoğrafına bakıp Türkçe isim öneren uygulama.

| Yer | Ne |
|---|---|
| `index.html` | claude.ai üzerinde çalışan ilk sürüm. Android uygulaması bunu kullanmaz. |
| `uygulama/` | Android uygulaması (Capacitor). Arayüz `www/` içinde. |
| `supabase/` | Sunucu: `isim` fonksiyonu ve veritabanı tabloları. |

Akış: uygulama → Supabase fonksiyonu (günlük sınırlar) → Claude. API anahtarı yalnızca sunucudadır.

## 1. Sunucu

Test döneminde sunucu, Supabase'deki **invenis** projesinin içinde çalışır (ücretsiz planda 2 etkin proje sınırı var). İsim uygulamasına ait her şey `isim` adını taşır: `isim` fonksiyonu, `isim_kullanim` ve `isim_bildirimler` tabloları, `isim_hak_al` ve `isim_hak_iade` fonksiyonları. **Play'de yayına çıkmadan önce ayrı projeye taşıyın:** fonksiyonun gizli anahtarı invenis verilerine de erişebilir ve iki uygulama aynı kotayı paylaşır.

Tek zorunlu gizli değer `ANTHROPIC_API_KEY`'dir. Supabase panelinde Edge Functions > Secrets bölümüne girilir. Claude kullanımı ücretlidir; [Claude Console](https://platform.claude.com)'da aylık harcama sınırı koyun.

Yeni bir projeye kurmak için:

```bash
cd hayvan-isim
cp supabase/functions/.env.ornek supabase/functions/.env   # doldurun
npx supabase login
npx supabase link --project-ref PROJE
npx supabase db push
npx supabase secrets set --env-file supabase/functions/.env
npx supabase functions deploy isim
```

Sonra `uygulama/www/ayar.js` içindeki adresi değiştirip uygulamayı yeniden derleyin.

Günlük sınırlar gizli değerlerle (`GUNLUK_CIHAZ`, `GUNLUK_IP`, `GUNLUK_TOPLAM`) değişir: cihaz başına 3, IP başına 30, toplam 50 öneri. Cihaz numarasını uygulama ürettiği için kötü niyetli biri değiştirebilir; asıl harcama koruması toplam sınırdır.

Bildirilen isimler Supabase'de `isim_bildirimler` tablosunda görünür.

## 2. Modelleri karşılaştırma (ücretli)

```bash
cd supabase
ANTHROPIC_API_KEY=... deno run -A --config functions/isim/deno.json karsilastir.ts kedi.jpg kopek.jpg
```

Seçtiğiniz modeli `CLAUDE_MODEL` olarak yazın. Varsayılan `claude-opus-5-6`.

## 3. Android paketi

Node 24, JDK 21 ve Android SDK (API 37) gerekir.

```bash
cd uygulama
npm ci
npm run apk   # denemek için: android/app/build/outputs/apk/debug/
npm run aab   # Play için:    android/app/build/outputs/bundle/release/
```

Play'e yüklenecek paket imzalanmalıdır. Anahtarı bir kez üretin ve **yedekleyin**:

```bash
cd uygulama/android
keytool -genkeypair -v -keystore yukleme.jks -alias yukleme -keyalg RSA -keysize 4096 -validity 10000
```

`uygulama/android/imza.properties` (depoya girmez):

```
storeFile=yukleme.jks
storePassword=...
keyAlias=yukleme
keyPassword=...
```

Her yeni yüklemede `android/app/build.gradle` içindeki `versionCode` artmalıdır. Paket adı `com.patiyeisimbul.app` ilk yüklemeden sonra değiştirilemez.

## 4. Yayından önce

- `uygulama/www/gizlilik.html` taslaktır: boşlukları doldurun, hukukçuya gösterin, herkese açık bir adreste yayınlayın.
- Play Console'daki veri güvenliği formunda fotoğraf ve cihaz numarası aktarımını beyan edin.

## Testler

```bash
cd supabase/functions/isim && deno test -A --no-lock isle_test.ts
```
