"""Sentetik veri ureteci icin temel dogrulamalar."""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from vardiyaai.config import MEVZUAT, VARDIYA_TIPLERI          # noqa: E402
from vardiyaai.synth.hotel import aktif_mi, personel_kadrosu    # noqa: E402
from vardiyaai.synth.occupancy import doluluk_serisi            # noqa: E402
from vardiyaai.synth.pdks import pdks_kayitlari                 # noqa: E402
from vardiyaai.synth.schedule import vardiya_plani              # noqa: E402

BAS, BIT = dt.date(2025, 1, 1), dt.date(2025, 6, 30)


@pytest.fixture(scope="module")
def veri():
    doluluk = doluluk_serisi(BAS, BIT)
    personel = personel_kadrosu()
    plan = vardiya_plani(personel, doluluk)
    pdks = pdks_kayitlari(plan, doluluk)
    return doluluk, personel, plan, pdks


# ------------------------------------------------------------- mevzuat

def test_ara_dinlenme_kademeleri():
    assert MEVZUAT.asgari_ara_dinlenme_dk(3.0) == 15
    assert MEVZUAT.asgari_ara_dinlenme_dk(6.0) == 30
    assert MEVZUAT.asgari_ara_dinlenme_dk(8.0) == 60


def test_vardiya_molalari_kanuna_uygun():
    """Tanimli her vardiyanin molasi kanuni asgarinin altinda olmamali."""
    for kod, v in VARDIYA_TIPLERI.items():
        if not v.calisma_mi:
            continue
        assert v.mola_dk >= MEVZUAT.asgari_ara_dinlenme_dk(v.net_saat), kod


def test_vardiya_net_saati_gunluk_siniri_asmiyor():
    for kod, v in VARDIYA_TIPLERI.items():
        if v.calisma_mi:
            assert v.net_saat <= MEVZUAT.gunluk_azami_saat, kod


# -------------------------------------------------------------- doluluk

def test_doluluk_sezonsal(veri):
    doluluk, *_ = veri
    aylik = doluluk.groupby("ay")["doluluk_orani"].mean()
    assert aylik[6] > aylik[1], "haziran ocaktan yuksek olmali"
    assert doluluk["doluluk_orani"].between(0, 1).all()
    assert (doluluk["misafir_sayisi"] >= 0).all()


# ------------------------------------------------------------- personel

def test_sezonluk_personel_kis_aylarinda_aktif_degil(veri):
    _, personel, *_ = veri
    sezonluk = personel[personel.sozlesme_turu == "sezonluk"].iloc[0]
    assert not aktif_mi(sezonluk, dt.date(2026, 1, 15))
    assert aktif_mi(sezonluk, dt.date(2026, 7, 15))


# ----------------------------------------------------------------- plan

def test_plan_her_personele_her_gun_tek_satir(veri):
    _, _, plan, _ = veri
    assert not plan.duplicated(["tarih", "sicil_no"]).any()


def test_plan_sezon_disi_personel_icermiyor(veri):
    _, personel, plan, _ = veri
    kayit = {p["sicil_no"]: p for _, p in personel.iterrows()}
    ornek = plan.sample(300, random_state=0)
    for satir in ornek.itertuples(index=False):
        assert aktif_mi(kayit[satir.sicil_no], satir.tarih)


def test_plan_ihlal_iceriyor(veri):
    """Ureteç kasten kusurlu: kural motorunun bulacagi ihlaller olmali."""
    _, _, plan, _ = veri
    calisma = plan[plan.plan_net_saat > 0].copy()
    iso = calisma.tarih.map(lambda t: t.isocalendar()[:2])
    haftalik = calisma.assign(h=iso).groupby(["sicil_no", "h"])["plan_net_saat"].sum()
    assert (haftalik > MEVZUAT.haftalik_normal_saat).any(), \
        "45 saati asan hafta uretilmedi"


# ----------------------------------------------------------------- pdks

def test_pdks_eksik_kayit_iceriyor(veri):
    *_, pdks = veri
    assert pdks.giris_zamani.isna().any()
    assert pdks.cikis_zamani.isna().any()


def test_pdks_cikis_giristen_sonra(veri):
    *_, pdks = veri
    tam = pdks.dropna(subset=["giris_zamani", "cikis_zamani"])
    assert (tam.cikis_zamani > tam.giris_zamani).all()


def test_pdks_plandan_az_cunku_devamsizlik_var(veri):
    _, _, plan, pdks = veri
    calisma = int((plan.plan_net_saat > 0).sum())
    planli = int((pdks.sapma_turu.isin(["", "cikis_kaydi_yok", "giris_kaydi_yok"])).sum())
    assert planli < calisma
