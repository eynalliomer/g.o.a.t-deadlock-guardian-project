# src/risk.py
Sistemin anlık durumunu dört seviyeli tek bir **risk** değerine çevirir: LOW, MEDIUM, HIGH, CRITICAL. Arayüzdeki risk rozeti, risk nabzı grafiği ve anlatımdaki renkler buradan gelir. Bu projeye özgü bir **sezgisel** (heuristic) kuraldır: kitapta böyle bir sınıflandırma yoktur; tespit ve Banker's'ın sonuçlarını tek bir "ne kadar tehlikedeyiz?" cevabına özetler.

## 1-10 @aa985b · Kurallar tablosu
Seviye, tetiklenen kuralların **en yükseğidir**; her kural bir de neden cümlesi ekler. Eşiklerin ekip kararı olduğu ve garanti değil sezgisel olduğu açıkça yazılı.

## 11-15 @019949 · Bağımlılıklar
`IntEnum`: sayısal değeri olan enum. Tespit için `analyze`, güvenlik için `safety_of`.

## 17-17 @373df4 · %20 eşiği
Boştaki birim toplamın %20'sinden azsa "kaynak az" sayılır. Sabit adla yazıldı ki değiştirmek tek satır olsun ve testler bu sabite başvurabilsin.

## 20-24 @a5c864 · Sıralanabilir seviyeler
`IntEnum` sayesinde `RiskLevel.CRITICAL > RiskLevel.MEDIUM` karşılaştırması ve `max()` çalışır. Arayüz rengi, nabızdaki bant ve JSON'daki `"level"` hep bu adlardan gelir.

## 27-30 @0b49c6 · Sonuç
Seviye ve bütün nedenlerin listesi (en ciddisi başta).

## 33-36 @6978b7 · Girdiler
Her çağrıda tespit raporu ve Banker's güvenliği yeniden hesaplanır; `findings` tetiklenen her kural için (seviye, neden) çiftlerini toplar.

## 38-40 @deb3ca · CRITICAL: deadlock
Tespit algoritması deadlock bulduysa: takılı processler ve döngü metniyle.

## 42-43 @de1b49 · HIGH: güvensiz durum
Banker's uygulanabiliyor (`safety is not None`) ve güvenli sıra bulamıyorsa. Henüz kimse kilitlenmemiş olabilir; ama kötü bir istek sırası deadlock'a götürebilir.

## 45-47 @807e50 · MEDIUM: deadlock'suz döngü
Çok birimli kaynakta döngü var ama tespit deadlock bulmuyor (Hikâye 3, Perde 2). Tehlike işareti ama henüz sorun değil.

## 49-53 @564aaf · MEDIUM: bekleyen var
Her bekleyen process için ayrı bir neden: kimi, kaç birim beklediği ve kaynağın kimin elinde olduğu. `or "kimse"`: boş metin yerine okunur bir kelime.

## 55-59 @1cf9ce · MEDIUM: kaynak az
Toplam boş/toplam oranı %20'nin altındaysa. `if total`: hiç kaynak yokken sıfıra bölme hatası olmasın.

## 61-64 @b644c8 · Seviyeyi seç
Hiç kural tetiklenmediyse LOW ve "Sistem normal çalışıyor." Yoksa nedenler seviyeye göre büyükten küçüğe sıralanır; ilki seviyeyi belirler, liste nedenlerin tamamını taşır.

## neden: MEDIUM neden birden fazla koşula bağlı?
Ekip, 7. haftada MEDIUM'u "bekleyen var **ya da** boştaki kaynak %20'nin altında" olarak tanımlamaya karar verdi. Yalnızca beklemeye bakmak, kaynakların tamamen dolduğu ama henüz kimsenin beklemediği anı LOW gösterirdi; oysa bir sonraki istek beklemeye düşecektir. Döngü koşulu da aynı hafta eklendi: çok birimli kaynaklarda "döngü var, deadlock yok" durumu LOW görünmesin.

## sunum
"Risk seviyesi tetiklenen kuralların en yükseği: deadlock CRITICAL, Banker's güvensiz HIGH, bekleme ya da az kaynak ya da deadlock'suz döngü MEDIUM. Sezgisel bir özet; kesin cevaplar tespit ve Banker's'tan geliyor."
