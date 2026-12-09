import { useMemo, useState } from "react";
import type { Bulgu, Kural, Personel, Siddet, Veri } from "../tipler";
import { kuralAdi, sayi, saat, tarih, SIDDET_ADI } from "../bicim";
import { HaftalikGrafik } from "./Grafikler";

export function Rozet({ siddet }: { siddet: Siddet }) {
  return (
    <span className="rozet">
      <span className={`nokta nokta-${siddet}`} aria-hidden="true" />
      {SIDDET_ADI[siddet]}
    </span>
  );
}

export function Kutu({ etiket, deger, not, siddet }:
  { etiket: string; deger: string; not?: string; siddet?: Siddet }) {
  return (
    <div className="kart">
      <div className="kutu-etiket">
        {siddet && <span className={`nokta nokta-${siddet}`} aria-hidden="true" />}
        {etiket}
      </div>
      <div className="kutu-deger">{deger}</div>
      {not && <div className="kutu-not">{not}</div>}
    </div>
  );
}

/** Kural dagilimi: sayiyi hem rakamla hem oranli cubukla gosterir. */
export function KuralTablosu({ kurallar }: { kurallar: Kural[] }) {
  const enCok = Math.max(...kurallar.map((k) => k.adet));
  return (
    <div className="kart kaydir">
      <table>
        <caption className="gorsel-gizli">Kurala göre bulgu sayıları</caption>
        <thead>
          <tr>
            <th>Kural</th><th>Şiddet</th>
            <th className="sayi">Bulgu</th><th className="sayi">Personel</th>
          </tr>
        </thead>
        <tbody>
          {kurallar.map((k) => (
            <tr key={k.kod}>
              <td>
                <div>{kuralAdi(k.kod)}</div>
                {k.dayanak && <div className="dayanak">{k.dayanak}</div>}
                <div style={{
                  height: 3, marginTop: 5, borderRadius: 2,
                  width: `${(k.adet / enCok) * 100}%`,
                  background: `var(--${k.siddet})`,
                }} />
              </td>
              <td><Rozet siddet={k.siddet} /></td>
              <td className="sayi">{sayi(k.adet)}</td>
              <td className="sayi">{k.kisi}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function DepartmanTablosu({ veri }: { veri: Veri }) {
  return (
    <div className="kart kaydir">
      <table>
        <caption className="gorsel-gizli">Departmana göre bulgu sayıları</caption>
        <thead>
          <tr>
            <th>Departman</th><th className="sayi">İhlal</th>
            <th className="sayi">Risk</th><th className="sayi">Personel</th>
          </tr>
        </thead>
        <tbody>
          {veri.departmanlar.map((d) => (
            <tr key={d.kod}>
              <td>{d.ad}</td>
              <td className="sayi">{sayi(d.ihlal)}</td>
              <td className="sayi">{sayi(d.risk)}</td>
              <td className="sayi">{d.kisi}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** Personel listesi; bir satira tiklanince o kisinin detayi acilir. */
export function PersonelBolumu({ personel }: { personel: Personel[] }) {
  const [secili, setSecili] = useState<Personel | null>(null);
  const kisi = secili ?? personel[0];
  if (!kisi) return null;

  return (
    <div className="izgara izgara-2">
      <div className="kart">
        <h3>{kisi.ad}</h3>
        <p className="alt-baslik">
          {kisi.departman} · {kisi.sicil} · {kisi.hafta_sayisi} hafta kayıt
        </p>
        <div className="satir" style={{ gap: 20, marginBottom: 10 }}>
          <div>
            <div className="kutu-not">Medyan hafta</div>
            <strong>{saat(kisi.medyan_saat)} sa</strong>
          </div>
          <div>
            <div className="kutu-not">En yüksek hafta</div>
            <strong style={{ color: kisi.max_saat > 45 ? "var(--ihlal)" : undefined }}>
              {saat(kisi.max_saat)} sa
            </strong>
          </div>
          <div>
            <div className="kutu-not">Birikmiş fazla mesai</div>
            <strong>{saat(kisi.fazla_mesai)} sa</strong>
          </div>
          <div>
            <div className="kutu-not">İhlal</div>
            <strong>{sayi(kisi.ihlal)}</strong>
          </div>
        </div>
        <HaftalikGrafik haftalar={kisi.haftalar} />
      </div>

      <div className="kart kaydir">
        <table>
          <caption className="gorsel-gizli">
            Personel listesi, ihlal sayısına göre sıralı
          </caption>
          <thead>
            <tr>
              <th>Personel</th><th className="sayi">İhlal</th>
              <th className="sayi">En yüksek hafta</th>
            </tr>
          </thead>
          <tbody>
            {personel.slice(0, 60).map((p) => (
              <tr key={p.sicil} className="satir-tiklanir"
                  onClick={() => setSecili(p)}
                  style={p.sicil === kisi.sicil
                    ? { background: "var(--duzlem)" } : undefined}>
                <td>
                  <div>{p.ad}</div>
                  <div className="dayanak">{p.departman}</div>
                </td>
                <td className="sayi">{sayi(p.ihlal)}</td>
                <td className="sayi">{saat(p.max_saat)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

/** Filtrelenebilir bulgu listesi. */
export function BulguBolumu({ bulgular }: { bulgular: Bulgu[] }) {
  const [siddet, setSiddet] = useState<string>("hepsi");
  const [kod, setKod] = useState<string>("hepsi");
  const [arama, setArama] = useState("");

  const kodlar = useMemo(
    () => [...new Set(bulgular.map((b) => b.kod))].sort(),
    [bulgular]);

  const suzulmus = useMemo(() => bulgular.filter((b) =>
    (siddet === "hepsi" || b.siddet === siddet) &&
    (kod === "hepsi" || b.kod === kod) &&
    (!arama || b.ad.toLocaleLowerCase("tr").includes(arama.toLocaleLowerCase("tr")))
  ), [bulgular, siddet, kod, arama]);

  return (
    <>
      <div className="satir">
        <select value={siddet} onChange={(e) => setSiddet(e.target.value)}
                aria-label="Şiddete göre süz">
          <option value="hepsi">Tüm şiddetler</option>
          <option value="ihlal">Yalnızca ihlal</option>
          <option value="risk">Yalnızca risk</option>
          <option value="uyumsuzluk">Yalnızca uyumsuzluk</option>
        </select>
        <select value={kod} onChange={(e) => setKod(e.target.value)}
                aria-label="Kurala göre süz">
          <option value="hepsi">Tüm kurallar</option>
          {kodlar.map((k) => <option key={k} value={k}>{kuralAdi(k)}</option>)}
        </select>
        <input type="search" placeholder="Personel ara" value={arama}
               onChange={(e) => setArama(e.target.value)} aria-label="Personel ara" />
        <span className="kutu-not">{sayi(suzulmus.length)} bulgu</span>
      </div>

      <div className="kart kaydir">
        <table>
          <caption className="gorsel-gizli">Bulgu listesi</caption>
          <thead>
            <tr>
              <th>Tarih</th><th>Personel</th><th>Şiddet</th><th>Bulgu</th>
            </tr>
          </thead>
          <tbody>
            {suzulmus.slice(0, 300).map((b, i) => (
              <tr key={`${b.sicil}-${b.tarih}-${b.kod}-${i}`}>
                <td style={{ whiteSpace: "nowrap" }}>{tarih(b.tarih)}</td>
                <td>
                  <div>{b.ad}</div>
                  <div className="dayanak">{b.departman}</div>
                </td>
                <td><Rozet siddet={b.siddet} /></td>
                <td>
                  <div>{b.aciklama}</div>
                  {b.dayanak && <div className="dayanak">{b.dayanak}</div>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {suzulmus.length > 300 && (
        <p className="kutu-not">İlk 300 satır gösteriliyor.</p>
      )}
    </>
  );
}
