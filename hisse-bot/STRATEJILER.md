# Yeni strateji adayları

Bu dosyanın "Kurallar" ve "Ölçüt" bölümleri testler çalıştırılmadan önce yazılıp kaydedildi.
Parametreler yayımlanmış halleriyle alındı, bizim verimize göre ayarlanmadı.

## Kurallar

Kararlar ay sonu kapanışında verilir, işlem ertesi işlem gününün kapanışında yapılır.

| Aday | ABD | Türkiye |
|---|---|---|
| **trend** (Faber, 10 aylık ortalama) | SPY son 10 ay sonunun ortalamasının üstündeyse SPY, değilse kısa vadeli ABD tahvili (BIL) | BIST 100 aynı kurala uyuyorsa BIST 100, değilse dolar (BIL getirisiyle) |
| **momentum** (Antonacci, 12 ay) | SPY'nin 12 aylık getirisi BIL'den yüksekse SPY ve VEU'dan (ABD dışı hisseler) iyi olanı, değilse AGG (ABD tahvili) | BIST 100, gram altın ve dolardan 12 aylık getirisi en yüksek olan |
| **sakin** (van Vliet ve Blitz) | Aday hisselerin son 3 yılda en az oynayan yarısından 12-1 aylık getirisi en yüksek 20 hisse, eşit ağırlık, 3 ayda bir | Aynı |
| **yari** (tahmin yok) | %50 SPY, %50 altın (GLD), yılda bir dengelenir | %50 BIST 100, %50 gram altın, yılda bir dengelenir |

Orijinal "sakin" formülü temettü ve geri alım verisini de kullanır; elimizde olmadığı için o parça yok.

Masraf: ABD'de işlem başına 1,5 dolar + %0,05, Türkiye'de %0,25. Vergi yok.

## Ölçüt

Karşılaştırma: ABD için SPY, Türkiye için BIST 100. Hesap dolar cinsinden yapılır.
Bir aday sanal portföye ancak şu üçü birden sağlanırsa girer:

1. Riske göre getirisi (BIL üstü getiri / oynaklık) 2012-2020'de endeksten yüksek.
2. Aynı ölçü 2021 sonrasında da endeksten yüksek.
3. En büyük düşüşü endeksinkinden küçük.

Birden fazlası geçerse, iki dönemdeki kötü olan farkı en iyi olan seçilir. Her piyasadan en çok bir aday.
Sekiz deneme yapıldığı için birinin şansla geçmesi beklenir: geçmek kanıt değil, yalnızca izlemeye değer demektir.
Altının son yıllarda çok yükseldiği baştan biliniyordu; altın içeren adaylar bu yüzden avantajlı başlar.

## Aday sonuçları (dolar bazında, Şubat 2012 - Aralık 2026)

| Aday | ABD yıllık | ABD risk oranı 2012-20 / 2021+ | Türkiye yıllık | Türkiye risk oranı 2012-20 / 2021+ |
|---|---|---|---|---|
| trend | %8,5 | 0,73 / 0,37 | -%3,6 | -0,37 / 0,17 |
| momentum | %8,0 | 0,47 / 0,50 | -%0,5 | -0,22 / 0,21 |
| yari | %10,3 | 0,73 / 0,72 | %1,5 | -0,15 / 0,33 |
| sakin | %11,0 | 0,77 / 0,35 | **%6,9** | **0,34 / 0,29** |
| endeks | %13,9 | 0,86 / 0,66 | -%3,3 | -0,09 / 0,09 |

ABD'de ölçütü geçen yok. Türkiye'de yalnızca **sakin** geçti. TL bazında yılda yaklaşık %34 kazandırdı;
aynı hisselerin hepsine eşit para koymak %24 kazandırmıştı. Alım ayını kaydırmak, masrafı üç katına
çıkarmak ve en iyi 5 hisseyi yasaklamak sonucu değiştirmedi (yıllık %32-34).

Yine de kanıt değil: eşit ağırlığa göre farkın t değeri 2,2 ve sekiz deneme yapıldı. Listede borsadan
çıkan şirketler yok. Aynı kural ABD'de işe yaramadı.

