# src/static/canli/callout.js
Anlatım **kutucuklarını** çizer. Sunucudan gelen açıklamayı (`explain`) bir HTML kutusuna çevirir, sahnenin sol sütununa yerleştirir ve grafikteki ilgili düğüme ince bir çizgiyle bağlar. Üç biçim vardır: küçük balon (sıradan adım), büyük kart (kritik an; "Devam ▶" bekler) ve ortalanmış kart (hikâye girişi, perde sonu).

## 1-5 @1bdbbe · Üç kutucuk biçimi
Dosyanın özeti: hangi durumda hangi biçim ve kutucukların neden sol sütunda durduğu (grafiği örtmesin diye graf sağa kayar).

## 6-10 @4c28fd · Modül kalıbı ve sabitler
`(function () { ... })()`: hemen çalışan fonksiyon; içindeki değişkenler dışarı sızmaz, dışarıya yalnızca `DG` nesnesine eklenenler açılır (proje hiçbir kütüphane ya da paketleyici kullanmıyor, bu kalıp modül yerine geçiyor). Tür başına ikonlar ve yerleşim ölçüleri.

## 12-18 @f9dbb4 · Eleman oluşturma yardımcısı
Etiket, sınıf, metin ve ebeveynle tek satırda HTML elemanı üretir. Metin her zaman `textContent` ile yazılır: gelen metin HTML olarak **yorumlanmaz**, dolayısıyla bir process adı ya da hata mesajı sayfaya kod sokamaz.

## 20-22 @3d4ebb · Çip deseni
Düzenli ifade metni `P1`, `R2` gibi adlarda ve `→` okunda böler; ayırıcılar parantez içinde olduğu için sonuç listesinde kalır.

## 23-36 @69952a · Zengin metin: adlar renkli çip olur
Her parça sırayla eklenir: ok ise renkli ok, ad ise grafikteki kimlik rengini taşıyan bir "çip" (renk CSS değişkeni `--chip` ile verilir), değilse düz metin. Kutucuğu okumadan, rengine bakarak grafikteki düğümle eşleştirmek mümkün olur.

## 38-45 @a8d6cf · Callouts sınıfı
Katman (sahnenin üstündeki HTML alanı) ve graf görünümü (`RagView`) ile kurulur. O an tek bir kutucuk vardır: `box`; bağlı olduğu düğüm: `target`.

## 47-54 @9761bf · Temizle
Kutucuğu kaldırır; sol sütun ayrılmışsa grafı eski genişliğine döndürür ve bağlantı çizgisini siler.

## 56-62 @d3c138 · Göster: sınıflar
Önce eskisi temizlenir. Türün rengi `k-<tür>` sınıfından gelir; `pause` ya da düğme varsa büyük kart, `center` varsa ortalanmış kart.

## 63-71 @1bb9ac · Göster: içerik
İkon ve başlık, üst etiket (hikâye/perde), "neden" satırları, 🎙 anlatıcı notu ve 💡 ipucu; hepsi zengin metinle (çipli).

## 72-78 @9b3e23 · Göster: düğmeler
Her eylem bir düğme: "Devam ▶", kurtarma seçenekleri, "Tamam". `primary` turuncu, `best` (önerilen) yeşil çerçeveli.

## 79-83 @47a1d9 · Geri sayım çizgisi
Anlatım kendiliğinden ilerlerken kutucuğun altında incelen bir çizgi: sıradaki adıma ne kadar kaldığını gösterir. Süre CSS animasyonuna verilir; hareket azaltma ayarı açıkken çizgi hiç gösterilmez.

## 84-89 @09f0fd · Göster: yerleşim
Kutucuk ortalanmış değilse sol sütuna yerleşir ve graf `setInset` ile sütun kadar sağa kaydırılır; sonra konum hesaplanır.

## 91-101 @315699 · Konumla: ortalanmış kart
Grafiğin her karesinde çağrılır: düğüm kaydıkça kutucuk ve çizgi de kayar. Ortalanmış kart sahnenin ortasına konur ve çizgisi olmaz.

## 102-108 @e19f72 · Konumla: sol sütunda düğümün hizası
Kutucuk düğümle aynı yükseklikte durur, ama sahnenin üstünden ya da altından taşamaz (`Math.max`/`Math.min` ile sıkıştırılır). Bağlı düğüm yoksa çizgi çizilmez.

## 109-111 @760c50 · Bağlantı çizgisi
Çizgi düğümün sol kenarından kutucuğun sağ kenarına, kutucuğun köşelerine taşmayacak bir yüksekliğe gider. Çizgiyi graf kendi içinde, düğümlerin **arkasındaki** katmana çizer (`drawLink`): başka bir düğümün üstünden geçmez.

## 112-115 @be9de0 · Dışarı aç
Sınıf `DG.Callouts` adıyla açılır; `ui.js` onu kullanır.

## neden: Kutucuk neden düğümün yanında değil de sol sütunda?
İlk sürümde balon düğümün hemen yanına konuyordu ve komşu düğümleri örtüyordu (ekran görüntüsüyle yapılan kontrolde görüldü). Sol sütun + çizgi, hem grafiği tamamen açık bırakıyor hem de "bu kutucuk hangi düğüm hakkında?" sorusunu çizgiyle cevaplıyor.

## sunum
"Kutucuk sunucudan gelen açıklamayı sol sütunda gösterip düğüme çizgiyle bağlıyor; metindeki P1, R2 gibi adlar grafikteki renkleriyle çip oluyor, kritik anlarda Devam düğmesi bekliyor."
