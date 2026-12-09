import { useState } from "react";
import type { AylikNokta, Hafta, Siddet } from "../tipler";
import { ay, saat, sayi, SIDDET_ADI, SIDDET_RENGI } from "../bicim";

interface IpucuDurum { x: number; y: number; icerik: React.ReactNode }

function Ipucu({ durum }: { durum: IpucuDurum | null }) {
  if (!durum) return null;
  return (
    <div className="ipucu" style={{ left: durum.x + 14, top: durum.y - 10 }}>
      {durum.icerik}
    </div>
  );
}

const SERILER: Siddet[] = ["risk", "ihlal", "uyumsuzluk"];

/** Aylik bulgu sayilari: siddet basina bir cizgi, uclari dogrudan etiketli. */
export function AylikGrafik({ veri }: { veri: AylikNokta[] }) {
  const [ipucu, setIpucu] = useState<IpucuDurum | null>(null);
  const [etkin, setEtkin] = useState<number | null>(null);

  const G = 680, Y = 240;
  const sol = 48, sag = 96, ust = 16, alt = 34;
  const gw = G - sol - sag, gh = Y - ust - alt;

  const enYuksek = Math.max(...veri.flatMap((d) => SERILER.map((s) => d[s])));
  const tavan = Math.ceil(enYuksek / 200) * 200 || 200;
  const x = (i: number) => sol + (veri.length < 2 ? gw / 2 : (i / (veri.length - 1)) * gw);
  const y = (v: number) => ust + gh - (v / tavan) * gh;

  const isaretler = [0, tavan / 2, tavan];
  const adimi = Math.max(1, Math.ceil(veri.length / 8));

  // Uc etiketlerini cakismayacak sekilde dagit
  const son = veri[veri.length - 1];
  const ucEtiketleri = SERILER
    .map((s) => ({ siddet: s, hedef: y(son[s]), y: y(son[s]) }))
    .sort((a, b) => a.hedef - b.hedef);
  for (let i = 1; i < ucEtiketleri.length; i++) {
    const bosluk = ucEtiketleri[i].y - ucEtiketleri[i - 1].y;
    if (bosluk < 15) ucEtiketleri[i].y = ucEtiketleri[i - 1].y + 15;
  }

  return (
    <div style={{ position: "relative" }}>
      <p className="gorsel-gizli">
        Aya göre bulgu sayısı. {veri.map((d) =>
          `${ay(d.ay)}: ${d.ihlal} ihlal, ${d.risk} risk, ${d.uyumsuzluk} uyumsuzluk.`
        ).join(" ")}
      </p>
      <svg viewBox={`0 0 ${G} ${Y}`} width="100%" role="img"
           aria-label="Aya göre bulgu sayısı"
           onMouseLeave={() => { setIpucu(null); setEtkin(null); }}>
        {isaretler.map((v) => (
          <g key={v}>
            <line x1={sol} x2={sol + gw} y1={y(v)} y2={y(v)}
                  stroke="var(--kilavuz)" strokeWidth="1" />
            <text x={sol - 8} y={y(v)} textAnchor="end" dominantBaseline="central"
                  fontSize="12" fill="var(--murekkep-ikinci)">{sayi(v)}</text>
          </g>
        ))}

        {veri.map((d, i) => i % adimi === 0 && (
          <text key={d.ay} x={x(i)} y={Y - 12} textAnchor="middle"
                fontSize="12" fill="var(--murekkep-ikinci)">{ay(d.ay)}</text>
        ))}

        {etkin !== null && (
          <line x1={x(etkin)} x2={x(etkin)} y1={ust} y2={ust + gh}
                stroke="var(--eksen)" strokeWidth="1" />
        )}

        {SERILER.map((s) => (
          <polyline key={s} fill="none" stroke={SIDDET_RENGI[s]} strokeWidth="2"
                    strokeLinejoin="round" strokeLinecap="round"
                    points={veri.map((d, i) => `${x(i)},${y(d[s])}`).join(" ")} />
        ))}

        {etkin !== null && SERILER.map((s) => (
          <circle key={s} cx={x(etkin)} cy={y(veri[etkin][s])} r="4.5"
                  fill={SIDDET_RENGI[s]} stroke="var(--yuzey)" strokeWidth="2" />
        ))}

        {/* Uc etiketleri: gosterge yerine dogrudan adlandirma.
            Seriler uclarda birbirine yaklasabildigi icin etiketler
            dikeyde en az 15 piksel araliga itilir, yoksa ust uste biner. */}
        {ucEtiketleri.map((e) => (
          <g key={e.siddet}>
            {Math.abs(e.y - e.hedef) > 2 && (
              <line x1={sol + gw + 3} x2={sol + gw + 7} y1={e.hedef} y2={e.y}
                    stroke="var(--eksen)" strokeWidth="1" />
            )}
            <text x={sol + gw + 10} y={e.y} dominantBaseline="central"
                  fontSize="12" fill="var(--murekkep-ikinci)">
              {SIDDET_ADI[e.siddet]}
            </text>
          </g>
        ))}

        {veri.map((d, i) => (
          <rect key={d.ay} x={x(i) - gw / veri.length / 2} y={ust}
                width={gw / veri.length} height={gh} fill="transparent"
                onMouseMove={(e) => {
                  setEtkin(i);
                  setIpucu({
                    x: e.clientX, y: e.clientY,
                    icerik: (
                      <>
                        <strong>{ay(d.ay)}</strong>
                        {SERILER.map((s) => (
                          <div key={s} style={{ display: "flex", gap: 7, alignItems: "center" }}>
                            <span className={`nokta nokta-${s}`} />
                            {SIDDET_ADI[s]}: {sayi(d[s])}
                          </div>
                        ))}
                      </>
                    ),
                  });
                }} />
        ))}
      </svg>
      <Ipucu durum={ipucu} />
    </div>
  );
}