## Sanal portföy ve haber freni (ilk karardan önce yazıldı)

Başlangıç: 10.000 dolar ve 400.000 TL. Karar gününden sonraki ilk kapanışta işlem yapılmış sayılır.
Tek istisna ilk alım: 23 Aralık 2026'da öğleden sonra, kapanıştan önce karar verildiği için kullanıcının
isteğiyle aynı günün kapanışından yapıldı. Bu değişiklik de o günün kapanışından önce yazıldı.

| Portföy | Seçim | Haber freni |
|---|---|---|
| us/kurallar, bist/kurallar | İlk botun kuralları | Yok |
| us/kurallar_haber, bist/kurallar_haber | Aynı | Var |
| bist/sakin | Sakin | Yok |
| bist/sakin_haber | Sakin | Var |

Frensiz ikizler, frenin işe yarayıp yaramadığını ölçmek içindir. Yenileme Şubat, Mayıs, Ağustos ve
Kasım sonunda yapılır. Haberler haftada bir kontrol edilir.

**Haber asla alım nedeni değildir.** Yalnızca satar veya alımı engeller:

- **Otomatik satış:** SEC 8-K madde 1.03 (iflas) veya 4.02 (eski mali tablolara güvenilmez);
  KAP'ta konusu iflas veya konkordato olan şirket bildirimi.
- **İnceleme:** SEC 8-K madde 3.01 (borsadan çıkarılma uyarısı) ve şüpheli kelime içeren başlıklar.
  Şu durumlardan biri *şirketin kendisi için* ve *güvenilir kaynakta* doğrulanırsa satılır: iflas veya
  konkordato; mali tablolarda hile veya geri çekme; şirket ya da üst yönetimi hakkında ceza soruşturması
  veya iddianame; borsadan çıkarılma; ana faaliyetin süresiz durması; borcunu ödeyememe.
  Satılmaz: olağan davalar, idari para cezaları, analist yorumları, hukuk bürosu ilanları, fiyat düşüşü,
  birleşme nedeniyle borsadan ayrılma, borsa değiştirme, geçici duruş. Şüphede kalınırsa tutulur.
- KAP'ta başlığı bir şey söylemeyen açıklamaların (özel durum, haber ve söylenti, olağan dışı fiyat hareketi)
  tam metni de okunur. 23 Aralık 2026'da eklendi; satış ölçütü değişmedi.
- Satılan hisse, olaydan sonraki 90 gün boyunca frenli portföylere alınmaz. Para yenilemeye kadar nakitte bekler.

**İlk engellenen alım, 23 Aralık 2026:** Tam metin okununca ASTOR'un 28 Eylül ve 23 Ekim açıklamaları çıktı.
Savcılık soruşturması kapsamında şirkete ve ana hissedarlarına tedbir uygulanmış, sonra kaldırılmış; soruşturmanın
kapandığına dair açıklama yok. İlk alım henüz gerçekleşmeden (kapanıştan önce) bist/kurallar_haber'de ASTOR
yerine sıradaki aday CCOLA yazıldı. Frensiz ikizinde ASTOR duruyor.

**Değerlendirme:** en erken 6 ay sonra, **Haziran 2027 sonunda**. Gerçek para ancak
frenli portföy endeksi dolar bazında geçerse ve en büyük düşüşü endeksinkinden küçük kalırsa konuşulur.
Altı ay da kısa bir süredir; iyi sonuç tek başına kanıt sayılmaz.

## 2026 başında başlasaydık (23 Aralık 2026'da bakıldı)

İlk seçim 31 Aralık 2025 kapanışıyla, yalnızca o gün bilinen verilerle (`hissebot/yil.py`).

| 2026, 22 Aralık'a kadar | Getiri | Endeks | Dolar getirisi | Endeks, dolar |
|---|---|---|---|---|
| ABD, ilk kurallar | %8,9 | %8,5 | %8,9 | %8,5 |
| ABD, sakin | %5,6 | %8,5 | %5,6 | %8,5 |
| Türkiye, ilk kurallar | -%50,0 | -%2,9 | -%58,3 | -%19,1 |
| Türkiye, sakin | -%12,4 | -%2,9 | -%26,9 | -%19,1 |

