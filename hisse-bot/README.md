# Hisse botu: geçmiş testi

ABD (S&P 500) ve Borsa İstanbul hisselerini kârlılık, ucuzluk ve fiyat trendine göre puanlar,
12 hisse seçer ve yılda 4 kez yeniler. **Gerçek emir göndermez.** Yatırım tavsiyesi değildir.

```bash
pip install -r requirements.txt
python3 -m hissebot backtest --market us      # veya bist, all
python3 -m hissebot picks --market bist       # kuralların bugün seçtiği hisseler
python3 -m pytest -q
```

İlk çalıştırma veriyi indirir; Borsa İstanbul için birkaç saat sürebilir. Veri `data/` klasöründe kalır.

## Sanal portföy

`sanal/` klasöründe tutulur: `DURUM.md` güncel tablo, `defter.json` tüm kararlar ve incelenen haberler.
Kurallar ve değerlendirme ölçütü: [STRATEJILER.md](STRATEJILER.md). Haftada bir şu adımlar çalışır:

```bash
python3 -m hissebot sanal kontrol                     # gerekiyorsa yeni seçim, sonra haber kontrolü
python3 -m hissebot sanal karar ID tut "nedeni"       # karar bekleyen her haber için: tut veya sat
python3 -m hissebot sanal bitir                       # kararları deftere yazar, DURUM.md'yi yeniler
python3 -m hissebot sanal durum                       # karar almadan yalnızca fiyatları ve DURUM.md'yi yeniler
```

`python3 -m hissebot adaylar --market us` (veya `bist`) yeni strateji adaylarının geçmiş testini çalıştırır.

## İlk botun sonucu (Şubat 2012 - 22 Aralık 2026, masraf düşülmüş, yıllık getiri)

| | Bot | Endeks | Tüm adaylara eşit para |
|---|---|---|---|
| ABD, tümü | %10,5 | %13,9 | %13,0 |
| ABD, 2021 sonrası | %15,1 | %13,7 | %11,9 |
| BIST (TL), tümü | %24,6 | %21,5 | %24,3 |
| BIST (TL), 2021 sonrası | %28,1 | %39,6 | %30,3 |
| BIST (dolar), tümü | -%0,9 | -%3,3 | -%1,1 |

Farkların hiçbiri istatistiksel olarak anlamlı değil. Kurallar bu haliyle gerçek para için uygun değil.

## Sınırlar

- Kurallar sonuçlar görülmeden sabitlendi (`hissebot/config.py`). Bu sonuca bakıp ayarlamak testi geçersiz kılar.
- Borsadan çıkan şirketler ABD'de kısmen, BIST'te tamamen eksik: sonuçlar olduğundan iyi görünür.
- BIST 100 temettüleri içermez, hisse fiyatları içerir: karşılaştırma botun lehinedir.
- BIST'te yalnızca yıllık bilançolar kullanılır; yayım tarihi yıl sonundan 90 gün (2023'ten itibaren 150 gün) sonrası varsayılır.
- BIST'te bir günde %25'i aşan fiyat sıçramaları veri hatası sayılıp getiriden çıkarılır.
- Haberler geçmiş testine dahil değildir; yalnızca sanal portföyde denenir. Vergi hesaba katılmaz.

`us/ucuz3` ve `bist/ucuz3` portföyleri en ucuz 3 hisseye girer, her birini %5 kazançta satıp sıradakine geçer.
Geçmiş testte ölçütü geçemedi; yalnızca izlemek için eklendi (ayrıntı: `STRATEJILER.md`).
