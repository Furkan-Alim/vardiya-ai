"""Kural motorunun ortak veri yapilari.

Butun kurallar ayni normallestirilmis tablo uzerinde calisir. Boylece
ayni kural seti hem planlanan vardiyalara hem gerceklesen giris-cikis
kayitlarina uygulanabilir: plan asamasinda onleyici, sonrasinda
denetleyici olarak.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from enum import Enum

import pandas as pd

from ..config import MEVZUAT


class Siddet(str, Enum):
    """Bir bulgunun agirligi.

    IHLAL  - mevzuata aykirilik olusmus durumda.
    RISK   - henuz ihlal yok ama sinira yaklasilmis; plan degistirilerek
             onlenebilir. Urunun asil degeri buradadir.
    UYUMSUZLUK - plan ile kayit ortusmuyor; mevzuat ihlali olmayabilir
             ama incelenmesi gerekir.
    """

    IHLAL = "ihlal"
    RISK = "risk"
    UYUMSUZLUK = "uyumsuzluk"


@dataclass(frozen=True)
class Bulgu:
    """Tek bir kural ihlali, riski veya uyumsuzlugu."""

    kural_kodu: str
    siddet: Siddet
    sicil_no: str
    tarih: dt.date
    aciklama: str
    dayanak: str = ""              # "4857 s. Is K. m.63" gibi
    olculen: float | None = None
    sinir: float | None = None
    departman_kodu: str = ""
    ek: dict = field(default_factory=dict)

    def satir(self) -> dict:
        return {
            "kural_kodu": self.kural_kodu,
            "siddet": self.siddet.value,
            "sicil_no": self.sicil_no,
            "tarih": self.tarih,
            "departman_kodu": self.departman_kodu,
            "aciklama": self.aciklama,
            "dayanak": self.dayanak,
            "olculen": self.olculen,
            "sinir": self.sinir,
            **self.ek,
        }


# Normallestirilmis calisma kaydinin kolonlari
CALISMA_KOLONLARI = [
    "sicil_no", "departman_kodu", "tarih",
    "baslangic", "bitis", "mola_dk", "net_saat", "kaynak",
]


class CalismaKaydi:
    """Plan veya PDKS tablosunu ortak bicime cevirir."""

    @staticmethod
    def plandan(plan: pd.DataFrame) -> pd.DataFrame:
        """Vardiya planindan calisma kayitlari uretir (calisilmayan gunler haric)."""
        c = plan[plan["plan_net_saat"] > 0].copy()
        return pd.DataFrame({
            "sicil_no": c["sicil_no"].astype(str),
            "departman_kodu": c["departman_kodu"].astype(str),
            "tarih": pd.to_datetime(c["tarih"]).dt.date,
            "baslangic": pd.to_datetime(c["plan_baslangic"]),
            "bitis": pd.to_datetime(c["plan_bitis"]),
            "mola_dk": c["plan_mola_dk"].astype(float),
            "net_saat": c["plan_net_saat"].astype(float),
            "kaynak": "plan",
        }).reset_index(drop=True)

    @staticmethod
    def pdksten(pdks: pd.DataFrame) -> pd.DataFrame:
        """PDKS kayitlarindan calisma kayitlari uretir.

        Gercek giris-cikis verisinde mola suresi tutulmaz; bu yuzden
        vardiya suresine gore kanunen yeterli olan en kucuk ara dinlenme
        varsayilir (Is K. m.68). Bu iyimser bir varsayimdir: isveren
        molayi fiilen kullandirmamis olabilir ve o zaman gercek calisma
        suresi buradan yuksektir. PDKS verisi mola tutmadigi icin ara
        dinlenme ihlali gerceklesen uzerinden tespit edilemez; bu kural
        yalnizca plan uzerinde anlamlidir.

        Giris veya cikis kaydi eksik olan satirlar sure hesabina
        katilmaz; onlari uzlastirma modulu ayrica isaretler.
        """
        c = pdks.dropna(subset=["giris_zamani", "cikis_zamani"]).copy()
        giris = pd.to_datetime(c["giris_zamani"])
        cikis = pd.to_datetime(c["cikis_zamani"])
        brut = (cikis - giris).dt.total_seconds() / 3600
        mola = brut.map(MEVZUAT.asgari_mola_dk)
        return pd.DataFrame({
            "sicil_no": c["sicil_no"].astype(str),
            "departman_kodu": c["departman_kodu"].astype(str),
            "tarih": pd.to_datetime(c["tarih"]).dt.date,
            "baslangic": giris,
            "bitis": cikis,
            "mola_dk": mola.astype(float),
            "net_saat": (brut - mola / 60).astype(float),
            "kaynak": "gerceklesen",
        }).reset_index(drop=True)
