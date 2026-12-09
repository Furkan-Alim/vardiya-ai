"""Personel kadrosu uretimi.

Resort otellerde kadro iki parcadir: yil boyu calisan cekirdek kadro ve
sezonluk kadro. Sezonluk personel genelde nisan-ekim arasinda ise baslar.
Bu ayrim veri icinde gercek bir desen olusturur; tahmin ve planlama
modullerinin bununla basa cikmasi gerekir.
"""

from __future__ import annotations

import datetime as dt
import unicodedata

import numpy as np
import pandas as pd

from ..config import DEPARTMANLAR, OTEL, OtelProfili

ADLAR_E = [
    "Ahmet", "Mehmet", "Mustafa", "Emre", "Burak", "Serkan", "Hakan", "Onur",
    "Kaan", "Cem", "Umut", "Baris", "Tolga", "Eren", "Deniz", "Alper",
    "Yusuf", "Ibrahim", "Murat", "Okan", "Selim", "Volkan", "Ozan", "Berk",
]
ADLAR_K = [
    "Ayse", "Fatma", "Zeynep", "Elif", "Merve", "Busra", "Seda", "Pinar",
    "Ebru", "Gamze", "Selin", "Derya", "Ceren", "Esra", "Hande", "Melis",
    "Nazli", "Oyku", "Sibel", "Tugce", "Yasemin", "Aslihan", "Dilek", "Ece",
]
SOYADLAR = [
    "Yilmaz", "Kaya", "Demir", "Sahin", "Celik", "Yildiz", "Yildirim",
    "Ozturk", "Aydin", "Ozdemir", "Arslan", "Dogan", "Kilic", "Aslan",
    "Cetin", "Kara", "Koc", "Kurt", "Ozkan", "Simsek", "Polat", "Korkmaz",
    "Erdogan", "Tas", "Aksoy", "Bulut", "Gunes", "Tekin", "Acar", "Bozkurt",
]


def _slug(metin: str) -> str:
    norm = unicodedata.normalize("NFKD", metin)
    return "".join(c for c in norm if not unicodedata.combining(c)).lower()


# Gunluk ihtiyacin kac katı kadro tutulacagi (bkz. docs/kalibrasyon.md)
KADRO_CARPANI = 1.17

YONETICI_ANAHTARLARI = ("Sef", "Amiri", "Mudur")


def _yonetici_mi(pozisyon: str) -> bool:
    return any(a in pozisyon for a in YONETICI_ANAHTARLARI)


def _pozisyon_sec(
    pozisyonlar: tuple[str, ...],
    sira: int,
    toplam: int,
    rng: np.random.Generator,
) -> str:
    """Departmandaki pozisyonu dagitir.

    Her 15 personele bir yonetici dusurulur; geri kalanlar uzman olmayan
    pozisyonlara agirlikli olarak dagitilir. Boylece kadroda gercekci bir
    piramit olusur.
    """
    if not pozisyonlar:
        return "Gorevli"

    yoneticiler = [p for p in pozisyonlar if _yonetici_mi(p)]
    digerleri = [p for p in pozisyonlar if not _yonetici_mi(p)] or list(pozisyonlar)

    yonetici_kotasi = max(1, round(toplam / 15)) if yoneticiler else 0
    if sira < yonetici_kotasi:
        return yoneticiler[sira % len(yoneticiler)]

    # Ilk sirada yazili pozisyon en yaygin olan
    agirlik = np.array([2.5 if i == 0 else 1.0 for i in range(len(digerleri))])
    return str(rng.choice(digerleri, p=agirlik / agirlik.sum()))


