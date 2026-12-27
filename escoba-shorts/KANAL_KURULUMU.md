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
| **Adres** | **@RetoDeCartas** (27.12.2026'da YouTube'da boştu) |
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

## 4. YouTube Studio ayarları (kontrol listesi)

- [ ] Kanalı aç: @RetoDeCartas, logo ve banner'ı yükle
- [ ] Ayarlar > Kanal > Temel bilgiler: Ülke **İspanya**, anahtar kelimeler (yukarıda)
- [ ] Ayarlar > Yükleme varsayılanları: Dil **İspanyolca**, başlık ve açıklama dili İspanyolca, kategori **Oyun** ya da **Eğitim**
- [ ] Kitle: **Çocuklar için yapılmamıştır**
- [ ] Hesapta iki adımlı doğrulamayı aç
- [ ] İlk 2 hafta günde **1 video**, elle zamanla. Toplu yükleme yapma
- [ ] Her videoda açıklamanın ilk satırındaki soruyu **sabit yorum** olarak da yaz

## 5. Başlık, açıklama ve yorum kuralları

- **Başlık:** Soru cümlesi, 1 emoji, sonda `#shorts`, en fazla 90 karakter. Örnek: `¿Ves la ESCOBA? 🧹 Reto #1 #shorts`
- **Açıklamanın ilk satırı = sabit yorum:** "¿Cuántos segundos tardaste? 👇"
- **Çözüm açıklamada 2. paragrafta.** Videoyu izlemeden okuyan olmasın diye en üste koyma
- **Etiketler:** 3–5 hashtag (#escoba #escobadel15 #barajaespañola …)

## 6. Yayın saatleri (başlangıç tahmini)

| Hedef | Yerel saat | Türkiye saati |
|---|---|---|
| İspanya akşamı | 19:00–20:00 | **21:00–22:00** |
| Arjantin akşamı | 20:00 | 02:00 |

İlk 30 gün İspanya'ya göre her gün **21:00 TR** saatinde yayınla. 3 hafta sonra YouTube Analytics'teki ülke ve saat verisine göre değiştir.

## 7. İlk 90 gün planı

| Dönem | Yapılacak | Bak ve karar ver |
|---|---|---|
| 1–30. gün | Hazır 30 videoyu günde 1 yayınla | Akışta izlemeyi seçenlerin oranı, ortalama izlenme yüzdesi, ülke dağılımı |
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
| 3 | Logo, banner, filigran | ✅ Logo ve banner hazır · ✅ Lección'larda "@RETODECARTAS" etiketi var · ⚠️ İlk 30 Reto'da yok | Sonraki Reto üretiminde üst etikete eklenecek |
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

**Kalan en önemli eksikler:** (11) İspanyolca kontrolü, (3) Reto'larda filigran, (14) haftalık otomatik üretim.
