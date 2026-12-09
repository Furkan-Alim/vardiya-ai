#!/usr/bin/env python3
"""Sentetik otel verisi uretir.

Kullanim:
    python scripts/generate_data.py
    python scripts/generate_data.py --baslangic 2024-01-01 --bitis 2026-12-31
    python scripts/generate_data.py --tohum 99 --cikti data/

Uretilen dosyalar (data/ altinda):
    personel.csv    kadro listesi
    doluluk.csv     gunluk doluluk ve misafir sayisi
    plan.csv        planlanan vardiyalar
    pdks.csv        gerceklesen giris-cikis kayitlari
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

import numpy as np

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "src"))

from vardiyaai.synth.hotel import personel_kadrosu          # noqa: E402
from vardiyaai.synth.occupancy import doluluk_serisi        # noqa: E402
from vardiyaai.synth.pdks import pdks_kayitlari             # noqa: E402
from vardiyaai.synth.schedule import vardiya_plani          # noqa: E402


def tarih(metin: str) -> dt.date:
    return dt.datetime.strptime(metin, "%Y-%m-%d").date()


def main() -> int:
    ap = argparse.ArgumentParser(description="VardiyaAI sentetik veri ureteci")
    ap.add_argument("--baslangic", type=tarih, default=dt.date(2025, 1, 1))
    ap.add_argument("--bitis", type=tarih, default=dt.date(2026, 12, 31))
    ap.add_argument("--tohum", type=int, default=42,
                    help="rastgelelik tohumu; ayni tohum ayni veriyi uretir")
    ap.add_argument("--cikti", type=Path, default=KOK / "data")
    args = ap.parse_args()

    if args.bitis <= args.baslangic:
        ap.error("bitis tarihi baslangictan sonra olmali")

    args.cikti.mkdir(parents=True, exist_ok=True)
    tohum = np.random.SeedSequence(args.tohum).spawn(4)
    rngler = [np.random.default_rng(t) for t in tohum]

    print(f"Donem: {args.baslangic} - {args.bitis}  (tohum {args.tohum})")

    doluluk = doluluk_serisi(args.baslangic, args.bitis, rng=rngler[0])
    print(f"  doluluk   {len(doluluk):>7,} gun"
          f"   ortalama %{doluluk.doluluk_orani.mean() * 100:.1f}")

    personel = personel_kadrosu(rng=rngler[1],
                                referans_yil=args.baslangic.year)
    sezonluk = (personel.sozlesme_turu == "sezonluk").sum()
    print(f"  personel  {len(personel):>7,} kisi"
          f"   ({len(personel) - sezonluk} cekirdek + {sezonluk} sezonluk)")

    plan = vardiya_plani(personel, doluluk, rng=rngler[2])
    calisma = int((plan.plan_net_saat > 0).sum())
    print(f"  plan      {len(plan):>7,} satir  ({calisma:,} calisma vardiyasi)")

    pdks = pdks_kayitlari(plan, doluluk, rng=rngler[3])
    sapmali = int((pdks.sapma_turu != "").sum())
    print(f"  pdks      {len(pdks):>7,} kayit  ({sapmali:,} sapmali)")

    for ad, df in [("personel", personel), ("doluluk", doluluk),
                   ("plan", plan), ("pdks", pdks)]:
        yol = args.cikti / f"{ad}.csv"
        df.to_csv(yol, index=False, encoding="utf-8")
        print(f"  -> {yol.relative_to(KOK)}  ({yol.stat().st_size / 1e6:.1f} MB)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