- Yalnızca 2025 sonuna kadarki veriyle strateji seçimi tekrarlandı: Türkiye'de yine "sakin", ABD'de yine hiçbiri.
- Her yıl ayrı ayrı (2012-2026) endeksi geçme: ABD ilk kurallar 6/15, sakin 3/15; Türkiye ilk kurallar 8/15, sakin 12/15.
- Haber freni 2026 çöküşlerini (KLRHO, HEDEF, TEHOL) yakalamazdı. HEDEF'in 16 Eylül açıklamasında "soruşturma"
  yalnızca metinde geçiyor; fren başlığa ve özete bakıyor.
- Sonradan denenen fikir, "bir yılda X katına çıkanı alma": 2012-2025'te ilk kuralların yıllık ortalaması
  sınırsız %32,2; 3 kat %35,5; 5 kat %31,7; 10 kat %32,2. 2026 yine -%38 ile -%45. Tutarlı değil, kurala eklenmedi.

## Ek test: sakin + defter değeri (sonuç görülmeden önce yazıldı, 23 Aralık 2026)

**Kural (sakin_defter):** "Sakin" ile aynı. Tek fark: piyasa değeri / defter değeri (PD/DD) sektörünün en pahalı
üçte birinde olan hisse alınmaz. Sektörde 5'ten az hisse varsa bütün adaylarla kıyaslanır. Defter değeri
bilinmeyen veya eksi olan hisse de alınmaz. Üçte bir seçildi, çünkü yarısını elemek Türkiye'de 20 hisse
seçecek kadar aday bırakmayabilir.

**Ölçüt:** Türkiye ve ABD ayrı değerlendirilir, hesap dolar cinsindendir. Kural ancak şunların hepsi sağlanırsa işe yaradı sayılır:

1. Risk oranı hem 2012-2020'de hem 2021 sonrasında sade "sakin"den yüksek.
2. En büyük düşüşü sade "sakin"den büyük değil.
3. Alım ayları bir ve iki ay kaydırıldığında da tüm dönemin risk oranı sade "sakin"den yüksek.
4. ABD'de ayrıca yukarıdaki üç maddelik endeks ölçütünü geçmeli.

Geçerse mevcut portföyler değişmez, yanlarına yeni bir sanal portföy eklenir. Geçmezse eklenmez.
Yarısını eleme (1/2) ve 2026'nın tek başına sonucu yalnızca bilgi için raporlanır, karara etki etmez.

### Sonuç: geçmedi, eklenmedi

Risk oranı, dolar bazında. Parantez içi sade "sakin".

| | 2012-2020 | 2021 sonrası | En büyük düşüş | 1 ay kaydırınca | 2 ay kaydırınca |
|---|---|---|---|---|---|
| Türkiye | 0,29 (0,34) | 0,28 (0,29) | -%62 (-%53) | 0,28 (0,31) | 0,23 (0,33) |
| ABD | 0,72 (0,77) | 0,27 (0,35) | -%35 (-%35) | 0,48 (0,45) | 0,53 (0,56) |

Dolar bazında yıllık getiri: Türkiye %5,9 (%6,9), ABD %9,6 (%11,0). 2026'da Türkiye -%12,9 (-%12,6), ABD %6,6 (%2,9).
Bilgi için, yarısını eleme: Türkiye %7,9 (alım ayı kaydırılınca %4,7 ve %6,9), ABD %9,2. Alım ayına göre yön değiştirdiği için
buna da güvenilmez.

## Ek test: en ucuz 3 hisse + kâr hedefi (kullanıcının fikri; sonuç görülmeden önce yazıldı, 23 Aralık 2026)

**Kural (ucuz3):** Para üç eşit parçaya bölünür. Her parça, aday hisseler içinde kâr eden ve fiyat/kazanç ile PD/DD
sıralarının ortalamasına göre en ucuz hisseye girer (sektör ayrımı yok). Kapanışta kazanç hedefe ulaşmışsa ertesi
kapanışta satılır, para sıradaki en ucuz hisseye geçer. Satılan hisse 21 işlem günü geri alınmaz. Fikirde zarar
kuralı olmadığı için ana denemede de yok: hedefe ulaşmayan hisse beklenir.

