"""Plan ile gerceklesen giris-cikis kayitlarinin uzlastirilmasi.

Mevzuat kurallari tek bir tabloya bakar. Bu modul farkli bir soruyu
cevaplar: plan ile gerceklesen ortusuyor mu? Bir otelde plan Excel'de,
giris-cikislar PDKS cihazinda, izinler bambaska bir yerde tutuldugu
icin bu esleme bugun elle yapilir ve ay sonunu bulur.

Uretilen bulgular mevzuat ihlali olmayabilir; incelenmesi gereken
farklardir.
"""

from __future__ import annotations

import pandas as pd

from ..config import ISLETME, IsletmeAyarlari
from .temel import Bulgu, Siddet


def uzlastir(
    plan: pd.DataFrame,
    pdks: pd.DataFrame,
    ayarlar: IsletmeAyarlari = ISLETME,
) -> list[Bulgu]:
    """Plan ve PDKS tablolarini karsilastirip farklari isaretler.

    Beklenen kolonlar:
        plan: tarih, sicil_no, departman_kodu, vardiya_kodu,
              plan_baslangic, plan_bitis
        pdks: tarih, sicil_no, departman_kodu, giris_zamani, cikis_zamani
    """
    p = plan.copy()
    p["tarih"] = pd.to_datetime(p["tarih"]).dt.date
    p["sicil_no"] = p["sicil_no"].astype(str)
    p["plan_baslangic"] = pd.to_datetime(p["plan_baslangic"])
    p["plan_bitis"] = pd.to_datetime(p["plan_bitis"])

    k = pdks.copy()
    k["tarih"] = pd.to_datetime(k["tarih"]).dt.date
    k["sicil_no"] = k["sicil_no"].astype(str)
    k["giris_zamani"] = pd.to_datetime(k["giris_zamani"])
    k["cikis_zamani"] = pd.to_datetime(k["cikis_zamani"])

    birlesik = p.merge(
        k[["tarih", "sicil_no", "giris_zamani", "cikis_zamani"]],
        on=["tarih", "sicil_no"], how="outer", indicator=True,
    )

    bulgular: list[Bulgu] = []
    tol_giris = ayarlar.erken_giris_tolerans_dk
    tol_cikis = ayarlar.gec_cikis_tolerans_dk

    for r in birlesik.itertuples(index=False):
        dep = r.departman_kodu if isinstance(r.departman_kodu, str) else ""
        planli = pd.notna(r.plan_baslangic)
        girdi = pd.notna(r.giris_zamani)
        cikti = pd.notna(r.cikis_zamani)
        calisma_plani = planli and r.vardiya_kodu not in ("OFF", "IZ", "RT")

        # 1) Planlanmis ama hic kayit yok
        if calisma_plani and not girdi and not cikti:
            bulgular.append(Bulgu(
                "DEVAMSIZLIK", Siddet.UYUMSUZLUK, r.sicil_no, r.tarih,
                f"{r.vardiya_kodu} vardiyasi planlanmis, giris-cikis kaydi yok.",
                departman_kodu=dep,
            ))
            continue

        # 2) Plan yok ama calisilmis
        if (not planli or not calisma_plani) and (girdi or cikti):
            neden = ("izinli gunde" if planli and r.vardiya_kodu == "IZ"
                     else "hafta tatilinde" if planli and r.vardiya_kodu == "OFF"
                     else "planda olmadigi halde")
            bulgular.append(Bulgu(
                "PLANSIZ_CALISMA", Siddet.UYUMSUZLUK, r.sicil_no, r.tarih,
                f"Personel {neden} calismis gorunuyor.",
                departman_kodu=dep,
            ))
            continue

        if not calisma_plani:
            continue

        # 3) Eksik kayitlar
        if girdi and not cikti:
            bulgular.append(Bulgu(
                "EKSIK_CIKIS_KAYDI", Siddet.UYUMSUZLUK, r.sicil_no, r.tarih,
                "Giris kaydi var, cikis kaydi yok; calisma suresi hesaplanamiyor.",
                departman_kodu=dep,
            ))
            continue
        if cikti and not girdi:
            bulgular.append(Bulgu(
                "EKSIK_GIRIS_KAYDI", Siddet.UYUMSUZLUK, r.sicil_no, r.tarih,
                "Cikis kaydi var, giris kaydi yok; calisma suresi hesaplanamiyor.",
                departman_kodu=dep,
            ))
            continue

        # 4) Saat farklari
        giris_fark = (r.giris_zamani - r.plan_baslangic).total_seconds() / 60
        cikis_fark = (r.cikis_zamani - r.plan_bitis).total_seconds() / 60

        if cikis_fark > tol_cikis:
            bulgular.append(Bulgu(
                "GEC_CIKIS", Siddet.UYUMSUZLUK, r.sicil_no, r.tarih,
                f"Planlanan cikistan {cikis_fark:.0f} dk sonra cikilmis; "
                f"{tol_cikis} dk toleransi asiyor, fazla mesai sayilir.",
                olculen=cikis_fark, sinir=float(tol_cikis), departman_kodu=dep,
            ))
        if giris_fark < -tol_giris:
            bulgular.append(Bulgu(
                "ERKEN_GIRIS", Siddet.UYUMSUZLUK, r.sicil_no, r.tarih,
                f"Planlanan baslangictan {-giris_fark:.0f} dk once girilmis; "
                f"{tol_giris} dk toleransi asiyor, fazla mesai sayilir.",
                olculen=-giris_fark, sinir=float(tol_giris), departman_kodu=dep,
            ))

    return bulgular
