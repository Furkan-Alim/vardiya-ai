"""Ureteç, gercek veriden olculen degerleri yeniden uretiyor mu?

Hedef degerler docs/kalibrasyon.md icindeki olcumlerden gelir ve gercek
bir otelin yaz sezonu kayitlarina aittir. Karsilastirma ayni pencerede
yapilir (haziran-eylul): kis aylarini da katmak yaniltici olur, cunku
gercek veri yalniz sezonu kapsar.

Toleranslar genistir; amac birebir eslesme degil, parametrelerin
yanlislikla gercekten uzaklasmasini yakalamaktir.
"""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from vardiyaai.synth.hotel import personel_kadrosu          # noqa: E402
from vardiyaai.synth.occupancy import doluluk_serisi        # noqa: E402
from vardiyaai.synth.schedule import vardiya_plani          # noqa: E402

YAZ_AYLARI = [6, 7, 8, 9]

# (olcut, gercek deger, kabul edilen sapma)
HEDEFLER = [
    ("net_medyan_saat", 45.0, 1.5),
    ("haftalik_gun", 5.67, 0.4),
    ("alti_gun_hafta_yuzde", 71.0, 10.0),
    ("asim_yuzde", 10.7, 5.0),
    ("off_yuzde", 13.3, 6.0),
]


@pytest.fixture(scope="module")
def olcumler():
    doluluk = doluluk_serisi(dt.date(2025, 1, 1), dt.date(2026, 12, 31))
    plan = vardiya_plani(personel_kadrosu(), doluluk)
    plan["tarih"] = pd.to_datetime(plan.tarih)

    yaz = plan[plan.tarih.dt.month.isin(YAZ_AYLARI)]
    calisma = yaz[yaz.plan_net_saat > 0]
    iso = calisma.tarih.dt.isocalendar()
    hafta = calisma.groupby(
        [calisma.sicil_no, iso.year.values, iso.week.values]
    ).agg(net=("plan_net_saat", "sum"), gun=("tarih", "size"))
    hafta = hafta[hafta.gun >= 3]

    return {
        "net_medyan_saat": hafta.net.median(),
        "haftalik_gun": hafta.gun.mean(),
        "alti_gun_hafta_yuzde": (hafta.gun == 6).mean() * 100,
        "asim_yuzde": (hafta.net > 45).mean() * 100,
        "off_yuzde": (yaz.vardiya_kodu == "OFF").mean() * 100,
    }


@pytest.mark.parametrize("olcut,gercek,tolerans", HEDEFLER)
def test_gercek_veriye_yakin(olcumler, olcut, gercek, tolerans):
    uretilen = olcumler[olcut]
    assert abs(uretilen - gercek) <= tolerans, (
        f"{olcut}: ureteç {uretilen:.2f}, gercek {gercek:.2f}, "
        f"sapma {abs(uretilen - gercek):.2f} > {tolerans}"
    )


def test_gece_vardiyasi_az(olcumler):
    """Gercek veride gece baslangicli vardiya orani %2,9'dur."""
    doluluk = doluluk_serisi(dt.date(2025, 6, 1), dt.date(2025, 9, 30))
    plan = vardiya_plani(personel_kadrosu(), doluluk)
    calisma = plan[plan.plan_net_saat > 0]
    gece = (calisma.vardiya_kodu == "C").mean() * 100
    assert gece < 10, f"gece orani %{gece:.1f}, gercekte %2,9 civari olmali"
