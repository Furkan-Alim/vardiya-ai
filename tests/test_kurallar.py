"""Kural motoru birim testleri.

Her kural elle kurulmus, sinirin hemen altinda ve hemen ustunde kalan
vakalarla sinanir. Sentetik veri uzerinde "makul sayida bulgu cikti"
demek yeterli degildir: kuralin tam olarak nerede tetiklendigi
bilinmelidir.
"""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from vardiyaai.config import MEVZUAT                              # noqa: E402
from vardiyaai.kurallar import mevzuat as K                       # noqa: E402
from vardiyaai.kurallar.temel import Siddet                       # noqa: E402
from vardiyaai.kurallar.uzlastirma import uzlastir                # noqa: E402

G = dt.date(2026, 6, 1)        # pazartesi


def kayit(gun_ofseti=0, bas="08:00", sure=8.0, mola=30, sicil="T-1"):
    """Tek satirlik normallestirilmis calisma kaydi."""
    tarih = G + dt.timedelta(days=gun_ofseti)
    saat, dakika = (int(x) for x in bas.split(":"))
    baslangic = dt.datetime.combine(tarih, dt.time(saat, dakika))
    return {
        "sicil_no": sicil, "departman_kodu": "TEST", "tarih": tarih,
        "baslangic": baslangic,
        "bitis": baslangic + dt.timedelta(hours=sure),
        "mola_dk": float(mola), "net_saat": sure - mola / 60, "kaynak": "test",
    }


def tablo(*kayitlar):
    return pd.DataFrame(list(kayitlar))


def kodlar(bulgular):
    return {b.kural_kodu for b in bulgular}


# ------------------------------------------------------- m.68 ara dinlenme

@pytest.mark.parametrize("vardiya_suresi,beklenen_mola", [
    (4.0, 15), (4.5, 30), (7.5, 30), (8.0, 30), (8.2, 60), (9.0, 60), (12.0, 60),
])
def test_asgari_mola_dairesellik_cozuluyor(vardiya_suresi, beklenen_mola):
    """Mola, kendisi dusuldukten sonraki calisma icin yeterli olmali."""
    mola = MEVZUAT.asgari_mola_dk(vardiya_suresi)
    assert mola == beklenen_mola
    kalan = vardiya_suresi - mola / 60
    assert mola >= MEVZUAT.asgari_ara_dinlenme_dk(kalan)


def test_ara_dinlenme_yetersiz_mola_yakalanir():
    b = K.ara_dinlenme(tablo(kayit(sure=9.0, mola=30)))
    assert kodlar(b) == {"ARA_DINLENME"}
    assert b[0].siddet is Siddet.IHLAL


def test_ara_dinlenme_yeterli_mola_temiz():
    assert K.ara_dinlenme(tablo(kayit(sure=8.0, mola=30))) == []
    assert K.ara_dinlenme(tablo(kayit(sure=9.0, mola=60))) == []


def test_ara_dinlenme_fazla_mola_ihlal_degil():
    assert K.ara_dinlenme(tablo(kayit(sure=8.0, mola=90))) == []


# --------------------------------------------------------- m.63 gunluk 11

def test_gunluk_sinir_altinda_temiz():
    # 12 saat vardiya, 60 dk mola -> 11,0 saat calisma: tam sinirda, ihlal yok
    assert K.gunluk_azami_sure(tablo(kayit(sure=12.0, mola=60))) == []


def test_gunluk_sinir_ustunde_ihlal():
    b = K.gunluk_azami_sure(tablo(kayit(sure=12.5, mola=60)))
    assert kodlar(b) == {"GUNLUK_11_SAAT"}
    assert b[0].olculen > MEVZUAT.gunluk_azami_saat


# -------------------------------------------------------- m.63 haftalik 45

def test_haftalik_tam_sinirda_ihlal_yok():
    # 6 x 8 saat vardiya = 6 x 7,5 saat calisma = 45,0 saat
    hafta = tablo(*[kayit(i) for i in range(6)])
    b = K.haftalik_azami_sure(hafta)
    assert "HAFTALIK_45_SAAT" not in kodlar(b)


