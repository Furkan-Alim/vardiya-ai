"""4857 sayili Is Kanunu kaynakli uyum kurallari.

Her kural ayri bir fonksiyondur ve normallestirilmis calisma tablosunu
alip Bulgu listesi dondurur. Esikler config.MEVZUAT'tan gelir; hicbir
sayi burada sabit yazilmaz.

Kurallar deterministiktir. Yapay zeka kullanilmaz: bir ihlalin var olup
olmadigi hesapla belirlenir, tahminle degil.
"""

from __future__ import annotations

import datetime as dt

import pandas as pd

from ..config import MEVZUAT, MevzuatKurallari
from .temel import Bulgu, Siddet

# Sinira bu oranda yaklasildiginda RISK uretilir
RISK_ESIGI = 0.85


def _iso_hafta(tarih: dt.date) -> tuple[int, int]:
    y, h, _ = tarih.isocalendar()
    return (y, h)


# --------------------------------------------------------- gunluk sure

def gunluk_azami_sure(c: pd.DataFrame, m: MevzuatKurallari = MEVZUAT) -> list[Bulgu]:
    """Is K. m.63: gunluk calisma suresi 11 saati asamaz."""
    bulgular = []
    for r in c[c.net_saat > m.gunluk_azami_saat].itertuples(index=False):
        bulgular.append(Bulgu(
            "GUNLUK_11_SAAT", Siddet.IHLAL, r.sicil_no, r.tarih,
            f"Günlük çalışma {r.net_saat:.1f} saat; yasal sınır {m.gunluk_azami_saat:.0f} saat.",
            "4857 s. İş K. m.63", r.net_saat, m.gunluk_azami_saat, r.departman_kodu,
        ))
    return bulgular


# ------------------------------------------------------- haftalik sure

def haftalik_azami_sure(c: pd.DataFrame, m: MevzuatKurallari = MEVZUAT) -> list[Bulgu]:
    """Is K. m.63: haftalik calisma suresi 45 saati asamaz.

    Asan kisim fazla calismadir ve m.41 uyarinca %50 zamli odenir.
    Sinira yaklasan haftalar RISK olarak isaretlenir; plan asamasinda
    mudahale edilebilmesi icin asil deger buradadir.
    """
    if c.empty:
        return []
    g = c.copy()
    g["hafta"] = g.tarih.map(_iso_hafta)
    toplam = g.groupby(["sicil_no", "hafta"]).agg(
        saat=("net_saat", "sum"),
        son=("tarih", "max"),
        dep=("departman_kodu", "first"),
    ).reset_index()

    sinir = m.haftalik_normal_saat
    bulgular = []
    for r in toplam.itertuples(index=False):
        if r.saat > sinir:
            bulgular.append(Bulgu(
                "HAFTALIK_45_SAAT", Siddet.IHLAL, r.sicil_no, r.son,
                f"{r.hafta[1]}. hafta {r.saat:.1f} saat çalışma; "
                f"{r.saat - sinir:.1f} saat fazla mesai.",
                "4857 s. İş K. m.63 / m.41", r.saat, sinir, r.dep,
                ek={"hafta": f"{r.hafta[0]}-{r.hafta[1]}"},
            ))
        elif r.saat >= sinir * RISK_ESIGI:
            bulgular.append(Bulgu(
                "HAFTALIK_45_SAAT_RISK", Siddet.RISK, r.sicil_no, r.son,
                f"{r.hafta[1]}. hafta {r.saat:.1f} saat çalışma; "
                f"yasal sınıra {sinir - r.saat:.1f} saat kaldı.",
                "4857 s. İş K. m.63", r.saat, sinir, r.dep,
                ek={"hafta": f"{r.hafta[0]}-{r.hafta[1]}"},
            ))
    return bulgular


# --------------------------------------------------- yillik fazla mesai

def yillik_fazla_mesai(c: pd.DataFrame, m: MevzuatKurallari = MEVZUAT) -> list[Bulgu]:
    """Is K. m.41: fazla calisma yilda 270 saati asamaz.

    Sinir isciye ozgudur ve iscinin onayi bulunsa dahi asilamaz.
    Fazla calisma, haftalik 45 saati asan kisimlarin yil icindeki
    toplamidir.
    """
    if c.empty:
        return []
    g = c.copy()
    g["hafta"] = g.tarih.map(_iso_hafta)
    haftalik = g.groupby(["sicil_no", "hafta"]).agg(
        saat=("net_saat", "sum"), son=("tarih", "max"),
        dep=("departman_kodu", "first")).reset_index()
    haftalik["yil"] = haftalik.hafta.map(lambda h: h[0])
    haftalik["fazla"] = (haftalik.saat - m.haftalik_normal_saat).clip(lower=0)

    bulgular = []
    for (sicil, yil), grup in haftalik.groupby(["sicil_no", "yil"]):
        grup = grup.sort_values("son")
        birikim = grup.fazla.cumsum()
        sinir = m.yillik_azami_fazla_mesai_saat
        dep = grup.dep.iloc[0]

        asim = birikim[birikim > sinir]
        if not asim.empty:
            ilk = asim.index[0]
            bulgular.append(Bulgu(
                "YILLIK_270_SAAT", Siddet.IHLAL, sicil, grup.loc[ilk, "son"],
                f"{yil} yılında birikmiş fazla mesai {birikim.loc[ilk]:.0f} saat; "
                f"yıllık {sinir:.0f} saatlik sınır aşıldı.",
                "4857 s. İş K. m.41", float(birikim.loc[ilk]), sinir, dep,
                ek={"yil": yil},
            ))
            continue

        toplam = float(birikim.iloc[-1]) if len(birikim) else 0.0
        if toplam >= sinir * RISK_ESIGI:
            bulgular.append(Bulgu(
                "YILLIK_270_SAAT_RISK", Siddet.RISK, sicil, grup.son.iloc[-1],
                f"{yil} yılında birikmiş fazla mesai {toplam:.0f} saat; "
                f"yıllık sınıra {sinir - toplam:.0f} saat kaldı.",
                "4857 s. İş K. m.41", toplam, sinir, dep, ek={"yil": yil},
            ))
    return bulgular


