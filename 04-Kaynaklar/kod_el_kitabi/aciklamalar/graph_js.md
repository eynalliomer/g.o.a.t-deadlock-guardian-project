# src/static/canli/graph.js
Ortadaki canlı **Resource Allocation Graph**. Sunucudan gelen düğüm ve okları SVG olarak çizer; düğümleri bir **kuvvet yerleşimi** (force layout) ile kendiliğinden yerleştirir: düğümler birbirini iter, oklar yay gibi çeker. Döngülerin etrafına kırmızı ya da turuncu bir "çakışma bölgesi" çizer, sürükle-bırakla istek yapılmasını sağlar. Hiçbir kütüphane kullanılmaz (D3 benzeri yerleşim birkaç düzine satırla yazıldı).

## 1-8 @2c8b19 · Ölçüler ve sabitler
Process yarıçapı, kaynak kutusu boyutu, iki düğüm arası en küçük mesafe (`MIN_GAP`), process kimlik renkleri ve durum etiketleri.

## 10-12 @4d6e53 · Kimlik renkleri
Her process'e sırasına göre sabit bir renk: grafikte, doluluk şeritlerinde ve kutucuk çiplerinde aynı renk. Göz "mavi olan P1" diye takip eder.

## 80-84 @8400c3 · update: yeni durum geldi
Her sunucu cevabında çağrılır. Durum ve renkler saklanır.

## 85-96 @7c5345 · Düğümleri adına göre eşle
Yeni bir düğüm ilk kez görülüyorsa katmanına göre başlangıç yeri verilir (processler üstte, kaynaklar altta; biraz rastgele sapmayla ki üst üste doğmasınlar). Zaten var olan düğüm **yerinde kalır**: yalnızca verisi ve görünümü güncellenir. Bu yüzden her adımda graf baştan dizilmez, süzülerek yeni dengesine geçer.

## 97-106 @83c8d7 · Gidenleri sil, okları kur, ısıt
Artık durumda olmayan düğümler (ör. geri alınan bir ekleme) silinir. Oklar yeniden çizilir; her okun anahtarı `kaynak|hedef|tür` olur ki yeni oklar belirme animasyonu alsın. `alpha = 1`: yerleşim "ısınır", düğümler yeni dengeye hızla hareket eder.

## 166-172 @a5110a · Animasyon döngüsü
Tarayıcı her ekran yenilemesinde (saniyede ~60 kez) `tick`'i çağırır. Sıcaklık yeterince yüksekse ya da bir düğüm sürükleniyorsa kuvvetler bir adım uygulanır ve çizilir; graf durulunca işlemci boşuna çalışmaz.

## 174-185 @a6ffe9 · Kuvvet 1: itme
Her düğüm çifti birbirini mesafenin karesiyle ters orantılı iter (Coulomb benzeri, `16000 / d²`): yakın düğümler güçlü, uzak düğümler zayıf itilir. `|| 0.01` tam çakışmada sıfıra bölmeyi önler.

## 186-191 @6ca784 · Kuvvet 2: yay
Her ok bir yaydır: doğal uzunluğu 210 piksel; uzunsa çeker, kısaysa iter (Hooke yasası, `(d − 210) × 0.02`). Birbirine bağlı düğümler bu yüzden bir arada kalır.

## 192-197 @1f25e0 · Kuvvet 3: merkez ve katman
Sürüklenen kaynak imleci izler. Diğer her düğüm hafifçe sahnenin (kutucuk sütunu hariç kalan alanın) merkezine çekilir; processler yukarı, kaynaklar aşağı itilir: graf okunur bir "üstte processler, altta kaynaklar" düzenine yerleşir.

## 198-204 @98408b · Sürtünme, hareket, soğuma
Hız her karede %18 sönümlenir (sürtünme), düğüm hareket eder ve sahnede tutulur. Ardından çarpışma kontrolü yapılır ve sıcaklık %1,5 düşer: bir süre sonra graf tamamen durur.

## 206-220 @ab7596 · Çarpışma
İtme kuvveti sıcaklıkla zayıfladığı için, soğumuş bir grafta iki bağlantısız düğüm üst üste kalabiliyordu (ekran görüntüsü kontrolünde görüldü). Bu adım sıcaklıktan bağımsızdır: iki düğüm 110 pikselden fazla yaklaşırsa ikisi de aradaki açığın yarısı kadar geri itilir. Tam çakışmada sabit bir yön seçilir.

## 222-225 @eda22e · Sahnede tut
Düğüm sahnenin kenarlarından (ve kutucuk sütunundan) dışarı çıkamaz.

## 253-263 @d95cc4 · Kutucuk sütunu için yer aç
Kutucuk sol sütunda açılınca graf o kadar sağa kayar. Düğümler sınıra yığılmasın diye orantılı olarak yeni alana taşınır (yerleşim bozulmaz, yalnızca sıkışır); sonra graf biraz ısıtılır ki yeni dengesini bulsun.

## 265-272 @4e6466 · Bağlantı çizgisi
Kutucukla düğüm arasındaki kesikli çizgi. Grafın içinde, düğümlerin **arkasındaki** katmana çizilir; böylece başka düğümlerin üstünden geçmez. Piksel koordinatları SVG koordinatlarına çevrilir.

## 274-281 @1ff80f · Düğümün ekrandaki yeri
Kutucuğun hangi yüksekliğe konacağı ve çizginin nereye bağlanacağı için düğümün piksel konumu ve yarıçapı.

## 283-294 @fedea4 · Çakışma bölgesi: kimler içeride?
Her döngü için bir bölge. Döngü deadlock'taysa ("sıcak"), döngüye kaynak bekleyerek takılmış deadlock'taki processler de bölgeye katılır.

## 295-303 @7011a3 · Dışbükey zarf
Her üye düğümün çevresinde 8 nokta alınır ve bütün noktaları saran en küçük dışbükey çokgen (convex hull) çizilir: düğümlerin etrafında yuvarlak köşeli bir alan. Deadlock kırmızı, deadlock'suz döngü turuncu.

## 353-359 @b7e03a · Bırakma: tıklama mı sürükleme mi?
Fare bırakıldığında sürükleme bitmiştir. Fare hiç hareket etmediyse bu bir **tıklamadır**: düğüm menüsü açılır.

## 360-369 @0284d4 · Process kaynağa bırakıldı
Process sürüklendiyse imlecin altında bir kaynak var mı diye bakılır: varsa `onRequest` çağrılır (ui.js bunu bir `acquire` isteğine çevirir). Boş alana bırakıldıysa process yalnızca oraya taşınır.

## neden: Neden kütüphane (D3) değil?
Proje hiçbir JavaScript kütüphanesi kullanmıyor: kurulum yok, internet bağlantısı gerekmiyor, her satır okunabilir. Kuvvet yerleşiminin ihtiyacımız olan kısmı (itme, yay, merkez, sürtünme, soğuma) birkaç düzine satır. Karşılığında D3'ün sunduğu hazır optimizasyonlar yok; ama en fazla on-on beş düğümlü graflarda gerek de yok.

## sunum
"Graf fizik benzetimiyle kendini yerleştiriyor: düğümler birbirini itiyor, oklar yay gibi çekiyor, sistem soğuyunca duruyor. Yeni durum gelince düğümler yerinde kalıp süzülüyor; döngünün etrafına dışbükey zarfla kırmızı bölge çiziliyor."
