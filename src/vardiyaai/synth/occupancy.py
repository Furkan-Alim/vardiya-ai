"""Gunluk doluluk serisi uretimi.

Gercek bir resort otelinin doluluk egrisi su bilesenlerden olusur:
  - yillik sezonsallik (Antalya icin yaz zirvesi)
  - hafta gunu etkisi (hafta sonu girisleri)
  - resmi tatil ve bayram sicramalari
  - rastgele gurultu ve kisa sureli trendler

Tahmin modulunun ogrenecek bir yapisi olmasi icin bu bilesenlerin
hepsi ayri ayri uretilir; sadece gurultu ogrenilemez olmalidir.
"""

from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd

from ..config import OTEL, OtelProfili


# Yaklasik resmi tatil ve bayram tarihleri (sentetik veri icin yeterli).
# Dini bayramlar her yil kaydigi icin yil bazinda verilmistir.
SABIT_TATILLER = [(1, 1), (4, 23), (5, 1), (5, 19), (7, 15), (8, 30), (10, 29)]

DINI_BAYRAMLAR = {
    2024: [(dt.date(2024, 4, 10), 3), (dt.date(2024, 6, 16), 4)],
    2025: [(dt.date(2025, 3, 30), 3), (dt.date(2025, 6, 6), 4)],
    2026: [(dt.date(2026, 3, 20), 3), (dt.date(2026, 5, 27), 4)],
    2027: [(dt.date(2027, 3, 9), 3), (dt.date(2027, 5, 16), 4)],
}


def tatil_gunleri(baslangic: dt.date, bitis: dt.date) -> dict[dt.date, str]:
    """Aradaki resmi tatil ve bayram gunlerini dondurur."""
    sonuc: dict[dt.date, str] = {}
    for yil in range(baslangic.year, bitis.year + 1):
        for ay, gun in SABIT_TATILLER:
            try:
                sonuc[dt.date(yil, ay, gun)] = "resmi_tatil"
            except ValueError:
                pass
        for ilk_gun, uzunluk in DINI_BAYRAMLAR.get(yil, []):
            for i in range(uzunluk):
                sonuc[ilk_gun + dt.timedelta(days=i)] = "dini_bayram"
    return {g: t for g, t in sonuc.items() if baslangic <= g <= bitis}


def doluluk_serisi(
    baslangic: dt.date,
    bitis: dt.date,
    otel: OtelProfili = OTEL,
    rng: np.random.Generator | None = None,
) -> pd.DataFrame:
    """Gunluk doluluk tablosu uretir.

    Donen kolonlar:
        tarih, hafta_gunu, ay, tatil_turu, doluluk_orani,
        dolu_oda, misafir_sayisi, giris_sayisi, cikis_sayisi
    """
    rng = rng or np.random.default_rng(42)
    gunler = pd.date_range(baslangic, bitis, freq="D")
    tatiller = tatil_gunleri(baslangic, bitis)

    # Yumusak gecisli sezon egrisi: aylik ortalamalari gun bazina interpole et
    aylik = otel.aylik_doluluk
    yil_ici_gun = np.array([g.dayofyear for g in gunler], dtype=float)
    ay_merkez = np.array([15 + 30.44 * (a - 1) for a in range(1, 13)])
    ay_deger = np.array([aylik[a] for a in range(1, 13)])
    # Dairesel interpolasyon icin seriyi iki yana uzat
    x = np.concatenate([ay_merkez - 365.25, ay_merkez, ay_merkez + 365.25])
    y = np.concatenate([ay_deger, ay_deger, ay_deger])
    sezon = np.interp(yil_ici_gun, x, y)

    hafta = np.array([otel.haftalik_etki[g.weekday()] for g in gunler])

    tatil_etki = np.ones(len(gunler))
    tatil_turleri = []
    for i, g in enumerate(gunler):
        tur = tatiller.get(g.date())
        tatil_turleri.append(tur or "")
        if tur == "dini_bayram":
            tatil_etki[i] = 1.22
        elif tur == "resmi_tatil":
            tatil_etki[i] = 1.10

    # Yavas degisen trend (rezervasyon dalgalanmasi) + gunluk gurultu
    trend = np.cumsum(rng.normal(0, 0.010, len(gunler)))
    trend = np.clip(trend - trend.mean(), -0.10, 0.10)
    gurultu = rng.normal(0, 0.025, len(gunler))

    oran = np.clip(sezon * hafta * tatil_etki + trend + gurultu, 0.05, 0.99)
    dolu_oda = np.round(oran * otel.oda_sayisi).astype(int)
    misafir = np.round(dolu_oda * otel.oda_basina_misafir).astype(int)

    df = pd.DataFrame({
        "tarih": gunler.date,
        "hafta_gunu": [g.weekday() for g in gunler],
        "ay": [g.month for g in gunler],
        "tatil_turu": tatil_turleri,
        "doluluk_orani": np.round(oran, 4),
        "dolu_oda": dolu_oda,
        "misafir_sayisi": misafir,
    })

    # Giris/cikis hareketleri: doluluk farkindan ve devir hizindan turetilir
    fark = df["dolu_oda"].diff().fillna(0)
    devir = np.round(df["dolu_oda"] * 0.17).astype(int)
    df["giris_sayisi"] = np.maximum(0, devir + np.maximum(fark, 0)).astype(int)
    df["cikis_sayisi"] = np.maximum(0, devir + np.maximum(-fark, 0)).astype(int)
    return df