def personel_kadrosu(
    sezon_zirve_ihtiyaci: dict[str, float] | None = None,
    otel: OtelProfili = OTEL,
    rng: np.random.Generator | None = None,
    referans_yil: int = 2025,
) -> pd.DataFrame:
    """Departman bazinda personel kadrosu uretir.

    Kadro buyuklugu, zirve sezondaki gunluk ihtiyacin uzerine hafta tatili
    ve izin payi eklenerek hesaplanir. Carpan, gercek veride olculen
    haftalik 5,67 gunluk calismayi (haftalarin %71'i 6 gun) yeniden
    uretecek sekilde ayarlanmistir. Daha buyuk bir carpan herkesi haftada
    5 gune dusurur ve gercek yogunlugu yansitmaz.

    Donen kolonlar:
        sicil_no, ad_soyad, departman_kodu, departman, pozisyon, kidem,
        sozlesme_turu, ise_baslama, isten_ayrilma, haftalik_sozlesme_saati
    """
    rng = rng or np.random.default_rng(7)

    if sezon_zirve_ihtiyaci is None:
        zirve_misafir = int(otel.azami_misafir * max(otel.aylik_doluluk.values()))
        sezon_zirve_ihtiyaci = {
            kod: d.gunluk_ihtiyac(zirve_misafir) for kod, d in DEPARTMANLAR.items()
        }
    dusuk_misafir = int(otel.azami_misafir * min(otel.aylik_doluluk.values()))

    kayitlar = []
    sicil = 1000
    kullanilan_isimler: set[str] = set()

    for kod, dep in DEPARTMANLAR.items():
        zirve = sezon_zirve_ihtiyaci[kod]
        kis = dep.gunluk_ihtiyac(dusuk_misafir)

        # Cekirdek kadro kis ihtiyacini, toplam kadro zirve ihtiyacini karsilar
        cekirdek = max(2, int(np.ceil(kis * KADRO_CARPANI)))
        toplam = max(cekirdek, int(np.ceil(zirve * KADRO_CARPANI)))
        sezonluk = toplam - cekirdek

        for i in range(toplam):
            sicil += 1
            sezonluk_mu = i >= cekirdek

            while True:
                erkek = rng.random() < 0.58
                ad = rng.choice(ADLAR_E if erkek else ADLAR_K)
                soyad = rng.choice(SOYADLAR)
                ad_soyad = f"{ad} {soyad}"
                if ad_soyad not in kullanilan_isimler:
                    kullanilan_isimler.add(ad_soyad)
                    break

            pozisyon = _pozisyon_sec(dep.pozisyonlar, i, toplam, rng)

            if sezonluk_mu:
                # Sezonluk personel her yil ayni aylarda ise baslar ve
                # sezon sonunda ayrilir. Resort otellerde ayni kisiler
                # buyuk olcude her yil geri dondugu icin kadro listesinde
                # tek kayit tutulur; hangi aylarda aktif olduklari
                # sezon_baslangic_ay / sezon_bitis_ay ile belirlenir.
                ilk_yil = referans_yil - int(rng.integers(0, 4))
                baslama = dt.date(ilk_yil, int(rng.integers(4, 6)),
                                  int(rng.integers(1, 28)))
                ayrilma = None
                sezon_bas = int(rng.integers(4, 6))
                sezon_bit = int(rng.integers(10, 12))
                kidem = float(np.round(rng.uniform(0.2, 3.0), 1))
                sozlesme = "sezonluk"
            else:
                yil_once = int(rng.integers(0, 9))
                baslama = dt.date(referans_yil - yil_once,
                                  int(rng.integers(1, 13)),
                                  int(rng.integers(1, 28)))
                ayrilma = None
                kidem = float(np.round(
                    (dt.date(referans_yil, 12, 31) - baslama).days / 365.25, 1))
                sozlesme = "belirsiz_sureli"
                sezon_bas = sezon_bit = None

            kayitlar.append({
                "sicil_no": f"{kod}-{sicil}",
                "ad_soyad": ad_soyad,
                "departman_kodu": kod,
                "departman": dep.ad,
                "pozisyon": pozisyon,
                "kidem_yil": kidem,
                "sozlesme_turu": sozlesme,
                "ise_baslama": baslama,
                "isten_ayrilma": ayrilma,
                "sezon_baslangic_ay": sezon_bas,
                "sezon_bitis_ay": sezon_bit,
                "haftalik_sozlesme_saati": 45.0,
            })

    df = pd.DataFrame(kayitlar)
    df["eposta"] = [
        f"{_slug(a.split()[0])}.{_slug(a.split()[-1])}@otel.example"
        for a in df["ad_soyad"]
    ]
    return df


def aktif_mi(personel: "pd.Series | dict", tarih: dt.date) -> bool:
    """Personel verilen tarihte isletmede fiilen calisiyor mu?

    Belirsiz sureli personel ise baslama tarihinden itibaren siniriz
    calisir. Sezonluk personel ayrica yilin yalnizca belirli aylarinda
    aktiftir; sezon disinda kadroda gorunur ama planlanamaz.
    """
    if tarih < personel["ise_baslama"]:
        return False

    ayrilma = personel.get("isten_ayrilma") if isinstance(personel, dict) \
        else personel["isten_ayrilma"]
    if ayrilma is not None and not pd.isna(ayrilma) and tarih > ayrilma:
        return False

    bas = personel["sezon_baslangic_ay"]
    bit = personel["sezon_bitis_ay"]
    if bas is not None and not pd.isna(bas):
        if not (int(bas) <= tarih.month <= int(bit)):
            return False
    return True
