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
