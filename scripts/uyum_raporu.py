#!/usr/bin/env python3
"""Plan ve PDKS verisini mevzuata gore denetler, rapor yazar.

Kullanim:
    python scripts/uyum_raporu.py
    python scripts/uyum_raporu.py --sadece-plan
    python scripts/uyum_raporu.py --veri data/ --cikti data/bulgular.csv
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "src"))

from vardiyaai.kurallar import KuralMotoru                    # noqa: E402
from vardiyaai.kurallar.motor import ozet                     # noqa: E402

BASLIK = {
    "ihlal": "MEVZUAT IHLALI",
    "risk": "RISK (henuz ihlal degil, onlenebilir)",
    "uyumsuzluk": "PLAN-KAYIT UYUMSUZLUGU",
}


def main() -> int:
    ap = argparse.ArgumentParser(description="VardiyaAI uyum denetimi")
    ap.add_argument("--veri", type=Path, default=KOK / "data")
    ap.add_argument("--cikti", type=Path, default=None)
    ap.add_argument("--sadece-plan", action="store_true",
                    help="gerceklesen kayitlari dikkate alma")
    args = ap.parse_args()

    plan_yolu = args.veri / "plan.csv"
    if not plan_yolu.exists():
        print(f"Plan dosyasi yok: {plan_yolu}\n"
              f"Once 'python scripts/generate_data.py' calistirin.")
        return 1

    plan = pd.read_csv(plan_yolu)
    motor = KuralMotoru()

    if args.sadece_plan:
        bulgular = motor.plani_kontrol_et(plan)
        print("Denetim kapsami: yalnizca planlanan vardiyalar")
    else:
        pdks = pd.read_csv(args.veri / "pdks.csv")
        bulgular = motor.tam_kontrol(plan, pdks)
        print("Denetim kapsami: plan + gerceklesen + uzlastirma")

    donem = f"{plan.tarih.min()} - {plan.tarih.max()}"
    kisi = plan.sicil_no.nunique()
    print(f"Donem: {donem}   Personel: {kisi}\n")

    if bulgular.empty:
        print("Hicbir bulgu yok.")
        return 0

    for siddet in ("ihlal", "risk", "uyumsuzluk"):
        alt = bulgular[bulgular.siddet == siddet]
        if alt.empty:
            continue
        print(f"== {BASLIK[siddet]}:  {len(alt):,} bulgu, "
              f"{alt.sicil_no.nunique()} personel")
        sayim = (alt.groupby(["kural_kodu", "dayanak"])
                 .agg(adet=("sicil_no", "size"), kisi=("sicil_no", "nunique"))
                 .reset_index().sort_values("adet", ascending=False))
        for r in sayim.itertuples(index=False):
            dayanak = f"  [{r.dayanak}]" if r.dayanak else ""
            print(f"   {r.kural_kodu:24} {r.adet:7,} kayit  "
                  f"{r.kisi:4} kisi{dayanak}")
        print()

    if not args.sadece_plan:
        plan_ihlal = (bulgular[(bulgular.kaynak == "plan")
                               & (bulgular.siddet == "ihlal")])
        ger_ihlal = (bulgular[(bulgular.kaynak == "gerceklesen")
                              & (bulgular.siddet == "ihlal")])
        print(f"Planda {len(plan_ihlal):,} ihlal, gerceklesende "
              f"{len(ger_ihlal):,} ihlal.")
        if len(plan_ihlal):
            print(f"Gerceklesen, plandan {len(ger_ihlal)/len(plan_ihlal):.1f} "
                  f"kat daha fazla ihlal iceriyor.\n")

    en_cok = (bulgular[bulgular.siddet == "ihlal"]
              .groupby("sicil_no").size().sort_values(ascending=False).head(5))
    if not en_cok.empty:
        print("En cok ihlal kaydi olan personel:")
        for sicil, adet in en_cok.items():
            print(f"   {sicil:12} {adet:4} ihlal")
        print()

    if args.cikti:
        bulgular.to_csv(args.cikti, index=False, encoding="utf-8")
        print(f"Butun bulgular yazildi: {args.cikti.relative_to(KOK)} "
              f"({len(bulgular):,} satir)")
    else:
        print(f"Toplam {len(bulgular):,} bulgu. "
              f"Tamamini dosyaya yazmak icin --cikti kullanin.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