- Ana deneme: hedef %5. Yanında %3, %10 ve %20. Her biri bir de "63 işlem gününde ulaşmazsa sat" kuralıyla denenir.
- Karşılaştırma: endeks; aynı hedefle rastgele 3 aday; en ucuz 3 hisseyi hedefsiz, 63 günde bir yenilemek.

**Ölçüt:** Yukarıdaki üç maddelik endeks ölçütü (dolar bazında). Ana denemenin ve sekiz denemenin en az beşinin
geçmesi gerekir. Geçerse ayrı bir sanal portföy olarak eklenir, geçmezse eklenmez. Mevcut portföyler değişmez.

### Sonuç: geçmedi, eklenmedi

Mart 2012 - Aralık 2026, dolar bazında, masraf düşülmüş.

| Deneme | Türkiye yıllık | Türkiye en büyük düşüş | ABD yıllık | ABD en büyük düşüş |
|---|---|---|---|---|
| **Hedef %5, beklemeli (ana)** | %1,4 | -%83 | %13,0 | -%63 |
| Hedef %3 / %10 / %20, beklemeli | -%2,1 / -%1,0 / -%2,0 | -%69 / -%76 / -%70 | %11,4 / %10,8 / %18,5 | -%63 / -%70 / -%66 |
| Hedef %3 / %5 / %10 / %20, 63 günde sat | -%11,7 / -%2,8 / -%3,0 / -%12,5 | -%94 / -%87 / -%80 / -%90 | %20,0 / %6,5 / %11,2 / %8,8 | -%58 / -%66 / -%63 / -%69 |
| En ucuz 3, hedefsiz, 63 günde yenile | -%17,7 | -%97 | %20,4 | -%64 |
| Rastgele 3, hedef %5 (12 denemenin ortancası) | -%7,5 | -%78 | %10,8 | -%55 |
| Endeks | -%3,3 | -%77 | %13,9 | -%34 |

