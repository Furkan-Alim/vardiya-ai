# Kalibrasyon notu

Sentetik ureteç, gercek bir otel grubunun vardiya verisinden kalibre
edilmistir. Bu belge hangi parametrenin nereden geldigini kaydeder.

## Kaynak veri

Bir otel grubunun 4 tesisine ait vardiya atama kayitlari, veri sahibinin
izniyle incelenmistir. Isletme adi, calisan adlari, sicil numaralari ve
diger kisisel veriler bu depoda **bulunmamaktadir** ve hicbir asamada
depoya alinmamistir. Asagidaki tablolar yalnizca topluca hesaplanmis
istatistiklerdir; tek bir kisiye geri goturulemez.

| Olcut | Deger |
|---|---|
| Donem | 4 ay (yaz sezonu) |
| Tesis sayisi | 4 |
| Calisan sayisi | 2.420 |
| Vardiya atama kaydi | 249.186 |
| Departman sayisi | 33 |
| Farkli vardiya tipi | 40 |

## Mevzuat olcumleri

Saatler **net calisma suresi** olarak hesaplanmistir: vardiya suresinden
Is Kanunu m.68 asgari ara dinlenmesi dusulmustur (8 saate kadar 30 dk,
8 saatin uzerinde 60 dk).

Bu ayrim kritiktir. Brut sureyle bakildiginda haftalarin %77,2'si 45 saati
asiyor gorunur; mola dusuldugunde gercek oran %10,7'dir. Kanun 45 saati
calisma suresi olarak tanimladigi icin dogru olcut nettir.

| Olcut | Deger |
|---|---|
| Medyan haftalik net calisma | 45,0 saat |
| Ortalama haftalik net calisma | 42,9 saat |
| 45 saati asan hafta orani (net) | %10,7 |
| 50 saati asan hafta orani (net) | %6,2 |
| Haftalik ortalama calisma gunu | 5,67 |
| 6 gun calisilan hafta orani | %71 |
| 7 gun calisilan hafta orani | %6 |
| 11 saati asan vardiya orani | %0,4 |
| Vardiyalar arasi 11 saatten az dinlenme | %3,0 |
| Vardiyalar arasi ortalama bosluk | 20,7 saat |
| Bir sezonda birikmis en yuksek fazla mesai | 256 saat |

Medyanin tam 45,0 saatte olmasi tesaduf degildir: 6 gun x 8 saatlik vardiya,
molalar dusuldugunde tam yasal tavana denk gelir. Tipik calisan sinirin
dibinde durmaktadir ve hicbir payi yoktur. Bir kisinin yerine kalmak ya da
yogun bir gunde vardiyanin uzamasi, o haftayi dogrudan asim haline getirir.

## Vardiya tipleri

| Vardiya | Pay |
|---|---|
| 08:00 - 16:00 | %37,0 |
| 09:00 - 17:00 | %30,0 |
| 16:00 - 24:00 | %15,0 |
| 09:00 - 18:00 | %7,7 |
| 24:00 - 08:00 | %2,5 |
| diger (35 tip) | %7,8 |

Vardiya suresi dagilimi: 8 saat %95, 9 saat %8, 12 saat %0,4.
Gece baslangicli vardiya orani %2,9.

## Veri kalitesi gozlemleri

Kayitlarin %9,2'sinde ayni calisan ayni gun birden fazla satirda gorunur.
Bunlarin neredeyse tamami ayni kisinin iki farkli tesiste kaydinin
bulunmasindan kaynaklanir. Bu, grup genelinde tesisler arasi personel
paylasimi oldugunu gosterir ve uyum hesabinda kisinin tum tesislerdeki
saatlerinin toplanmasi gerektigi anlamina gelir. Tek tesise bakan bir
sistem bu asimlari goremez.

## Ureteçte karsiligi

Olculen degerler `src/vardiyaai/config.py` ve `src/vardiyaai/synth/`
altindaki parametrelere islenmistir. Ureteç bu dagilimlari yeniden
uretir; gercek kayitlarin kendisi kullanilmaz.
