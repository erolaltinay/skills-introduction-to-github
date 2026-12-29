# Reto de Cartas: kanal kurulumu ve eksik listesi

İspanyolca Escoba del 15 bulmaca Shorts'u. Bu belge, "Un Gesto Basta" kanal sistemi PDF'inin yapısı örnek alınarak hazırlandı. PDF'te olup bizde eksik olanlar en sonda tablo halinde.

## 1. Tek bakışta

| | |
|---|---|
| **Niş** | Escoba del 15 bulmacaları (İspanyol destesi). Sonra Chinchón, Tute ve Mus |
| **Dil** | İspanyolca. Hedef İspanya, sonra Arjantin ve Uruguay (bu ülkelerde de escoba oynanır) |
| **Format** | 17 sn dikey Short: soru, 3 sn geri sayım, çözüm, tuzak, yorum sorusu |
| **Üretim** | Bulmacalar bilgisayarla üretilip doğrulanır. Kart çizimi, müzik ve efektler kodla üretilir. Seslendirme Kokoro (ücretsiz) |
| **Fark** | Her bulmacanın tek doğru cevabı var ve bilgisayar kontrol ediyor. Rakiplerde (Poppular Juegos, JaleoGames) bu bir ürün reklamı, bizde saf içerik |
| **Maliyet** | 0 $ (tüm araçlar ücretsiz) |

**Kısa karar:** Escoba'da yerleşik bir rakip yok. Truco'da aynı format 11–146 bin izleniyor (Poppular Juegos). Talep var ama kanıtı Truco'dan geliyor, Escoba'da henüz test edilmedi. İlk 30 video bu testi yapacak.

## 2. Kanal kimliği

| | |
|---|---|
| **Kanal adı** | **Reto de Cartas** |
| **Adres** | **@RetoDeCartas**, açıldı: https://www.youtube.com/@RetoDeCartas |
| **Neden bu ad** | Escoba'ya kilitlemiyor. Chinchón, Tute ve Mus da aynı kanala girebilir |
| **Slogan** | Un reto de escoba cada día |
| **Renkler** | çuha yeşili `#0D3B2E` · masa `#14684F` · altın `#F2C14E` · krem `#FFF8E7` |
| **Logo** | `marca/logo.png` (800x800). 7 + 5 + 3 = 15 kartları ve "15" rozeti |
| **Banner** | `marca/banner.png` (2560x1440). Yazılar her cihazda görünen güvenli alanın içinde |

**Boş yedek adlar** (aynı gün kontrol edildi): @RetoEscoba, @QuinceJusto, @BarreLaMesa, @EscobaDiaria, @UnaEscobaAlDia, @CartasConReto.
**Dolu çıkanlar:** @EscobaDel15 (videosu olmayan, boş bir kanal), @MesaLimpia.
Kontrol yalnız YouTube adresi için yapıldı, marka tescili araştırılmadı. Adı almadan önce bir kez daha bak.

Adı değiştirmek istersen logo ve banner tek komutla yeniden çizilir:
`node marca/marca.mjs "Yeni Ad" "Yeni slogan"`

## 3. Kanal açıklaması (kopyala)

```
¿Ves la escoba antes de que acabe el tiempo?

Cada día, un reto nuevo de Escoba del 15 con la baraja española:
tres cartas en la mano, una mesa y solo una jugada correcta.

Todos los retos están comprobados: siempre hay una única solución.
Sota = 8 · Caballo = 9 · Rey = 10 · Suma 15.

Escribe en los comentarios cuántos segundos tardaste.
Un reto nuevo cada día. ¡Suscríbete y entrena tu cabeza!
```

**Kanal anahtar kelimeleri:** escoba, escoba del 15, baraja española, cartas españolas, juegos de cartas, reto, acertijo, juego de mesa

## 4. Kanalı açma ve ayarlar (adım adım)

