"""PDKS (personel devam kontrol sistemi) giris-cikis kayitlari.

Kayitlar vardiya planinin uzerine kusur eklenerek turetilir. Gercek bir
PDKS verisi hicbir zaman planla birebir ortusmez; kural motorunun
calisabilmesi icin bu sapmalarin veriye bilincli olarak konmasi gerekir.

Modellenen sapmalar:
  - erken gelme / gec kalma (normal dagilim)
  - gec cikis: yogun gunlerde artan fazla mesai
  - unutulan cikis kaydi (kart okutmadan ayrilma)
  - unutulan giris kaydi
  - devamsizlik (plana ragmen gelmeme)
  - planda olmadigi halde calisma (OFF veya izinli gunde giris)
"""

from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd

from ..config import VARDIYA_TIPLERI

SAPMA_ORANLARI = {
    "cikis_kaydi_yok": 0.015,
    "giris_kaydi_yok": 0.008,
    "devamsizlik": 0.010,
    "off_gunu_calisma": 0.006,
    "izin_gunu_calisma": 0.003,
}

# Giris ve cikis sapmalarinin dakika cinsinden dagilimi (ortalama, std)
GIRIS_SAPMA = (-7.0, 11.0)      # cogunlukla birkac dakika erken gelinir
CIKIS_SAPMA = (10.0, 22.0)      # cikis genelde gecikir


def pdks_kayitlari(
    plan: pd.DataFrame,
    doluluk: pd.DataFrame,
    rng: np.random.Generator | None = None,
    sapma_oranlari: dict[str, float] | None = None,
) -> pd.DataFrame:
    """Plandan gerceklesen giris-cikis kayitlari uretir.

    Donen kolonlar:
        tarih, sicil_no, departman_kodu, giris_zamani, cikis_zamani,
        kayit_kaynagi, sapma_turu
    sapma_turu yalnizca sentetik veriyi dogrulamak icindir; gercek bir
    PDKS cikti dosyasinda boyle bir kolon bulunmaz, kural motoru bu
    kolonu kullanmaz.
    """
    rng = rng or np.random.default_rng(23)
    oranlar = {**SAPMA_ORANLARI, **(sapma_oranlari or {})}
    doluluk_orani = dict(zip(doluluk["tarih"], doluluk["doluluk_orani"]))

    kayitlar = []

    for satir in plan.itertuples(index=False):
        kod = satir.vardiya_kodu
        vardiya = VARDIYA_TIPLERI[kod]
        oran = float(doluluk_orani.get(satir.tarih, 0.5))

        if not vardiya.calisma_mi:
            # Plansiz calisma: bos gununde cagrilan personel
            esik = (oranlar["izin_gunu_calisma"] if kod == "IZ"
                    else oranlar["off_gunu_calisma"])
            if kod in ("OFF", "IZ") and rng.random() < esik * (0.5 + oran):
                bas = dt.datetime.combine(satir.tarih, dt.time(9, 0)) + \
                    dt.timedelta(minutes=float(rng.normal(0, 90)))
                sure = float(rng.uniform(4, 9))
                kayitlar.append({
                    "tarih": satir.tarih,
                    "sicil_no": satir.sicil_no,
                    "departman_kodu": satir.departman_kodu,
                    "giris_zamani": bas.replace(second=0, microsecond=0),
                    "cikis_zamani": (bas + dt.timedelta(hours=sure)).replace(
                        second=0, microsecond=0),
                    "kayit_kaynagi": "pdks",
                    "sapma_turu": f"{kod.lower()}_gunu_calisma",
                })
            continue

        if rng.random() < oranlar["devamsizlik"]:
            continue                                   # hic gelmemis

        # Yogunluk arttikca cikis daha cok gecikir
        yogunluk_carpani = 0.6 + 1.6 * oran
        giris_sapma = float(rng.normal(*GIRIS_SAPMA))
        cikis_sapma = float(rng.normal(CIKIS_SAPMA[0] * yogunluk_carpani,
                                       CIKIS_SAPMA[1]))

        giris = satir.plan_baslangic + dt.timedelta(minutes=giris_sapma)
        cikis = satir.plan_bitis + dt.timedelta(minutes=cikis_sapma)

        sapma = ""
        if rng.random() < oranlar["cikis_kaydi_yok"]:
            cikis, sapma = pd.NaT, "cikis_kaydi_yok"
        elif rng.random() < oranlar["giris_kaydi_yok"]:
            giris, sapma = pd.NaT, "giris_kaydi_yok"

        kayitlar.append({
            "tarih": satir.tarih,
            "sicil_no": satir.sicil_no,
            "departman_kodu": satir.departman_kodu,
            "giris_zamani": giris if pd.isna(giris) else
                            giris.replace(second=0, microsecond=0),
            "cikis_zamani": cikis if pd.isna(cikis) else
                            cikis.replace(second=0, microsecond=0),
            "kayit_kaynagi": "pdks",
            "sapma_turu": sapma,
        })

    return pd.DataFrame(kayitlar).sort_values(
        ["tarih", "sicil_no"], ignore_index=True)