/** Bir personelin haftalik net calisma saatleri; 45 saat cizgisi referans. */
export function HaftalikGrafik({ haftalar, sinir = 45 }: { haftalar: Hafta[]; sinir?: number }) {
  const [ipucu, setIpucu] = useState<IpucuDurum | null>(null);
  if (!haftalar.length) return null;

  const G = 520, Y = 210;
  const sol = 36, sag = 62, ust = 16, alt = 32;
  const gw = G - sol - sag, gh = Y - ust - alt;

  const tavan = Math.max(sinir * 1.25, ...haftalar.map((h) => h.saat));
  const x = (i: number) => sol + (haftalar.length < 2 ? gw / 2 : (i / (haftalar.length - 1)) * gw);
  const y = (v: number) => ust + gh - (v / tavan) * gh;
  const adimi = Math.max(1, Math.ceil(haftalar.length / 7));

  return (
    <div style={{ position: "relative" }}>
      <p className="gorsel-gizli">
        Haftalık net çalışma saatleri. Yasal sınır {sinir} saat.
        En yüksek {saat(Math.max(...haftalar.map((h) => h.saat)))} saat.
      </p>
      <svg viewBox={`0 0 ${G} ${Y}`} width="100%" role="img"
           aria-label="Haftalık net çalışma saatleri"
           onMouseLeave={() => setIpucu(null)}>
        {[0, sinir].map((v) => (
          <g key={v}>
            <line x1={sol} x2={sol + gw} y1={y(v)} y2={y(v)}
                  stroke={v === sinir ? "var(--ihlal)" : "var(--kilavuz)"}
                  strokeWidth="1" strokeDasharray={v === sinir ? "4 4" : undefined} />
            <text x={sol - 8} y={y(v)} textAnchor="end" dominantBaseline="central"
                  fontSize="12" fill="var(--murekkep-ikinci)">{v}</text>
          </g>
        ))}
        <text x={sol + gw + 8} y={y(sinir)} dominantBaseline="central"
              fontSize="12" fill="var(--ihlal)">yasal sınır</text>

        <polyline fill="none" stroke="var(--seri)" strokeWidth="2"
                  strokeLinejoin="round" strokeLinecap="round"
                  points={haftalar.map((h, i) => `${x(i)},${y(h.saat)}`).join(" ")} />

        {haftalar.map((h, i) => h.saat > sinir && (
          <circle key={h.t} cx={x(i)} cy={y(h.saat)} r="4"
                  fill="var(--ihlal)" stroke="var(--yuzey)" strokeWidth="2" />
        ))}

        {haftalar.map((h, i) => i % adimi === 0 && (
          <text key={`e${h.t}`} x={x(i)} y={Y - 10} textAnchor="middle"
                fontSize="12" fill="var(--murekkep-ikinci)">
            {new Date(h.t).toLocaleDateString("tr-TR", { day: "numeric", month: "short" })}
          </text>
        ))}

        {haftalar.map((h, i) => (
          <rect key={`a${h.t}`} x={x(i) - gw / haftalar.length / 2} y={ust}
                width={gw / haftalar.length} height={gh} fill="transparent"
                onMouseMove={(e) => setIpucu({
                  x: e.clientX, y: e.clientY,
                  icerik: (
                    <>
                      <strong>{new Date(h.t).toLocaleDateString("tr-TR")} haftası</strong>
                      <div>{saat(h.saat)} saat · {h.gun} gün</div>
                      {h.saat > sinir && (
                        <div style={{ color: "var(--ihlal)" }}>
                          {saat(h.saat - sinir)} saat fazla çalışma
                        </div>
                      )}
                    </>
                  ),
                })} />
        ))}
      </svg>
      <Ipucu durum={ipucu} />
    </div>
  );
}
