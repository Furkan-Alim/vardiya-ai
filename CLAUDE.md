# VardiyaAI — proje bağlamı

Otel ve restoran gibi vardiyalı çalışan işletmeler için vardiya planlama
ve İş Kanunu uyum platformu. Turkcell "Yarının Teknoloji Liderleri"
yarışmasına bireysel başvuru projesi (son başvuru 15 Ocak 2027).

## Kesin kurallar

**Kişisel veri asla depoya girmez.** Geliştirme sırasında gerçek bir otel
grubunun verisi incelendi ama hiçbir satırı, hiçbir çalışan adı, sicil
numarası veya işletme adı bu depoda bulunmaz. `data/` dizini
`.gitignore` içindedir. Yeni bir veri kaynağı eklenirse aynı kural geçerlidir.

**İşletme adı yazılmaz.** Kaynak veriden söz edilirken "bir otel grubu"
denir. Tesis kodları da kullanılmaz.

**Mevzuat kararları deterministiktir.** Bir ihlalin var olup olmadığı
hesapla belirlenir, modelle tahmin edilmez. Yapay zekâ yalnızca tahmin
katmanında ve asistanda kullanılır. Bu, hukuki sonuç doğuran bir üründe
bilinçli bir tasarım kararıdır; kural motoruna dil modeli sokulmaz.

**Sayılar tek yerden gelir.** Mevzuat eşikleri `config.MEVZUAT`,
işletmeye özel ayarlar `config.ISLETME` içindedir. Kural kodlarında
sabit sayı yazılmaz.

## Dil

Kod, yorum ve değişken adları Türkçe; kodda Türkçe karakter
kullanılmaz (`calisma_saati`, `ihlal`). Kullanıcıya görünen metinler
tam Türkçe yazılır.

## Yapı

```
src/vardiyaai/
  config.py          mevzuat eşikleri, vardiya ve departman tanımları
  synth/             sentetik veri üreteci (occupancy, hotel, schedule, pdks)
  kurallar/          temel, mevzuat, uzlastirma, motor
scripts/
  generate_data.py   veri üretimi
  uyum_raporu.py     komut satırı uyum raporu
docs/kalibrasyon.md  gerçek veriden ölçülen parametreler
```

## Çalıştırma

```bash
pip install -r requirements.txt
python scripts/generate_data.py      # data/ altına 4 CSV
python scripts/uyum_raporu.py        # uyum denetimi
python -m pytest tests/ -q           # 49 test
```

## Kalibrasyon

Üreteç parametreleri gerçek veriden ölçülmüştür; ayrıntı ve
karşılaştırma tablosu `docs/kalibrasyon.md` içindedir. Üreteci
değiştirirsen `tests/test_kalibrasyon.py` kırılabilir: bu bir uyarıdır,
sentetik veri gerçeğinden uzaklaşıyor demektir. Testi gevşetmek yerine
parametreyi düzelt.

En kritik bulgu: medyan çalışanın haftalık net çalışma süresi tam
45,0 saattir, yani yasal tavanın dibinde ve hiç payı yoktur. Üreteç
bu özelliği taşımalıdır.

## Dikkat edilecek incelik

İş Kanunu m.68 ara dinlenmeyi çalışma süresine bağlar, çalışma süresi
ise vardiya süresinden mola düşülerek bulunur. Tanım dairesel olduğu
için bazı vardiya sürelerinde sabit nokta yoktur (örn. 8,2 saat).
`MevzuatKurallari.asgari_mola_dk` kanunu sağlayan en küçük molayı
arayarak bunu çözer. Bu fonksiyonu basitleştirmeye çalışma; önceki
sürüm binlerce sahte ihlal üretiyordu.
