# Meme coin simülasyon botu

Solana meme coinlerini tarar, riskli olanları eler, sinyal gelen tek bir coine girer ve
zarar %14'e ulaşınca satış yapar. **Yalnızca sanal parayla çalışır:** cüzdan bağlantısı,
özel anahtar ya da gerçek işlem gönderen kod yoktur.

## Çalıştırma

Python 3.10+ yeterli, kurulacak paket yok.

```bash
cd meme-bot
python3 -m memebot scan             # tek tarama, işlem yapmaz
python3 -m memebot run --hours 6    # 30 sanal dolarla 6 saat
python3 -m memebot report           # sonuçlar
```

Uzun deneme için `--hours 336` (14 gün) verin; bilgisayar açık ve uyku modu kapalı kalmalı.
Windows'ta `python3` yerine `py` yazın.

`Ctrl+C` ile durur, aynı komutla kaldığı yerden sürer. İşlemler `data/trades.csv` dosyasında.
Sıfırdan başlamak için `data` klasörünü silin.

## Nasıl çalışır

1. **Keşif:** GeckoTerminal ve DexScreener'daki yeni, trend ve çok işlem gören coinler.
2. **Piyasa elemesi:** likidite, hacim, yaş, piyasa değeri, satış yapılabiliyor mu.
3. **Kontrat elemesi (RugCheck):** yeni coin basma, cüzdan dondurma, transfer vergisi,
   kilitsiz likidite, birkaç cüzdanda toplanma. Veri yoksa coin elenir.
4. **Alım sinyali:** 5 dakikalık ve 1 saatlik yükseliş, alıcı baskısı, artan hacim.
5. **Al-sat denemesi:** Jupiter'den gerçek fiyat teklifi; hemen satınca %3'ten çok kaybettiren coin alınmaz.
6. **Çıkış:** %14 zarar-kes; %20 kârdan sonra tepeden %10 düşüşte kâr-al; en çok 45 dakika.
7. Bakiye tepesinden %50 düşerse bot durur.

Simülasyon; havuz ücretini, işlem ücretini ve ek %0,5 kaymayı hesaba katar.

## Ayarlar

Tüm ayarlar `memebot/config.py` içinde. Değiştirmek için bir JSON dosyası verin:

```bash
echo '{"stop_loss_pct": 10, "position_pct": 50}' > ayar.json
python3 -m memebot run --config ayar.json
```

Jupiter anahtarsız adresini kademeli olarak kapatıyor. Teklif hataları görürseniz
portal.jup.ag'den ücretsiz anahtar alıp `JUPITER_API_KEY` ortam değişkenine yazın.

## Sınırlar

- Zarar-kes %14 kaybı **garanti etmez**. Fiyat bir anda çökerse satış çok daha düşükten olur;
  simülasyon bunu gerçek teklifle kaydeder.
- Filtreler rug riskini azaltır, sıfırlamaz.
- Alım sinyalinin kâr ettirdiği kanıtlanmadı. Birkaç saatlik iyi sonuç şans olabilir.
- Gerçek işlemde başarısız işlemler, botlarla rekabet ve gecikme sonucu daha da kötüleştirir.

## Testler

```bash
python3 -m pytest -q
```
