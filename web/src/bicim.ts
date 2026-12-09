import type { Siddet } from "./tipler";

export const sayi = (n: number) => n.toLocaleString("tr-TR");

export const saat = (n: number) =>
  n.toLocaleString("tr-TR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });

export const tarih = (iso: string) =>
  new Date(iso + "T00:00:00").toLocaleDateString("tr-TR",
    { day: "numeric", month: "short", year: "numeric" });

export const ay = (iso: string) => {
  const [y, a] = iso.split("-");
  const adlar = ["Oca", "Şub", "Mar", "Nis", "May", "Haz",
                 "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"];
  return `${adlar[Number(a) - 1]} ${y.slice(2)}`;
};

export const SIDDET_ADI: Record<Siddet, string> = {
  ihlal: "İhlal",
  risk: "Risk",
  uyumsuzluk: "Uyumsuzluk",
};

export const SIDDET_RENGI: Record<Siddet, string> = {
  ihlal: "var(--ihlal)",
  risk: "var(--risk)",
  uyumsuzluk: "var(--uyumsuzluk)",
};

/** Kural kodlarinin okunabilir karsiliklari. */
export const KURAL_ADI: Record<string, string> = {
  HAFTALIK_45_SAAT: "Haftalık 45 saat aşımı",
  HAFTALIK_45_SAAT_RISK: "Haftalık 45 saate yaklaşma",
  GUNLUK_11_SAAT: "Günlük 11 saat aşımı",
  YILLIK_270_SAAT: "Yıllık 270 saat aşımı",
  YILLIK_270_SAAT_RISK: "Yıllık 270 saate yaklaşma",
  GECE_7_5_SAAT: "Gece çalışması 7,5 saat aşımı",
  ARA_DINLENME: "Yetersiz ara dinlenme",
  HAFTA_TATILI: "Hafta tatili kullandırılmamış",
  HAFTA_TATILI_RISK: "Altı gün üst üste çalışma",
  VARDIYA_ARASI_11_SAAT: "Vardiyalar arası 11 saatten az dinlenme",
  DEVAMSIZLIK: "Planlı vardiyada kayıt yok",
  PLANSIZ_CALISMA: "Planda olmayan çalışma",
  EKSIK_GIRIS_KAYDI: "Giriş kaydı eksik",
  EKSIK_CIKIS_KAYDI: "Çıkış kaydı eksik",
  GEC_CIKIS: "Tolerans dışı geç çıkış",
  ERKEN_GIRIS: "Tolerans dışı erken giriş",
};

export const kuralAdi = (kod: string) => KURAL_ADI[kod] ?? kod;
