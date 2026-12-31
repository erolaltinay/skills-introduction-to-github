# Borsalar arası fark botu (sahte para)

Bitcoin'in (BTC/USDT) fiyatını birkaç borsada aynı anda okur. Bir borsada alıp diğerinde satmak
ücretlerden ve güvenlik payından sonra kazandıracaksa bunu fırsat olarak kaydeder ve sahte
parayla işlem yapar. **Gerçek emir gönderen kod yoktur;** hesap, API anahtarı ya da şifre istemez.

Fikir: [Claude Code ile Trading Botu](https://dorukyalcinsoy.com/blog/claude-code-trading-botu/)

## Çalıştırma

Python 3.10+ yeterli, kurulacak paket yok. Windows'ta `python3` yerine `py` yazın.

```bash
cd fark-bot
python3 -m farkbot basla              # Ctrl+C ile durana kadar
python3 -m farkbot basla --dakika 10  # kısa deneme
python3 -m farkbot rapor              # sonuç
python3 -m farkbot gecmis             # son 30 gün, Coinbase ve Kraken
```

Aynı komutla kaldığı yerden sürer. Sıfırdan başlamak için `data` klasörünü silin. Bilgisayar
uyursa bot da durur.

## Ayarlar (`ayar.json`)

| Ayar | Anlamı |
|---|---|
| `borsalar` | Kullanılacak borsalar ve işlem başına ücretleri |
| `guvenlik_payi_yuzde` | Ücretlerin üstüne istenen ek fark |
| `islem_tutari_usdt` | Bir sahte işlemin büyüklüğü |
| `gecikme_saniye` | Fırsat görüldükten sonra işleme kadar geçen süre |
| `tarama_araligi_saniye` | Borsaların istek sınırını aşmamak için 2 saniye |

Ücretler en düşük hacimli müşterinin piyasa emri ücretidir (Aralık 2026). Coinbase ve Kraken
borsaların kendi yardım sayfalarından, Binance ve BtcTurk karşılaştırma sitelerinden alındı.
Kendi hesabınızın ücretini borsadan kontrol edip değiştirin. Aynı borsanın farklı ürünleri
(Coinbase Exchange, Coinbase Advanced) farklı ücret alabilir.

## Nasıl hesaplıyor

- Bakiye borsalara eşit bölünür, her payın yarısı USDT, yarısı BTC tutulur. Fark kapanmadan bir
  borsadan diğerine para gönderilemeyeceği için iki tarafta da hazır bakiye gerekir.
- Fiyat, emir defterindeki derinlikten hesaplanır; işlem gecikmeden sonraki fiyatla yapılır ve
  zarar edebilir.
- Aynı fark açık kaldığı sürece tek fırsat sayılır.
- 1,5 saniyede yanıt vermeyen ya da 60 saniyedir hiç değişmeyen fiyat kullanılmaz.
- Erişimi reddeden borsa o çalışmada bırakılır; engeli aşmaya çalışmaz.

**Hesaba katılmayanlar:** borsalar arası para taşıma ücreti, vergi ve elde tutulan BTC'nin değer
kaybı. Kâr yalnızca fark işlemlerinin sonucudur, gerçek sonuç bundan daha kötü olur.

## Kayıtlar (`data/`)

`firsatlar.csv` fırsatlar, `islemler.csv` sahte işlemler, `farklar.csv` her dakikanın en iyi
farkı, `durum.json` sahte bakiye. Saatler bilgisayarın saatidir.

## İlk sonuçlar (31 Aralık 2026)

- 10 dakikalık canlı deneme (BtcTurk, Coinbase, Kraken): 300 karşılaştırma, 0 fırsat. En iyi anda
  bile ücretlerden sonra %0,72 zarar.
- Son 30 gün, 718 saat sonu (Coinbase, Kraken): en büyük fark %0,73, gereken yaklaşık %1,45;
  0 fırsat. Her borsada ücret %0,10 olsaydı 24 fırsat ve toplam +4,55 USDT. Saat sonu fiyatları
  aynı ana ait olmadığı için bu bir üst sınırdır.

Bulut sunucusundaki kısa denemelerin toplamı `hisse-bot/sanal/fark/` içinde birikir ve
`hisse-bot/sanal/DURUM.md` raporunda görünür:
`python3 -m farkbot --klasor ../hisse-bot/sanal/fark basla --dakika 10`

Yatırım tavsiyesi değildir.