def test_haftalik_asim_ihlal():
    hafta = tablo(*[kayit(i) for i in range(7)])     # 52,5 saat
    b = [x for x in K.haftalik_azami_sure(hafta) if x.siddet is Siddet.IHLAL]
    assert len(b) == 1
    assert b[0].olculen == pytest.approx(52.5)


def test_haftalik_risk_sinira_yaklasinca():
    hafta = tablo(*[kayit(i) for i in range(6)])     # 45,0 -> risk esiginin ustu
    b = [x for x in K.haftalik_azami_sure(hafta) if x.siddet is Siddet.RISK]
    assert len(b) == 1


def test_haftalik_az_calisma_temiz():
    assert K.haftalik_azami_sure(tablo(*[kayit(i) for i in range(3)])) == []


# ----------------------------------------------------- m.41 yillik 270 saat

OCAK = dt.date(2026, 1, 5)       # yilin ilk pazartesi


def yil_ici_kayit(gun_ofseti):
    """Tek bir takvim yili icinde kalan kayit (yillik sinir testi icin)."""
    k = kayit(gun_ofseti)
    tarih = OCAK + dt.timedelta(days=gun_ofseti)
    baslangic = dt.datetime.combine(tarih, dt.time(8, 0))
    k.update(tarih=tarih, baslangic=baslangic,
             bitis=baslangic + dt.timedelta(hours=8))
    return k


def test_yillik_fazla_mesai_asimi():
    """40 hafta x 7 gun = haftada 7,5 saat fazla -> 300 saat > 270."""
    kayitlar = [yil_ici_kayit(h * 7 + g) for h in range(40) for g in range(7)]
    b = [x for x in K.yillik_fazla_mesai(tablo(*kayitlar))
         if x.kural_kodu == "YILLIK_270_SAAT"]
    assert len(b) == 1
    assert b[0].olculen > MEVZUAT.yillik_azami_fazla_mesai_saat


def test_yillik_fazla_mesai_yil_basinda_sifirlanir():
    """Sinir yil bazindadir: yil sinirini asan birikim bolunur.

    Is K. m.41 fazla calismayi "bir yilda 270 saat" ile sinirlar, yani
    sayac her yil basinda sifirlanir. Yil sonunda 260, yil basinda 260
    saat fazla calisan bir isci iki yilin hicbirinde siniri asmaz.
    Bu bilincli bir tasarim karari olup burada kayit altina alinmistir.
    """
    kayitlar = [yil_ici_kayit(h * 7 + g) for h in range(40) for g in range(7)]
    # Ayni hacmi yil ortasindan baslatirsak iki yila bolunur
    kaydirilmis = []
    for k in kayitlar:
        yeni_tarih = k["tarih"] + dt.timedelta(days=150)
        bas = dt.datetime.combine(yeni_tarih, dt.time(8, 0))
        kaydirilmis.append({**k, "tarih": yeni_tarih, "baslangic": bas,
                            "bitis": bas + dt.timedelta(hours=8)})
    b = [x for x in K.yillik_fazla_mesai(tablo(*kaydirilmis))
         if x.kural_kodu == "YILLIK_270_SAAT"]
    assert b == []


def test_yillik_fazla_mesai_az_birikimde_temiz():
    kayitlar = [kayit(h * 7 + g) for h in range(4) for g in range(7)]  # 30 saat
    assert K.yillik_fazla_mesai(tablo(*kayitlar)) == []


# ---------------------------------------------------------- m.69 gece 7,5

def test_gece_vardiyasi_sinirda_temiz():
    assert K.gece_calismasi(tablo(kayit(bas="00:00", sure=8.0, mola=30))) == []


def test_gece_vardiyasi_asim():
    b = K.gece_calismasi(tablo(kayit(bas="00:00", sure=9.0, mola=60)))
    assert kodlar(b) == {"GECE_7_5_SAAT"}


def test_gunduz_vardiyasi_gece_kuralina_girmez():
    assert K.gece_calismasi(tablo(kayit(bas="09:00", sure=9.0, mola=60))) == []


# ------------------------------------------- Postalar Yon. m.7 / 11 saat ara