1. youtube.com → sağ üstte profil resmi → **Kanal oluştur**. Hesabındaki başka kanallardan ayrı tutmak için: **Ayarlar → Yeni kanal oluştur** (marka hesabı).
2. Ad: **Reto de Cartas** · adres: **@RetoDeCartas** (doluysa @RetoEscoba ya da @QuinceJusto).
3. **YouTube Studio → Özelleştirme → Marka:** profil resmi `logo.png`, banner `banner.png`.
4. **Özelleştirme → Temel bilgiler:** kanal açıklamasını (madde 3) yapıştır.
5. **Ayarlar → Kanal → Temel bilgiler:** ülke **İspanya**, anahtar kelimeler (madde 3).
6. **Ayarlar → Yükleme varsayılanları:** dil **İspanyolca**, başlık ve açıklama dili İspanyolca, kategori **Oyun** ya da **Eğitim**, kitle **Çocuklar için yapılmamıştır**.
7. Google hesabında **iki adımlı doğrulamayı** aç.
8. **Oynatma listeleri:** "Retos de Escoba" ve "Lecciones" adlı iki liste aç; her videoyu kendi listesine ekle.
9. Her videoda açıklamanın ilk satırındaki soruyu **sabit yorum** olarak da yaz.

**Her video için yükleme:** Studio → Oluştur → Video yükle → `Reto_XXX.mp4` → `aciklama.txt`'deki BAŞLIK ve AÇIKLAMA'yı yapıştır → Kitle: çocuklar için değil → Görünürlük: **Zamanla** → takvimdeki tarih ve saat.

## 5. Başlık, açıklama ve yorum kuralları

