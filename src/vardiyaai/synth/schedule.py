"""Haftalik vardiya plani uretimi.

Plan, bir departman muduruyle ayni mantikla kurulur: once gunluk ihtiyac
hesaplanir, sonra musait personel arasindan haftalik saati en dusuk olan
kisiler secilir. Insan planlamasini taklit etmek icin bilincli olarak
kusurludur -- belirli bir oranda dinlenme ve ardisik gun kurallari
cignenir. Kural motorunun bulacak bir seyi olmasi icin bu sarttir.

Uretilen plan "planlanan" veridir; gerceklesen giris-cikislar pdks.py
tarafindan bu planin uzerine kusurlar eklenerek turetilir.
"""

from __future__ import annotations

import datetime as dt
from collections import defaultdict

import numpy as np
import pandas as pd

from ..config import DEPARTMANLAR, VARDIYA_TIPLERI
from .hotel import aktif_mi


# Vardiyalarin atanma sirasi: kucuk sayi once atanir. Gece vardiyasi
# dinlenme kurali yuzunden en dar aday havuzuna sahiptir.
ATAMA_ONCELIGI = {"C": 0, "O": 1, "B": 2, "K": 3, "G": 4, "A": 5}

# Rotasyona uymayan vardiyaya atanmanin maliyeti. Haftalik saatlerden cok
# buyuk secilmistir: posta disindan secim ancak posta havuzu tukendiginde
# yapilir, yani kural pratikte serttir.
ROTASYON_CEZASI = 1000.0

# Plani kuran kisinin kurallari esnetme orani. Gercek hayatta bu esnemeler
# bilgisizlikten degil, personel yetmediginden olur.
# Olculen degerler, bkz. docs/kalibrasyon.md
ESNETME_ORANLARI = {
    "kisa_dinlenme": 0.030,      # gercek veride ardisik ciftlerin %3,0'u
    "fazla_ardisik_gun": 0.300,  # gercek veride haftalarin %6'si 7 gun
                                 # (atama basina oran; hafta basina %6 verir)
    "uzun_vardiya": 0.004,       # gercek veride vardiyalarin %0,4'u 11 saat ustu
}


def _vardiya_zamanlari(tarih: dt.date, kod: str) -> tuple[dt.datetime, dt.datetime]:
    """Vardiyanin baslangic ve bitis zaman damgalari (gece yarisi asimi dahil)."""
    v = VARDIYA_TIPLERI[kod]
    bh, bm = (int(x) for x in v.baslangic.split(":"))
    bas = dt.datetime.combine(tarih, dt.time(bh, bm))
    return bas, bas + dt.timedelta(hours=v.brut_saat)


def _gunluk_vardiya_ihtiyaci(dep, misafir: int) -> dict[str, int]:
    """Bir departmanin gunluk ihtiyacini vardiyalara boler."""
    toplam = dep.gunluk_ihtiyac(misafir)
    ihtiyac = {}
    for kod, pay in dep.vardiya_dagilimi.items():
        kisi = int(np.round(toplam * pay))
        # 24 saat kadro bulundurmasi gereken departmanlarda gece bos kalamaz
        if kisi < 1 and (dep.yirmi_dort_saat or pay >= 0.3):
            kisi = 1
        if kisi > 0:
            ihtiyac[kod] = kisi
    return ihtiyac


def _izin_planla(
    personel: pd.DataFrame,
    baslangic: dt.date,
    bitis: dt.date,
    rng: np.random.Generator,
) -> dict[str, set[dt.date]]:
    """Yillik izinleri dagitir.

    Belirsiz sureli sozlesmeliler yilda 14 gun izin kullanir ve bunu
    agirlikli olarak dusuk sezonda alir. Gercek veride yaz aylarinda da
    kayitlarin %4'u izindir, yani sezon icinde izin tamamen durmaz;
    agirliklar bunu yansitacak sekilde secilmistir. Sezonluk personelin
    yillik izni yoktur.
    """
    izinler: dict[str, set[dt.date]] = defaultdict(set)
    for _, p in personel.iterrows():
        sezonluk = p["sozlesme_turu"] == "sezonluk"
        for yil in range(baslangic.year, bitis.year + 1):
            # Sezonluk personelin yillik izin hakki yoktur ama gercek veride
            # kayitlarin %4'u izindir: sezon icinde ucretli/ucretsiz kisa
            # izinler kullanilir. Bu yuzden onlara da birkac gun verilir.
            kalan = 5 if sezonluk else 14
            while kalan > 0:
                uzunluk = min(kalan, int(rng.choice([2, 5, 7, 14], p=[.25, .35, .28, .12])))
                if sezonluk:
                    bas_ay = int(p["sezon_baslangic_ay"] or 5)
                    bit_ay = int(p["sezon_bitis_ay"] or 10)
                    ay = int(rng.integers(bas_ay, bit_ay + 1))
                else:
                    ay = int(rng.choice([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],
                                        p=[.17, .17, .12, .10, .05, .03, .02,
                                           .02, .03, .07, .11, .11]))
                gun = int(rng.integers(1, 20))
                try:
                    ilk = dt.date(yil, ay, gun)
                except ValueError:
                    continue
                for i in range(uzunluk):
                    g = ilk + dt.timedelta(days=i)
                    if baslangic <= g <= bitis:
                        izinler[p["sicil_no"]].add(g)
                kalan -= uzunluk
    return izinler


