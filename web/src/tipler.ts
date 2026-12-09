export type Siddet = "ihlal" | "risk" | "uyumsuzluk";

export interface Ozet {
  ihlal: number; risk: number; uyumsuzluk: number;
  personel: number; vardiya: number;
  baslangic: string; bitis: string; ortalama_doluluk: number;
}

export interface Kural {
  kod: string; siddet: Siddet; dayanak: string; adet: number; kisi: number;
}

export interface AylikNokta {
  ay: string; ihlal: number; risk: number; uyumsuzluk: number;
}

export interface Departman {
  kod: string; ad: string; kisi: number;
  ihlal: number; risk: number; uyumsuzluk: number;
}

export interface Hafta { t: string; saat: number; gun: number; }

export interface Personel {
  sicil: string; ad: string; departman: string;
  ihlal: number; risk: number; uyumsuzluk: number;
  hafta_sayisi: number; medyan_saat: number; max_saat: number;
  fazla_mesai: number; haftalar: Hafta[];
}

export interface Bulgu {
  tarih: string; kod: string; siddet: Siddet; sicil: string; ad: string;
  departman: string; aciklama: string; dayanak: string;
}

export interface Veri {
  ozet: Ozet;
  kurallar: Kural[];
  aylik: AylikNokta[];
  departmanlar: Departman[];
  personel: Personel[];
  bulgular: Bulgu[];
  detay_donemi: { baslangic: string; bitis: string };
}
