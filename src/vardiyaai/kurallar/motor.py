"""Kural motoru: butun kontrolleri calistirip tek tablo dondurur."""

from __future__ import annotations

from collections.abc import Callable, Sequence

import pandas as pd

from .mevzuat import KURALLAR
from .temel import Bulgu, CalismaKaydi
from .uzlastirma import uzlastir

BULGU_KOLONLARI = [
    "kural_kodu", "siddet", "sicil_no", "tarih", "departman_kodu",
    "aciklama", "dayanak", "olculen", "sinir",
]


class KuralMotoru:
    """Mevzuat kurallarini ve uzlastirmayi calistirir.

    Ayni motor iki asamada kullanilir:
      - plan asamasi: yalnizca plan verilir, ihlal olusmadan uyarir
      - denetim asamasi: plan + gerceklesen verilir, fiili durumu olcer
    """

    def __init__(self, kurallar: Sequence[Callable] | None = None):
        self.kurallar = list(kurallar) if kurallar is not None else list(KURALLAR)

    def _kurallari_uygula(self, calisma: pd.DataFrame) -> list[Bulgu]:
        bulgular: list[Bulgu] = []
        for kural in self.kurallar:
            bulgular.extend(kural(calisma))
        return bulgular

    def plani_kontrol_et(self, plan: pd.DataFrame) -> pd.DataFrame:
        """Planlanan vardiyalari mevzuata gore denetler."""
        return self._tablo(self._kurallari_uygula(CalismaKaydi.plandan(plan)),
                           kaynak="plan")

    def gerceklesmeyi_kontrol_et(self, pdks: pd.DataFrame) -> pd.DataFrame:
        """Gerceklesen giris-cikislari mevzuata gore denetler."""
        return self._tablo(self._kurallari_uygula(CalismaKaydi.pdksten(pdks)),
                           kaynak="gerceklesen")

    def tam_kontrol(self, plan: pd.DataFrame, pdks: pd.DataFrame) -> pd.DataFrame:
        """Plan, gerceklesen ve ikisi arasindaki farklari birlikte denetler."""
        parcalar = [
            self.plani_kontrol_et(plan),
            self.gerceklesmeyi_kontrol_et(pdks),
            self._tablo(uzlastir(plan, pdks), kaynak="uzlastirma"),
        ]
        return pd.concat(parcalar, ignore_index=True).sort_values(
            ["tarih", "sicil_no", "kural_kodu"], ignore_index=True)

    @staticmethod
    def _tablo(bulgular: list[Bulgu], kaynak: str) -> pd.DataFrame:
        if not bulgular:
            return pd.DataFrame(columns=BULGU_KOLONLARI + ["kaynak"])
        df = pd.DataFrame([b.satir() for b in bulgular])
        df["kaynak"] = kaynak
        return df


def kontrol_et(plan: pd.DataFrame, pdks: pd.DataFrame | None = None) -> pd.DataFrame:
    """Kisayol: varsayilan kural setiyle denetim yapar."""
    motor = KuralMotoru()
    if pdks is None:
        return motor.plani_kontrol_et(plan)
    return motor.tam_kontrol(plan, pdks)


def ozet(bulgular: pd.DataFrame) -> pd.DataFrame:
    """Kural ve siddet bazinda sayim tablosu."""
    if bulgular.empty:
        return pd.DataFrame(columns=["kural_kodu", "siddet", "adet", "kisi"])
    return (bulgular.groupby(["kural_kodu", "siddet"])
            .agg(adet=("sicil_no", "size"), kisi=("sicil_no", "nunique"))
            .reset_index().sort_values("adet", ascending=False, ignore_index=True))