def test_vardiyalar_arasi_yetersiz_dinlenme():
    # 16:00-00:00, ardindan ayni sabah 08:00: 8 saat ara
    b = K.vardiyalar_arasi_dinlenme(tablo(
        kayit(0, bas="16:00"), kayit(1, bas="08:00")))
    assert kodlar(b) == {"VARDIYA_ARASI_11_SAAT"}
    assert b[0].olculen == pytest.approx(8.0)


def test_vardiyalar_arasi_yeterli_dinlenme():
    # 08:00-16:00, ertesi gun 08:00: 16 saat ara
    assert K.vardiyalar_arasi_dinlenme(tablo(
        kayit(0, bas="08:00"), kayit(1, bas="08:00"))) == []


# ---------------------------------------------------------- m.46 hafta tatili

def test_alti_gun_risk_yedi_gun_ihlal():
    alti = K.hafta_tatili(tablo(*[kayit(i) for i in range(6)]))
    assert kodlar(alti) == {"HAFTA_TATILI_RISK"}

    yedi = K.hafta_tatili(tablo(*[kayit(i) for i in range(7)]))
    assert "HAFTA_TATILI" in kodlar(yedi)


def test_hafta_tatili_kesinti_sayaci_sifirlar():
    # 5 gun calis, 1 gun tatil, 5 gun calis: ihlal yok
    gunler = [0, 1, 2, 3, 4, 6, 7, 8, 9, 10]
    b = K.hafta_tatili(tablo(*[kayit(i) for i in gunler]))
    assert b == []


def test_hafta_tatili_hafta_siniri_asan_seriyi_yakalar():
    """Yedi gunluk seri iki takvim haftasina yayilsa da ihlaldir (m.46)."""
    # Carsamba'dan baslayan 7 gunluk seri
    b = K.hafta_tatili(tablo(*[kayit(i) for i in range(2, 9)]))
    assert "HAFTA_TATILI" in kodlar(b)


# ------------------------------------------------------------- uzlastirma

def _plan_satiri(vardiya="A", bas="08:00", sure=8):
    b = dt.datetime.combine(G, dt.time(*(int(x) for x in bas.split(":"))))
    return {"tarih": G, "sicil_no": "T-1", "departman_kodu": "TEST",
            "vardiya_kodu": vardiya, "plan_baslangic": b,
            "plan_bitis": b + dt.timedelta(hours=sure)}


def _pdks_satiri(giris="08:00", cikis="16:00"):
    def ts(x):
        return dt.datetime.combine(G, dt.time(*(int(v) for v in x.split(":"))))
    return {"tarih": G, "sicil_no": "T-1", "departman_kodu": "TEST",
            "giris_zamani": ts(giris) if giris else pd.NaT,
            "cikis_zamani": ts(cikis) if cikis else pd.NaT}


def test_uzlastirma_devamsizlik():
    b = uzlastir(pd.DataFrame([_plan_satiri()]),
                 pd.DataFrame(columns=list(_pdks_satiri())))
    assert kodlar(b) == {"DEVAMSIZLIK"}


def test_uzlastirma_izinli_gunde_calisma():
    b = uzlastir(pd.DataFrame([_plan_satiri(vardiya="IZ")]),
                 pd.DataFrame([_pdks_satiri()]))
    assert kodlar(b) == {"PLANSIZ_CALISMA"}


def test_uzlastirma_eksik_cikis():
    b = uzlastir(pd.DataFrame([_plan_satiri()]),
                 pd.DataFrame([_pdks_satiri(cikis=None)]))
    assert kodlar(b) == {"EKSIK_CIKIS_KAYDI"}


def test_uzlastirma_gec_cikis_tolerans():
    temiz = uzlastir(pd.DataFrame([_plan_satiri()]),
                     pd.DataFrame([_pdks_satiri(cikis="16:30")]))
    assert temiz == []                      # 30 dk, tolerans icinde
    b = uzlastir(pd.DataFrame([_plan_satiri()]),
                 pd.DataFrame([_pdks_satiri(cikis="18:00")]))
    assert kodlar(b) == {"GEC_CIKIS"}       # 120 dk, tolerans disi


def test_uzlastirma_tam_ortusme_temiz():
    assert uzlastir(pd.DataFrame([_plan_satiri()]),
                    pd.DataFrame([_pdks_satiri()])) == []
