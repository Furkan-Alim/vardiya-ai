# VardiyaAI

Otel, restoran ve perakende gibi vardiyali calisan isletmeler icin
talep tahmini ve optimizasyon tabanli, Is Kanunu'na uyumlu vardiya
planlama platformu.

## Problem

Vardiya planlari cogunlukla Excel'de, gecmis deneyime gore hazirlanir.
Plan, personel giris-cikis kayitlari (PDKS) ve izinler ayri sistemlerde
tutuldugu icin fazla mesai ve yasal sure ihlalleri ancak ay sonunda,
bordro doneminde fark edilir. O noktada idari para cezasi ve fazla mesai
alacagi riski coktan dogmustur.

4857 sayili Is Kanunu'nun baslica sinirlari:

| Kural | Sinir | Madde |
|---|---|---|
| Haftalik calisma suresi | 45 saat | m.63 |
| Gunluk calisma suresi | 11 saat | m.63 |
| Yillik fazla calisma (isci basina) | 270 saat | m.41 |
| Gece calismasi | 7,5 saat | m.69 |
| Ara dinlenme | 15 / 30 / 60 dk | m.68 |
| Hafta tatili | kesintisiz 24 saat | m.46 |
| Vardiyalar arasi dinlenme | 11 saat | Postalar Yonetmeligi m.7 |

## Cozum

1. **Tahmin** — gecmis doluluk ve satis verisinden departman bazinda
   personel ihtiyacini tahmin eder.
2. **Optimizasyon** — ihtiyaci karsilayan, maliyeti ve fazla mesaiyi en
   aza indiren plani uretir. Yasal sinirlar modele sert kisit olarak
   girer, dolayisiyla ihlalli bir plan matematiksel olarak uretilemez.
3. **Uyum takibi** — plan ile gerceklesen giris-cikislari karsilastirir,
   ihlalleri olusmadan once uyarir.
4. **Asistan** — yoneticinin Turkce sorularini yanitlar.

## Durum

| Modul | Durum |
|---|---|
| Sentetik veri ureteci | tamam |
| Kural motoru (uyum kontrolu) | siradaki |
| Arayuz | planlandi |
| Tahmin motoru | planlandi |
| Optimizasyon motoru | planlandi |
| Asistan | planlandi |

## Kurulum

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux / macOS
pip install -r requirements.txt
```

## Veri uretimi

Proje gercek isletme verisi icermez ve kullanmaz. Butun gelistirme ve
testler sentetik veriyle yapilir.

```bash
python scripts/generate_data.py
python scripts/generate_data.py --baslangic 2024-01-01 --bitis 2026-12-31 --tohum 7
```

`data/` altina dort dosya uretir:

| Dosya | Icerik |
|---|---|
| `personel.csv` | kadro: departman, pozisyon, sozlesme turu, sezon araligi |
| `doluluk.csv` | gunluk doluluk orani, misafir sayisi, giris-cikis hareketleri |
| `plan.csv` | planlanan vardiyalar (her personel icin her gun bir satir) |
| `pdks.csv` | gerceklesen giris-cikis kayitlari |

Varsayilan ayarlarla 400 odalik bir resort oteli, 182 kisilik kadro ve
2 yillik veri uretilir.

### Ureteç neden kusurlu veri uretiyor?

Kusursuz veri uzerinde kural motoru test edilemez. Ureteç bilincli
olarak gercek hayattaki sapmalari tasir:

- plan tarafinda: 11 saatten az dinlenme ile ust uste vardiya,
  6 gunden fazla ardisik calisma, personel yetmediginde uzatilan vardiya
- PDKS tarafinda: erken/gec giris, gec cikis, unutulan cikis kaydi,
  unutulan giris kaydi, devamsizlik, izinli veya tatil gununde calisma

`pdks.csv` icindeki `sapma_turu` kolonu yalnizca sentetik veriyi
dogrulamak icindir. Gercek bir PDKS ciktisinda bu kolon bulunmaz ve
kural motoru bu kolonu kullanmaz.

## Yapi

```
src/vardiyaai/
  config.py          mevzuat kurallari, vardiya ve departman tanimlari
  synth/
    occupancy.py     doluluk serisi
    hotel.py         personel kadrosu
    schedule.py      vardiya plani
    pdks.py          giris-cikis kayitlari
scripts/
  generate_data.py   uctan uca veri uretimi
tests/
  test_synth.py      ureteç dogrulamalari
```

## Test

```bash
python -m pytest tests/ -q
```

## Lisans ve veri notu

Bu proje sifirdan gelistirilmistir. Herhangi bir isletmenin gercek
verisini, kodunu veya ticari sirrini icermez.