- Ölçütü geçen: Türkiye'de 2/8 (beklemeli %10 ve %20, küçük farkla; ana deneme düşüş yüzünden kaldı), ABD'de 0/8.
- Ana denemede satışların Türkiye'de %95'i, ABD'de %98'i kârlı. Ama beklenen günlerin %60'ı ve %75'i bir yıldan
  uzun takılan az sayıda hissede geçti (RIG: 2014'ten beri, -%86).
- Başlangıç ayı kaydırılınca Türkiye sonucu yılda -%5,2 ile %3,4 arasında değişti.

**Veri düzeltmesi (23 Aralık 2026):** ERIE'nin hisse sayısı 2021'den kalma, başka bir pay sınıfına ait 2,5 milyon olarak
okunuyordu, bu yüzden şirket çok ucuz görünüyordu. Artık bir yıldan eski hisse sayısı kullanılmıyor (14 ABD şirketinin
bazı dönemleri etkilendi). Yukarıdaki ABD rakamları düzeltilmiş veriyle yeniden hesaplandı ("rastgele 3" ve
"yarısını eleme" satırları hariç). Hiçbir yöntemin ölçütü geçip geçmediği değişmedi; portföylerdeki hisseler de aynı kaldı.

### Sanal portföy: us/ucuz3 ve bist/ucuz3

Ölçütü geçmediği halde kullanıcının isteğiyle, yalnızca izlemek için eklendi. Hedef %5, süre sınırı ve haber freni yok.
Aday listesi (en ucuz 30) her yenilemede baştan yazılır, kâr hedefi her günün kapanışıyla hesaplanır. Geçmiş testte liste her
gün yenileniyordu. Üç ayda bir yenileyince sonuç: Türkiye yılda -%2,8 ile %0,2, ABD %14,5 ile %16,7, en büyük düşüş -%73 ile -%79.
Haziran 2027 değerlendirmesinde yukarıdaki ölçüte tabidir.

## Ek test: iş anlaşması ve yatırım haberleri (getiri hesaplanmadan önce yazıldı, 23 Aralık 2026)

**Veri:** KAP'ta 2012'den bugüne şirket açıklamaları. Yalnızca o gün en çok işlem gören 100 hisse. Haber türü başlıktan
belirlenir (`hissebot/olay.py`): *anlasma* (yeni iş ilişkisi, ihale, sözleşme imzası), *yatirim* (yatırım kararı, kapasite
artışı, varlık veya şirket alımı). Fesih, iptal, kredi, kira gibi başlıklar çıkarılır.
*buyuk_anlasma*: metinde yazan en büyük tutar, şirketin o günkü piyasa değerinin en az %5'i.

**Haberin etkisi:** Haber saat 17.00'den önceyse o günün, sonraysa ertesi işlem gününün kapanışında alınır. O gün tavana yakın
(%9,5 ve üstü) kapanan hisse alınamaz sayılır. 5, 21 ve 63 işlem günü sonraki getiri, aynı günün bütün adaylarının ortalamasıyla ve
BIST 100 ile kıyaslanır. Aynı ayın haberleri tek gözlem sayılır (aylık ortalamaların t değeri).

**Portföy (haber10):** 10 eşit parça. Kapanışa kadar gelen haberin hissesi ertesi kapanışta alınır, 63 işlem günü tutulup satılır.
Boş parça yoksa haber atlanır. Masraf %0,25.

**Ölçüt:** Üç tür ayrı değerlendirilir. Bir tür ancak şunların hepsi sağlanırsa sanal portföye eklenir:

1. 63 günlük fark, aday ortalamasına göre %0,5 masraftan büyük ve t değeri en az 2,4 (üç deneme yapıldığı için).
2. Fark hem 2012-2020'de hem 2021 sonrasında artı; BIST 100'e göre de artı.
3. haber10 portföyü dolar bazında yukarıdaki üç maddelik endeks ölçütünü geçiyor.

5 ve 21 günlük sonuçlar yalnızca bilgidir. Listede borsadan çıkan şirketler yok; bu, sonucu olduğundan iyi gösterebilir.

### Sonuç: üç tür de geçmedi, eklenmedi

63 işlem günü sonra, aday ortalamasına göre fark (parantez içi t değeri; gereken 2,4). 2012 - Aralık 2026.

| Haber türü | Haber sayısı | Fark | 2012-2020 | 2021 sonrası | Adayları geçen haber | haber10, dolar, yıllık | En büyük düşüş |
|---|---|---|---|---|---|---|---|
| anlasma | 2.314 | %0,1 (0,1) | -%0,3 | %0,7 | %39 | -%7,8 | -%86 |
| yatirim | 1.228 | -%1,7 (-1,9) | -%2,5 | -%0,4 | %41 | -%11,8 | -%86 |
| buyuk_anlasma | 426 | %1,6 (1,1) | %2,9 | -%0,1 | %42 | -%9,0 | -%85 |
| BIST 100 | | | | | | -%3,0 | -%77 |

- Fiyat haberden önce hareket ediyor: anlaşma açıklayan hisse, haberden önceki 63 günde adaylardan %3,0, önceki 5 günde %0,6,
  haber günü %0,3 fazla yükselmiş. Sonrasında kalıcı fark yok.
- Bilgi için: futbol kulüplerinin 55 oyuncu sözleşmesi çıkarılınca anlaşma farkı -%0,2; piyasa değerinin %20'sini aşan 139
  anlaşmada -%0,2.
- İlk hesaptan sonra düzeltilenler: 2016 öncesi 443 sayfanın metni okunamıyordu; tutarı yanlış yazılmış veya şirketin piyasa
  değerinin 10 katını aşan anlaşmalar okuma hatası sayıldı. Sonucun yönü değişmedi (önce %1,9, sonra %1,6).
- Sınırlar: haberin iyi mi kötü mü olduğu yalnızca başlıktan anlaşıldı; tutar, metindeki en büyük rakam.