# ------------------------------------------------------ gece calismasi

def gece_calismasi(c: pd.DataFrame, m: MevzuatKurallari = MEVZUAT) -> list[Bulgu]:
    """Is K. m.69: gece donemine denk gelen calisma 7,5 saati asamaz."""
    if c.empty:
        return []
    bas = pd.to_datetime(c.baslangic)
    gece = (bas.dt.hour >= m.gece_baslangic_saat) | (bas.dt.hour < m.gece_bitis_saat)
    aday = c[gece & (c.net_saat > m.gece_azami_saat)]
    return [
        Bulgu(
            "GECE_7_5_SAAT", Siddet.IHLAL, r.sicil_no, r.tarih,
            f"Gece çalışması {r.net_saat:.1f} saat; yasal sınır {m.gece_azami_saat} saat.",
            "4857 s. İş K. m.69", r.net_saat, m.gece_azami_saat, r.departman_kodu,
        )
        for r in aday.itertuples(index=False)
    ]


# -------------------------------------------------------- ara dinlenme

def ara_dinlenme(c: pd.DataFrame, m: MevzuatKurallari = MEVZUAT) -> list[Bulgu]:
    """Is K. m.68: vardiya suresine gore asgari ara dinlenme verilmelidir.

    Karsilastirma vardiya suresi (calisma + mola) uzerinden yapilir;
    bkz. MevzuatKurallari.asgari_mola_dk.
    """
    bulgular = []
    for r in c.itertuples(index=False):
        vardiya_suresi = r.net_saat + r.mola_dk / 60
        asgari = m.asgari_mola_dk(vardiya_suresi)
        if r.mola_dk < asgari:
            bulgular.append(Bulgu(
                "ARA_DINLENME", Siddet.IHLAL, r.sicil_no, r.tarih,
                f"{r.net_saat:.1f} saatlik çalışma için en az {asgari} dk mola gerekir; "
                f"planlanan {r.mola_dk:.0f} dk.",
                "4857 s. İş K. m.68", r.mola_dk, float(asgari), r.departman_kodu,
            ))
    return bulgular


# --------------------------------------------- vardiyalar arasi dinlenme

def vardiyalar_arasi_dinlenme(
    c: pd.DataFrame, m: MevzuatKurallari = MEVZUAT
) -> list[Bulgu]:
    """Postalar Yonetmeligi m.7: iki vardiya arasinda en az 11 saat dinlenme."""
    if c.empty:
        return []
    g = c.sort_values(["sicil_no", "baslangic"]).copy()
    g["onceki_bitis"] = g.groupby("sicil_no").bitis.shift()
    g["onceki_tarih"] = g.groupby("sicil_no").tarih.shift()
    g["bosluk"] = (g.baslangic - g.onceki_bitis).dt.total_seconds() / 3600

    sinir = m.vardiyalar_arasi_asgari_dinlenme_saat
    aday = g[g.bosluk.notna() & (g.bosluk >= 0) & (g.bosluk < sinir)]
    return [
        Bulgu(
            "VARDIYA_ARASI_11_SAAT", Siddet.IHLAL, r.sicil_no, r.tarih,
            f"Önceki vardiyadan sonra yalnızca {r.bosluk:.1f} saat dinlenme; "
            f"en az {sinir:.0f} saat olmalı.",
            "Postalar Yönetmeliği m.7", r.bosluk, sinir, r.departman_kodu,
            ek={"onceki_vardiya": str(r.onceki_tarih)},
        )
        for r in aday.itertuples(index=False)
    ]


# --------------------------------------------------------- hafta tatili

def hafta_tatili(c: pd.DataFrame, m: MevzuatKurallari = MEVZUAT) -> list[Bulgu]:
    """Is K. m.46: yedi gunluk donemde en az 24 saat kesintisiz tatil.

    Pratikte: yedi gun ust uste calisilmissa hafta tatili kullandirilmamis
    demektir. Alti gune ulasildiginda RISK uretilir, cunku yedinci gunun
    plani henuz degistirilebilir.
    """
    if c.empty:
        return []
    bulgular = []
    for sicil, grup in c.groupby("sicil_no"):
        gunler = sorted(set(grup.tarih))
        dep = grup.departman_kodu.iloc[0]
        seri = 1
        for i in range(1, len(gunler)):
            if (gunler[i] - gunler[i - 1]).days == 1:
                seri += 1
            else:
                seri = 1
            if seri == 7:
                bulgular.append(Bulgu(
                    "HAFTA_TATILI", Siddet.IHLAL, sicil, gunler[i],
                    "Yedi gün üst üste çalışma; hafta tatili kullandırılmamış.",
                    "4857 s. İş K. m.46", 7.0, 6.0, dep,
                ))
            elif seri == 6:
                bulgular.append(Bulgu(
                    "HAFTA_TATILI_RISK", Siddet.RISK, sicil, gunler[i],
                    "Altı gün üst üste çalışma; yarın da çalışılırsa "
                    "hafta tatili ihlali oluşur.",
                    "4857 s. İş K. m.46", 6.0, 6.0, dep,
                ))
    return bulgular


KURALLAR = [
    gunluk_azami_sure,
    haftalik_azami_sure,
    yillik_fazla_mesai,
    gece_calismasi,
    ara_dinlenme,
    vardiyalar_arasi_dinlenme,
    hafta_tatili,
]