def vardiya_plani(
    personel: pd.DataFrame,
    doluluk: pd.DataFrame,
    rng: np.random.Generator | None = None,
    esnetme_oranlari: dict[str, float] | None = None,
) -> pd.DataFrame:
    """Gunluk vardiya plani uretir (her personel icin her gun bir satir).

    Donen kolonlar:
        tarih, sicil_no, departman_kodu, vardiya_kodu,
        plan_baslangic, plan_bitis, plan_mola_dk, plan_net_saat
    """
    rng = rng or np.random.default_rng(11)
    oranlar = {**ESNETME_ORANLARI, **(esnetme_oranlari or {})}

    tarihler = list(doluluk["tarih"])
    misafirler = dict(zip(doluluk["tarih"], doluluk["misafir_sayisi"]))
    izinler = _izin_planla(personel, tarihler[0], tarihler[-1], rng)

    dep_personel: dict[str, list[dict]] = defaultdict(list)
    for _, p in personel.iterrows():
        dep_personel[p["departman_kodu"]].append(p.to_dict())

    # Haftalik vardiya rotasyonu. Oteller personeli surekli ayni vardiyada
    # tutmaz; bir hafta sabah, ertesi hafta aksam calisilir. Rotasyon
    # olmazsa 11 saat dinlenme kurali herkesi tek vardiyaya kilitler ve
    # sabah kadrosu bos kalir. Her personele bir baslangic ofseti verilir.
    rotasyon_ofseti = {
        p["sicil_no"]: int(rng.integers(0, 3))
        for kisiler in dep_personel.values() for p in kisiler
    }

    posta_onbellek: dict[tuple[str, tuple[int, int]], dict[str, str]] = {}

    def haftalik_postalar(
        dep_kod: str, iso_hafta: tuple[int, int], siciller: list[str]
    ) -> dict[str, str]:
        """Hafta basinda departmandaki herkese bir posta atar.

        Postalar departmanin vardiya dagilimina gore oranli bolunur, boylece
        kat hizmetlerinde %65 sabahci / %35 aksamci dengesi korunur. Kisilerin
        hangi postaya dustugu hafta numarasina gore kaydirilir; bu da gercek
        otellerdeki haftalik rotasyonu taklit eder.
        """
        anahtar = (dep_kod, iso_hafta)
        onbellek = posta_onbellek.get(anahtar)
        if onbellek is not None:
            return onbellek

        dagilim = DEPARTMANLAR[dep_kod].vardiya_dagilimi
        kodlar = sorted(dagilim, key=lambda k: ATAMA_ONCELIGI.get(k, 99))
        paylar = np.array([dagilim[k] for k in kodlar], dtype=float)
        paylar /= paylar.sum()

        n = len(siciller)
        sayilar = np.floor(paylar * n).astype(int)
        while sayilar.sum() < n:                      # artan kisileri dagit
            sayilar[int(np.argmax(paylar * n - sayilar))] += 1

        sirali = sorted(
            siciller,
            key=lambda sc: ((rotasyon_ofseti[sc] + iso_hafta[1]) % max(n, 1), sc),
        )
        atama: dict[str, str] = {}
        imlec = 0
        for kod, adet in zip(kodlar, sayilar):
            for sc in sirali[imlec:imlec + adet]:
                atama[sc] = kod
            imlec += adet

        posta_onbellek[anahtar] = atama
        return atama

    # Personel durumu
    son_bitis: dict[str, dt.datetime] = {}
    ardisik_gun: dict[str, int] = defaultdict(int)
    hafta_saat: dict[str, float] = defaultdict(float)
    aktif_hafta: dict[str, tuple[int, int]] = {}

    satirlar = []

    for tarih in tarihler:
        iso_hafta = tarih.isocalendar()[:2]
        misafir = misafirler[tarih]
        bugun_calisan: set[str] = set()

        for dep_kod, dep in DEPARTMANLAR.items():
            ihtiyac = _gunluk_vardiya_ihtiyaci(dep, misafir)

            aktifler = [p["sicil_no"] for p in dep_personel[dep_kod]
                        if aktif_mi(p, tarih)]
            postalar = haftalik_postalar(dep_kod, iso_hafta, aktifler)

            # Atama sirasi onemli: gece vardiyasina aday bulmak en zordur,
            # cunku onceki gun aksam calisan kimse 11 saat dinlenme kuralini
            # saglayamaz. Kolay vardiyalar once dagitilirsa geceye kimse
            # kalmaz. Bu yuzden zorluk sirasina gore atanir.
            sirali = sorted(ihtiyac.items(),
                            key=lambda kv: ATAMA_ONCELIGI.get(kv[0], 99))
            for vardiya_kod, kisi_sayisi in sirali:
                bas, _ = _vardiya_zamanlari(tarih, vardiya_kod)

                adaylar = []
                for p in dep_personel[dep_kod]:
                    sicil = p["sicil_no"]
                    if sicil in bugun_calisan:
                        continue
                    if not aktif_mi(p, tarih):
                        continue
                    if tarih in izinler.get(sicil, ()):
                        continue

                    # Haftalik sayaclari sifirla
                    if aktif_hafta.get(sicil) != iso_hafta:
                        aktif_hafta[sicil] = iso_hafta
                        hafta_saat[sicil] = 0.0

                    ceza = 0.0
                    onceki = son_bitis.get(sicil)
                    if onceki is not None:
                        bosluk = (bas - onceki).total_seconds() / 3600
                        if bosluk < 11:
                            if rng.random() > oranlar["kisa_dinlenme"]:
                                continue        # kurala uyuldu, bu kisi atlandi
                            ceza += 50          # ihlal edildi ama son care olarak
                    if ardisik_gun[sicil] >= 6:
                        if rng.random() > oranlar["fazla_ardisik_gun"]:
                            continue
                        ceza += 50
                    if postalar.get(sicil) != vardiya_kod:
                        ceza += ROTASYON_CEZASI

                    adaylar.append((hafta_saat[sicil] + ceza, rng.random(), p))

                adaylar.sort(key=lambda t: (t[0], t[1]))
                secilenler = adaylar[:kisi_sayisi]

                for _, _, p in secilenler:
                    sicil = p["sicil_no"]
                    kod = vardiya_kod
                    # Personel yetmediginde planlamaci vardiyayi uzatir
                    if kod in ("A", "G", "B") and rng.random() < oranlar["uzun_vardiya"]:
                        kod = "O"
                    v = VARDIYA_TIPLERI[kod]
                    vb, vs = _vardiya_zamanlari(tarih, kod)

                    satirlar.append({
                        "tarih": tarih,
                        "sicil_no": sicil,
                        "departman_kodu": dep_kod,
                        "vardiya_kodu": kod,
                        "plan_baslangic": vb,
                        "plan_bitis": vs,
                        "plan_mola_dk": v.mola_dk,
                        "plan_net_saat": v.net_saat,
                    })
                    bugun_calisan.add(sicil)
                    son_bitis[sicil] = vs
                    ardisik_gun[sicil] += 1
                    hafta_saat[sicil] += v.net_saat

        # Calismayanlar: izinli mi, hafta tatili mi?
        for dep_kod, kisiler in dep_personel.items():
            for p in kisiler:
                sicil = p["sicil_no"]
                if sicil in bugun_calisan:
                    continue
                if not aktif_mi(p, tarih):
                    continue

                kod = "IZ" if tarih in izinler.get(sicil, ()) else "OFF"
                satirlar.append({
                    "tarih": tarih,
                    "sicil_no": sicil,
                    "departman_kodu": dep_kod,
                    "vardiya_kodu": kod,
                    "plan_baslangic": pd.NaT,
                    "plan_bitis": pd.NaT,
                    "plan_mola_dk": 0,
                    "plan_net_saat": 0.0,
                })
                ardisik_gun[sicil] = 0

    return pd.DataFrame(satirlar).sort_values(["tarih", "departman_kodu", "sicil_no"],
                                              ignore_index=True)
