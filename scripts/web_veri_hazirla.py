#!/usr/bin/env python3
"""Kural motorunun ciktisini web arayuzu icin JSON'a donusturur.

Arayuz statik calisir: sunucu yoktur, bu dosyayi okur. Boylece demo
baglantisi her zaman aninda acilir ve barindirma maliyeti olmaz.
Gercek yukleme destegi icin ilerde FastAPI katmani eklenecektir.

Kullanim:
    python scripts/web_veri_hazirla.py
    python scripts/web_veri_hazirla.py --detay-ay 3
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "src"))

from vardiyaai.config import DEPARTMANLAR, MEVZUAT            # noqa: E402
from vardiyaai.kurallar import KuralMotoru                    # noqa: E402

SIDDETLER = ["ihlal", "risk", "uyumsuzluk"]


def sayim(df: pd.DataFrame) -> dict[str, int]:
    return {s: int((df.siddet == s).sum()) for s in SIDDETLER}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--veri", type=Path, default=KOK / "data")
    ap.add_argument("--cikti", type=Path, default=KOK / "web/public/veri.json")
    ap.add_argument("--detay-ay", type=int, default=3,
                    help="tabloya kac aylik bulgu detayi konulacak")
    args = ap.parse_args()

    plan = pd.read_csv(args.veri / "plan.csv")
    pdks = pd.read_csv(args.veri / "pdks.csv")
    personel = pd.read_csv(args.veri / "personel.csv")
    doluluk = pd.read_csv(args.veri / "doluluk.csv", parse_dates=["tarih"])

    print("Kural motoru calisiyor...")
    bulgular = KuralMotoru().tam_kontrol(plan, pdks)
    bulgular["tarih"] = pd.to_datetime(bulgular.tarih)
    print(f"  {len(bulgular):,} bulgu")

    ad = dict(zip(personel.sicil_no, personel.ad_soyad))
    dep_ad = {k: d.ad for k, d in DEPARTMANLAR.items()}

    # --- ozet
    ozet = {
        **sayim(bulgular),
        "personel": int(plan.sicil_no.nunique()),
        "vardiya": int((plan.plan_net_saat > 0).sum()),
        "baslangic": str(plan.tarih.min()),
        "bitis": str(plan.tarih.max()),
        "ortalama_doluluk": round(float(doluluk.doluluk_orani.mean()) * 100, 1),
    }

    # --- kural bazinda
    kural = (bulgular.groupby(["kural_kodu", "siddet", "dayanak"])
             .agg(adet=("sicil_no", "size"), kisi=("sicil_no", "nunique"))
             .reset_index().sort_values("adet", ascending=False))
    kurallar = [
        {"kod": r.kural_kodu, "siddet": r.siddet, "dayanak": r.dayanak,
         "adet": int(r.adet), "kisi": int(r.kisi)}
        for r in kural.itertuples(index=False)
    ]

    # --- aylik seri
    aylik = bulgular.copy()
    aylik["ay"] = aylik.tarih.dt.strftime("%Y-%m")
    seri = []
    for ay, grup in aylik.groupby("ay"):
        seri.append({"ay": ay, **sayim(grup)})

    # --- departman
    departmanlar = []
    for kod, grup in bulgular[bulgular.departman_kodu != ""].groupby("departman_kodu"):
        departmanlar.append({
            "kod": kod, "ad": dep_ad.get(kod, kod), **sayim(grup),
            "kisi": int(grup.sicil_no.nunique()),
        })
    departmanlar.sort(key=lambda d: -d["ihlal"])

    # --- personel ozeti ve haftalik saatler
    calisma = plan[plan.plan_net_saat > 0].copy()
    calisma["tarih"] = pd.to_datetime(calisma.tarih)
    iso = calisma.tarih.dt.isocalendar()
    haftalik = (calisma.groupby([calisma.sicil_no, iso.year.values, iso.week.values])
                .agg(saat=("plan_net_saat", "sum"), gun=("tarih", "size"),
                     baslangic=("tarih", "min")).reset_index())
    haftalik.columns = ["sicil_no", "yil", "hafta", "saat", "gun", "baslangic"]

    kisiler = []
    kisi_bulgu = bulgular.groupby("sicil_no")
    for sicil, grup in haftalik.groupby("sicil_no"):
        b = kisi_bulgu.get_group(sicil) if sicil in kisi_bulgu.groups else bulgular.iloc[:0]
        fazla = float((grup.saat - MEVZUAT.haftalik_normal_saat).clip(lower=0).sum())
        kisiler.append({
            "sicil": sicil,
            "ad": ad.get(sicil, sicil),
            "departman": dep_ad.get(sicil.split("-")[0], ""),
            **sayim(b),
            "hafta_sayisi": int(len(grup)),
            "medyan_saat": round(float(grup.saat.median()), 1),
            "max_saat": round(float(grup.saat.max()), 1),
            "fazla_mesai": round(fazla, 1),
            "haftalar": [
                {"t": r.baslangic.strftime("%Y-%m-%d"),
                 "saat": round(float(r.saat), 1), "gun": int(r.gun)}
                for r in grup.sort_values("baslangic").itertuples(index=False)
            ],
        })
    kisiler.sort(key=lambda k: -k["ihlal"])

    # --- bulgu detayi (son N ay)
    sinir = bulgular.tarih.max() - pd.DateOffset(months=args.detay_ay)
    detay = bulgular[bulgular.tarih >= sinir].copy()
    kayitlar = [
        {"tarih": r.tarih.strftime("%Y-%m-%d"), "kod": r.kural_kodu,
         "siddet": r.siddet, "sicil": r.sicil_no, "ad": ad.get(r.sicil_no, r.sicil_no),
         "departman": dep_ad.get(r.departman_kodu, r.departman_kodu),
         "aciklama": r.aciklama, "dayanak": r.dayanak}
        for r in detay.itertuples(index=False)
    ]

    cikti = {
        "ozet": ozet,
        "kurallar": kurallar,
        "aylik": seri,
        "departmanlar": departmanlar,
        "personel": kisiler,
        "bulgular": kayitlar,
        "detay_donemi": {"baslangic": str(sinir.date()),
                         "bitis": str(bulgular.tarih.max().date())},
    }

    args.cikti.parent.mkdir(parents=True, exist_ok=True)
    args.cikti.write_text(json.dumps(cikti, ensure_ascii=False), encoding="utf-8")
    boyut = args.cikti.stat().st_size / 1e6
    print(f"  -> {args.cikti.relative_to(KOK)}  ({boyut:.1f} MB)")
    print(f"     {len(kurallar)} kural, {len(kisiler)} personel, "
          f"{len(kayitlar):,} bulgu detayi ({args.detay_ay} ay)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
