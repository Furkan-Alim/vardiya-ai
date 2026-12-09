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
| Kural motoru (uyum kontrolu) | tamam |
| Web arayuzu (uyum panosu) | tamam |
| Tahmin motoru | siradaki |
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

## Uyum denetimi

```bash
python scripts/uyum_raporu.py
python scripts/uyum_raporu.py --sadece-plan
python scripts/uyum_raporu.py --cikti data/bulgular.csv
```

Kural motoru uc tur bulgu uretir:

| Siddet | Anlami |
|---|---|
| `ihlal` | Mevzuata aykirilik olusmus |
| `risk` | Henuz ihlal yok, sinira yaklasilmis; plan degistirilerek onlenebilir |
| `uyumsuzluk` | Plan ile kayit ortusmuyor; incelenmeli |

Uygulanan kurallar:

| Kod | Kural | Dayanak |
|---|---|---|
| `HAFTALIK_45_SAAT` | Haftalik calisma 45 saati asamaz | m.63 / m.41 |
| `GUNLUK_11_SAAT` | Gunluk calisma 11 saati asamaz | m.63 |
| `YILLIK_270_SAAT` | Yillik fazla calisma 270 saati asamaz | m.41 |
| `GECE_7_5_SAAT` | Gece calismasi 7,5 saati asamaz | m.69 |
| `ARA_DINLENME` | Vardiya suresine gore asgari mola | m.68 |
| `HAFTA_TATILI` | Yedi gunluk donemde 24 saat kesintisiz tatil | m.46 |
| `VARDIYA_ARASI_11_SAAT` | Iki vardiya arasi en az 11 saat | Postalar Yon. m.7 |

Ayni motor iki asamada calisir: plan asamasinda ihlal olusmadan uyarir,
denetim asamasinda gerceklesen kayitlari olcer. Kurallar deterministiktir;
bir ihlalin var olup olmadigi hesapla belirlenir, modelle tahmin edilmez.

### m.68'in dairesel tanimi

Ara dinlenme kademeleri calisma suresine baglidir, calisma suresi ise
vardiya suresinden mola dusulerek bulunur. Bu tanim bazi vardiya sureleri
icin sabit nokta vermez: 8,2 saatlik bir vardiyada 30 dk mola verilirse
calisma 7,7 saate cikar ve kanun 60 dk ister; 60 dk verilirse calisma
7,2 saate duser ve 30 dk yeterdi. Motor, kanunu saglayan en kucuk molayi
arayarak bu dairesellikten cikar (`MevzuatKurallari.asgari_mola_dk`).

## Web arayuzu

Uyum panosu statik calisir: kural motoru bulgulari JSON'a yazar, arayuz
onu okur. Boylece demo her zaman aninda acilir ve sunucu gerektirmez.
Gercek dosya yukleme destegi icin ilerde FastAPI katmani eklenecektir.

```bash
python scripts/web_veri_hazirla.py   # web/public/veri.json uretir
cd web && npm install && npm run dev
```

Pano dort bolumden olusur: ozet kutulari, aya gore bulgu grafigi,
kural ve departman tablolari, personel detayi (haftalik calisma
saatleri ve yasal sinir) ve suzulebilir bulgu listesi.

Renkler dogrulanmis bir veri gorsellestirme paletinden alinmistir;
siddet renkleri renk korlugu testinden gecer (en kotu cift DE 22,4) ve
her yerde metin etiketiyle birlikte gosterilir, renk tek basina anlam
tasimaz.

## Yapi

```
src/vardiyaai/
  config.py          mevzuat kurallari, vardiya ve departman tanimlari
  synth/
    occupancy.py     doluluk serisi
    hotel.py         personel kadrosu
    schedule.py      vardiya plani
    pdks.py          giris-cikis kayitlari
  kurallar/
    temel.py         ortak veri yapilari, normallestirme
    mevzuat.py       Is Kanunu kurallari
    uzlastirma.py    plan ile gerceklesenin karsilastirilmasi
    motor.py         kurallari calistirip rapor ureten katman
scripts/
  generate_data.py     uctan uca veri uretimi
  uyum_raporu.py       komut satiri uyum raporu
  web_veri_hazirla.py  arayuz icin JSON ciktisi
web/
  src/                 React + Vite + TypeScript uyum panosu
docs/
  kalibrasyon.md     gercek veriden olculen parametreler
tests/
  test_synth.py        ureteç dogrulamalari
  test_kalibrasyon.py  ureteç gercek veriye yakin mi
  test_kurallar.py     kural motoru birim testleri
```

## Test

```bash
python -m pytest tests/ -q
```

## Lisans ve veri notu

Bu proje sifirdan gelistirilmistir. Herhangi bir isletmenin gercek
verisini, kodunu veya ticari sirrini icermez.
