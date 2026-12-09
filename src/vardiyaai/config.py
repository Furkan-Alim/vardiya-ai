"""Otel, vardiya ve mevzuat parametreleri.

Buradaki butun degerler tek bir yerden degistirilebilir olacak sekilde
toplanmistir. Mevzuat degerleri 4857 sayili Is Kanunu'na dayanir ve
isletmeye gore degil kanuna gore sabittir; isletmeye ozel olanlar
(mola suresi, tolerans) ayri tutulmustur.
"""

from __future__ import annotations

from dataclasses import dataclass, field


# ---------------------------------------------------------------- mevzuat

@dataclass(frozen=True)
class MevzuatKurallari:
    """4857 sayili Is Kanunu kaynakli sinirlar.

    Kaynaklar:
      m.63  - haftalik calisma suresi en cok 45 saat
      m.63  - gunluk calisma suresi 11 saati asamaz
      m.41  - fazla calisma yilda 270 saati asamaz (isci basina)
      m.69  - gece calismasi 7,5 saati asamaz
      m.68  - ara dinlenme: 4 saate kadar 15 dk, 4-7,5 saat arasi 30 dk,
              7,5 saatten fazlasi icin 60 dk
      m.46  - haftada en az 24 saat kesintisiz hafta tatili
      Postalar Yonetmeligi m.7 - vardiyalar arasi en az 11 saat dinlenme
    """

    haftalik_normal_saat: float = 45.0
    gunluk_azami_saat: float = 11.0
    yillik_azami_fazla_mesai_saat: float = 270.0
    gece_azami_saat: float = 7.5
    haftalik_asgari_tatil_saat: float = 24.0
    vardiyalar_arasi_asgari_dinlenme_saat: float = 11.0

    # Ara dinlenme esikleri: (calisma_suresi_ustu_saat, asgari_mola_dakika)
    ara_dinlenme_kademeleri: tuple[tuple[float, int], ...] = (
        (7.5, 60),
        (4.0, 30),
        (0.0, 15),
    )

    # Gece calismasi sayilan saat araligi (m.69: en gec 20:00'de baslayip
    # en erken 06:00'da biten donem)
    gece_baslangic_saat: int = 20
    gece_bitis_saat: int = 6

    def asgari_ara_dinlenme_dk(self, calisma_saati: float) -> int:
        """Verilen *calisma suresi* icin kanunen asgari mola (dakika).

        m.68 kademeleri calisma suresine gore tanimlidir; ara dinlenme
        calisma suresinden sayilmaz (m.68 son fikra).
        """
        for esik, dakika in self.ara_dinlenme_kademeleri:
            if calisma_saati > esik:
                return dakika
        return 0

    def asgari_mola_dk(self, vardiya_suresi: float) -> int:
        """Verilen *vardiya suresi* (isyerinde gecen sure) icin asgari mola.

        m.68 molayi calisma suresine baglar, calisma suresi ise
        vardiya suresinden mola dusulerek bulunur. Bu tanim doguru
        olarak dairesel oldugu icin bazi vardiya sureleri (ornegin 8,2
        saat) icin sabit nokta yoktur: 30 dk mola verilirse calisma 7,7
        saate cikar ve 60 dk gerekir; 60 dk verilirse calisma 7,2 saate
        duser ve 30 dk yeterdi.

        Cozum, kanunu saglayan en kucuk molayi aramaktir: molanin,
        kendisi dusuldukten sonra kalan calisma suresi icin gereken
        asgariye esit ya da ondan fazla olmasi yeterlidir. Kanunun
        istediginden fazla mola vermek hicbir zaman aykirilik degildir.
        """
        secenekler = sorted({d for _, d in self.ara_dinlenme_kademeleri})
        for dakika in secenekler:
            kalan = vardiya_suresi - dakika / 60
            if dakika >= self.asgari_ara_dinlenme_dk(kalan):
                return dakika
        return secenekler[-1] if secenekler else 0


# ------------------------------------------------------- isletme ayarlari

@dataclass(frozen=True)
class IsletmeAyarlari:
    """Isletmeye ozel, kanunla sabitlenmemis parametreler."""

    # PDKS toleranslari: bu sureler icindeki sapmalar fazla mesai sayilmaz
    erken_giris_tolerans_dk: int = 60
    gec_cikis_tolerans_dk: int = 50

    # Fazla mesai yuvarlama (dakika). 60 => tam saate asagi yuvarlanir.
    fazla_mesai_yuvarlama_dk: int = 60

    # Bir personelin ust uste calisabilecegi azami gun sayisi
    azami_ardisik_calisma_gunu: int = 6


# -------------------------------------------------------------- vardiyalar

@dataclass(frozen=True)
class VardiyaTipi:
    kod: str
    ad: str
    baslangic: str          # "HH:MM"
    bitis: str              # "HH:MM" (ertesi gune tasabilir)
    mola_dk: int
    gece_mi: bool = False
    calisma_mi: bool = True

    @property
    def brut_saat(self) -> float:
        bh, bm = (int(x) for x in self.baslangic.split(":"))
        eh, em = (int(x) for x in self.bitis.split(":"))
        bas = bh * 60 + bm
        bit = eh * 60 + em
        if bit <= bas:                      # gece yarisini asiyor
            bit += 24 * 60
        return (bit - bas) / 60

    @property
    def net_saat(self) -> float:
        """Molalar dusulmus fiili calisma suresi."""
        return self.brut_saat - self.mola_dk / 60