- **Başlık:** Soru cümlesi, 1 emoji, sonda `#shorts`, en fazla 90 karakter. Örnek: `¿Ves la ESCOBA? 🧹 Reto #1 #shorts`
- **Açıklamanın ilk satırı = sabit yorum:** "¿Cuántos segundos tardaste? 👇"
- **Çözüm açıklamada 2. paragrafta.** Videoyu izlemeden okuyan olmasın diye en üste koyma
- **Etiketler:** 3–5 hashtag (#escoba #escobadel15 #barajaespañola …)

## 6. Yükleme sıklığı ve saatleri

| Dönem | Günde | Saat (Türkiye) | İspanya | Arjantin |
|---|---|---|---|---|
| 1. hafta (28.12 – 03.01) | 1 Reto | **21:00** | 19:00 | 15:00 |
| 04.01'den itibaren | 2 Reto | **21:00** ve **01:00** | 19:00 ve 23:00 | 15:00 ve 19:00 |
| Salı ve Cuma | +1 Lección | **16:00** | 14:00 | 10:00 |

- İlk hafta yavaş: yeni kanalın ilk günden çok video yüklemesi spam şüphesi doğurabilir; ilk 7 günün Analytics verisine bakıp günde 2'ye geç.
- 01:00 videoları Studio'da **sonraki günün tarihiyle** zamanlanır (4 Ocak gecesi = 05.01 01:00).
- Video başına tarih ve saat: ekteki **yükleme takvimi** (bu belgenin son sayfaları). Takvim 31.01.2027'ye kadar 70 yayını kapsıyor: 60 Reto ve 10 Lección.
- 3 hafta sonra Analytics → Kitle → "İzleyicilerinizin YouTube'da olduğu zamanlar" grafiğine göre saatleri kaydır.
- İspanya 28 Mart 2027'de yaz saatine geçer; fark 1 saate iner (Türkiye saatiyle 1 saat erken yükle).

## 7. İlk 90 gün planı

| Dönem | Yapılacak | Bak ve karar ver |
|---|---|---|
| 1–35. gün | 60 Reto + 10 Lección'u takvime göre yayınla (28.12 – 31.01) | Akışta izlemeyi seçenlerin oranı, ortalama izlenme yüzdesi, ülke dağılımı |
| 2. ay | En iyi bulmaca türünü artır (escoba / 7 de oros / en çok kart). İkinci format ekle (aşağıda madde 2) | Hangi tür daha çok yorum alıyor? |
| 3. ay | Chinchón ya da Tute bulmacası dene. Bir uzun video dene | 90 günde 1 milyon izlenme yoksa açıyı ya da oyunu değiştir |

**Ölçülecek 3 rakam:**
1. Akışta izlemeyi seçenlerin oranı (hedef %70 ve üstü)
2. Ortalama izlenme yüzdesi (17 sn için hedef %85 ve üstü)
3. İspanya ve Latin Amerika'nın izlenmedeki payı

## 8. Para kazanma: gerçekçi beklenti

- Shorts reklam geliri çok düşük. PDF'teki ölçümlere göre Meksika'da bin izlenme başına 0,03–0,04 $. İspanya'nın daha yüksek olması beklenir ama ölçmedim.
- PDF'e göre 1 Şubat 2027'den sonra başvuru şartı 1.000 abone ve 90 günde 20 milyon Shorts izlenmesi oluyor. Bunu YouTube'un kendi sayfasından kontrol et.
- **Asıl değer:** Kitle toplamak. Sonra uzun video (kurallar, strateji, "100 reto"), kendi deste ya da kitap satışı (Poppular Juegos'un yaptığı gibi) ya da bir oyun uygulamasıyla sponsorluk.

## 9. Riskler

| Risk | Seviye | Önlem |
|---|---|---|
| **Özgün olmayan / şablon içerik** (YouTube "şablonla seri üretim"i açıkça sayıyor) | **Yüksek** | Her video farklı bir bulmaca ve farklı bir tuzak açıklaması içeriyor. Bu tek başına yetmeyebilir. İkinci format şart (madde 2) |
| Gelirin düşük kalması | Yüksek | 90. günde karar noktası, uzun videoya geçiş |
| İspanyolca hata | Orta | İlk 10 videoyu anadili İspanyolca olan birine dinlet |
| Seslendirmenin robotik olması | Orta | Gerekirse ElevenLabs'e geç (PDF'teki gibi ~6 $/ay) |
| Telif | Düşük | Kartlar, müzik ve efektler kodla üretildi. Fournier destesi kopyalanmadı |

## 10. Eksik listesi: PDF'te var, bizde?

| # | PDF'te olan | Bizde durum | Yapılacak |
|---|---|---|---|
| 1 | Kanal adı, adres kontrolü, slogan, renkler | ✅ **Bu oturumda yapıldı** | – |
| 2 | **İki format** (8 sn kart + 25–50 sn anlatımlı). Tek format riskli diye uyarıyor | ✅ **Lección** formatı eklendi (6 video, 29–39 sn) | Haftada 2 Lección (Salı, Cuma). İleride "Partida comentada": bir el baştan sona |
| 3 | Logo, banner, filigran | ✅ Logo, banner ve filigran hazır · ✅ Lección'larda ve Reto 31–60'ta "@RETODECARTAS" etiketi var · ⚠️ İlk 30 Reto'da yok | – |
| 4 | Kanal açıklaması (kopyala-yapıştır) | ✅ Madde 3 | – |
| 5 | Başlık kuralları (`#shorts`, emoji, ≤90 karakter) | ⚠️ İlk sürümde `#shorts` yoktu | ✅ 30 videonun paketinde düzeltildi |
| 6 | Sabit yorum sorusu | ⚠️ Yoktu | ✅ Her `aciklama.txt` dosyasına eklendi |
| 7 | Ses seviyesi −15 LUFS | ❌ Ölçülmemişti | ✅ 30 videoda paketlemede −15 LUFS'a ayarlandı |
| 8 | Kare kontrolü (yüz ve yazı YouTube düğmelerinin altında kalmasın) | ✅ Kareler kontrol edildi. Sağ alt ve alt 400 piksel boş | – |
| 9 | Doğrulama kapısı (yanlış bilgi videoya girmez) | ✅ Bulmaca çözücüsü her cevabı doğruluyor | – |
| 10 | Telifsiz görsel ve müzik kuralları | ✅ Her şey kodla üretiliyor | – |
| 11 | Anadili İspanyolca birine okutma | ❌ | İlk 10 videoyu bir İspanyola dinlet (seslendirme ve metin) |
| 12 | Yayın saatleri ve 90 gün planı | ✅ Madde 6 ve 7 | – |
| 13 | Hesap güvenliği (2 adımlı doğrulama, günde 1–3 video) | ✅ Madde 4 | Senin yapacağın |
| 14 | Günlük otomatik üretim (`gunluk.py`) | ❌ Elle komutla üretiliyor | Haftada bir "7 yeni reto üret" komutu |
| 15 | Aday/fikir bulucu | – (gerek yok, bulmacalar sonsuz) | – |
| 16 | Uzun video planı | ❌ | 3. ay: "Cómo jugar a la escoba" (8–10 dk) ve strateji videosu |
| 17 | Kurulum paketi (başka bilgisayarda tek komut) | ⚠️ GitHub'da kod ve README var, Windows için tek tık kurulum yok | İstersen `kur.bat` hazırlanır |

**Kalan en önemli eksikler:** (11) İspanyolca kontrolü, (14) haftalık otomatik üretim.
