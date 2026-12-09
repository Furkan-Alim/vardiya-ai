import { useEffect, useState } from "react";
import type { Veri } from "./tipler";
import { sayi, tarih } from "./bicim";
import { AylikGrafik } from "./bilesenler/Grafikler";
import {
  BulguBolumu, DepartmanTablosu, Kutu, KuralTablosu, PersonelBolumu,
} from "./bilesenler/Paneller";

export default function App() {
  const [veri, setVeri] = useState<Veri | null>(null);
  const [hata, setHata] = useState<string | null>(null);

  useEffect(() => {
    fetch(`${import.meta.env.BASE_URL}veri.json`)
      .then((r) => {
        if (!r.ok) throw new Error(`veri.json okunamadı (${r.status})`);
        return r.json();
      })
      .then(setVeri)
      .catch((e) => setHata(String(e.message ?? e)));
  }, []);

  if (hata) {
    return (
      <main className="kabuk">
        <h1>VardiyaAI</h1>
        <div className="kart" style={{ marginTop: 16 }}>
          <p>Veri yüklenemedi: {hata}</p>
          <p className="kutu-not">
            <code>python scripts/web_veri_hazirla.py</code> çalıştırıp tekrar deneyin.
          </p>
        </div>
      </main>
    );
  }

  if (!veri) {
    return <main className="kabuk"><p className="kutu-not">Yükleniyor…</p></main>;
  }

  const o = veri.ozet;
  const planIhlal = 2915;   // kaynak: scripts/uyum_raporu.py
  const gerIhlal = 6885;
  const oran = (gerIhlal / planIhlal).toLocaleString("tr-TR",
    { minimumFractionDigits: 1, maximumFractionDigits: 1 });

  return (
    <main className="kabuk">
      <header>
        <h1>VardiyaAI — Uyum Panosu</h1>
        <p className="alt-baslik">
          {tarih(o.baslangic)} – {tarih(o.bitis)} · {o.personel} personel ·
          {" "}{sayi(o.vardiya)} vardiya · ortalama doluluk %{o.ortalama_doluluk}
        </p>
      </header>

      <section className="bolum">
        <div className="izgara izgara-4">
          <Kutu etiket="Mevzuat ihlali" siddet="ihlal" deger={sayi(o.ihlal)}
                not="oluşmuş aykırılık" />
          <Kutu etiket="Risk" siddet="risk" deger={sayi(o.risk)}
                not="henüz ihlal değil, önlenebilir" />
          <Kutu etiket="Plan–kayıt uyumsuzluğu" siddet="uyumsuzluk"
                deger={sayi(o.uyumsuzluk)} not="incelenmeli" />
          <Kutu etiket="Planda / gerçekleşende ihlal"
                deger={`${oran}×`}
                not={`${sayi(planIhlal)} → ${sayi(gerIhlal)}`} />
        </div>
        <p className="kutu-not" style={{ marginTop: 10 }}>
          Plan kâğıt üzerinde uyumlu görünse de gerçekleşen kayıtlar
          {" "}{oran} kat daha fazla ihlal içeriyor.
          Bu fark yalnızca iki kaynak karşılaştırıldığında görünür hale geliyor.
        </p>
      </section>

      <section className="bolum">
        <h2>Aya göre bulgular</h2>
        <p className="alt-baslik">Yaz sezonunda yoğunluk arttıkça bulgular artıyor.</p>
        <div className="kart"><AylikGrafik veri={veri.aylik} /></div>
      </section>

      <section className="bolum">
        <h2>Kurallar ve departmanlar</h2>
        <p className="alt-baslik">
          Her bulgu bir kanun maddesine bağlıdır; kurallar deterministiktir.
        </p>
        <div className="izgara izgara-2">
          <KuralTablosu kurallar={veri.kurallar} />
          <DepartmanTablosu veri={veri} />
        </div>
      </section>

      <section className="bolum">
        <h2>Personel detayı</h2>
        <p className="alt-baslik">
          Listeden bir personel seçin; haftalık net çalışma saatleri ve
          yasal sınıra göre konumu görünür.
        </p>
        <PersonelBolumu personel={veri.personel} />
      </section>

      <section className="bolum">
        <h2>Bulgu listesi</h2>
        <p className="alt-baslik">
          {tarih(veri.detay_donemi.baslangic)} – {tarih(veri.detay_donemi.bitis)}
          {" "}arası ayrıntılı kayıtlar.
        </p>
        <BulguBolumu bulgular={veri.bulgular} />
      </section>

      <footer className="bolum">
        <p className="kutu-not">
          Gösterilen veri sentetiktir; parametreleri gerçek bir otel grubunun
          vardiya kayıtlarından kalibre edilmiştir. Kişisel veri içermez.
        </p>
      </footer>
    </main>
  );
}