VARDIYA_TIPLERI: dict[str, VardiyaTipi] = {
    v.kod: v
    for v in [
        # Kodlar ve saatler gercek bir otel grubunun vardiya tanimlarindan
        # alinmistir (bkz. docs/kalibrasyon.md). Kayitlarin %95'i 8 saatlik,
        # %8'i 9 saatliktir; 8 saatlik vardiyada 30 dk, 9 saatlikte 60 dk
        # mola ile net sureler sirasiyla 7,5 ve 8,0 saat olur.
        VardiyaTipi("A", "Sabah", "08:00", "16:00", 30),
        VardiyaTipi("G", "Gündüz", "09:00", "17:00", 30),
        VardiyaTipi("B", "Akşam", "16:00", "00:00", 30),
        VardiyaTipi("K", "Ofis", "09:00", "18:00", 60),
        VardiyaTipi("C", "Gece", "00:00", "08:00", 30, gece_mi=True),
        VardiyaTipi("O", "Uzun gündüz", "08:00", "20:00", 90),
        VardiyaTipi("OFF", "Hafta tatili", "00:00", "00:00", 0, calisma_mi=False),
        VardiyaTipi("IZ", "Ücretli izin", "00:00", "00:00", 0, calisma_mi=False),
        VardiyaTipi("RT", "Raporlu", "00:00", "00:00", 0, calisma_mi=False),
    ]
}

CALISMA_VARDIYALARI = [k for k, v in VARDIYA_TIPLERI.items() if v.calisma_mi]


# ------------------------------------------------------------ departmanlar

@dataclass(frozen=True)
class Departman:
    kod: str
    ad: str
    taban_kadro: int                 # doluluktan bagimsiz asgari kadro
    doluluk_katsayisi: float         # her 100 misafir icin ek personel
    vardiya_dagilimi: dict[str, float]   # vardiya kodu -> gunluk ihtiyac payi
    pozisyonlar: tuple[str, ...] = ()
    yirmi_dort_saat: bool = False    # gece de kadro bulundurmak zorunda mi

    def gunluk_ihtiyac(self, misafir_sayisi: int) -> float:
        return self.taban_kadro + self.doluluk_katsayisi * misafir_sayisi / 100


DEPARTMANLAR: dict[str, Departman] = {
    d.kod: d
    for d in [
        # Vardiya dagilimlari gercek bir otelin kayitlarindan olculmustur
        # (bkz. docs/kalibrasyon.md). Gece kadrosu yalnizca guvenlik, kat
        # hizmetleri ve teknikte bulunur ve hicbirinde %13'u gecmez.
        Departman(
            "ONB", "Ön Büro", 4, 1.1,
            {"A": 0.50, "B": 0.35, "C": 0.15},
            ("Resepsiyonist", "Ön Büro Şefi", "Bellboy"),
            yirmi_dort_saat=True,
        ),
        Departman(
            "KAT", "Kat Hizmetleri", 6, 4.2,
            {"A": 0.72, "B": 0.21, "C": 0.07},
            ("Kat Görevlisi", "Kat Şefi", "Çamaşırhane Görevlisi"),
            yirmi_dort_saat=True,
        ),
        Departman(
            "GEN", "Genel Alan", 3, 1.4,
            {"A": 0.49, "B": 0.31, "G": 0.16, "C": 0.04},
            ("Temizlik Görevlisi", "Genel Alan Şefi"),
        ),
        Departman(
            "FB", "Yiyecek İçecek Servis", 5, 3.5,
            {"G": 0.60, "A": 0.22, "B": 0.18},
            ("Garson", "Komi", "Restoran Şefi", "Barmen"),
        ),
        Departman(
            "MUT", "Mutfak", 6, 2.4,
            {"G": 0.62, "A": 0.25, "B": 0.13},
            ("Aşçı", "Aşçı Yardımcısı", "Bulaşıkçı", "Şef"),
        ),
        Departman(
            "TEK", "Teknik Servis", 3, 0.4,
            {"A": 0.88, "K": 0.05, "B": 0.04, "C": 0.03},
            ("Teknisyen", "Teknik Şef"),
            yirmi_dort_saat=True,
        ),
        Departman(
            "GUV", "Güvenlik", 5, 0.3,
            {"A": 0.54, "B": 0.27, "C": 0.13, "K": 0.06},
            ("Güvenlik Görevlisi", "Güvenlik Amiri"),
            yirmi_dort_saat=True,
        ),
        Departman(
            "SPA", "SPA ve Rekreasyon", 2, 0.9,
            {"G": 0.70, "B": 0.30},
            ("SPA Terapisti", "Cankurtaran", "Animatör"),
        ),
        Departman(
            "IDR", "İdari", 3, 0.2,
            {"K": 0.85, "A": 0.15},
            ("Muhasebe Uzmanı", "İnsan Kaynakları Uzmanı", "Satış Uzmanı"),
        ),
    ]
}


# ------------------------------------------------------------------- otel

@dataclass(frozen=True)
class OtelProfili:
    ad: str = "Sentetik Resort Hotel"
    oda_sayisi: int = 400
    oda_basina_misafir: float = 2.1
    sehir: str = "Antalya"

    # Sezonsallik: ay -> ortalama doluluk orani
    aylik_doluluk: dict[int, float] = field(default_factory=lambda: {
        1: 0.22, 2: 0.25, 3: 0.34, 4: 0.52, 5: 0.71, 6: 0.86,
        7: 0.94, 8: 0.95, 9: 0.88, 10: 0.68, 11: 0.36, 12: 0.28,
    })

    # Hafta gunu etkisi (0=Pazartesi): tatil girisleri hafta sonu yogun
    haftalik_etki: tuple[float, ...] = (
        0.97, 0.96, 0.97, 1.00, 1.05, 1.06, 1.02,
    )

    @property
    def azami_misafir(self) -> int:
        return int(self.oda_sayisi * self.oda_basina_misafir)


MEVZUAT = MevzuatKurallari()
ISLETME = IsletmeAyarlari()
OTEL = OtelProfili()
