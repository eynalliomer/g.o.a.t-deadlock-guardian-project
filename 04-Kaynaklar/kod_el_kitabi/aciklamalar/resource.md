# src/resource.py
Bir **kaynağı** (yazıcı, disk, kilit…) ve birimlerini temsil eder. Sistemdeki bütün kaynak hareketleri buradan geçer: **acquire** (iste/al), **release** (bırak) ve bekleme kuyruğunun hizmeti. Çok birimli kaynakları destekler: `R3`'ün 2 birimi olabilir ve iki farklı process'te birer birim bulunabilir.

## 1-2 @6846b2 · Bağımlılıklar
Process durumlarını değiştirmek için `ProcessState`, hata mesajlarında doğru Türkçe ek için `ablative` (R3'ten).

## 5-11 @eff30a · Kaynağın alanları
- `total_instances`: toplam birim sayısı (tek örnekli kaynak için 1).
- `allocation`: `{process: adet}`; kimin kaç birim tuttuğu. Anahtar process **nesnesidir**, adı değil.
- `waiting_queue`: `[(process, adet), ...]`; bekleyenler geliş sırasıyla (FIFO kuyruk).
- `event_log`: isteğe bağlı günlük; testlerde verilmeyebilir.

## 13-15 @bdf93b · Günlüğe yazma yardımcısı
Günlük verilmişse olayı ekler, verilmemişse hiçbir şey yapmaz. Alt çizgiyle başlayan ad (`_log`) "sınıfın içinde kullanılır" demektir.

## 17-23 @ce0ef7 · Dolu ve boş birim sayısı
`@property` bunları alan gibi okunur yapar (`r.available_instances`, parantezsiz). Değerler saklanmaz, her seferinde `allocation`'dan hesaplanır; böylece "boş birim" ile "tutulanlar" hiçbir zaman birbiriyle çelişemez.

## 25-27 @fd1371 · İstek: geçersiz miktar
Sıfır ya da negatif istek anlamsızdır: hata verilir, durum değişmez.

## 28-33 @c67460 · İstek: toplamdan fazla
Kaynağın toplamından fazlası **hiçbir zaman** karşılanamaz. Bu isteği kuyruğa almak, process'i sonsuza kadar bekletmek (starvation) olurdu; bu yüzden en baştan reddedilir.

## 34-39 @b7a038 · Boşta yeterli birim yoksa: bekle
Process WAITING olur ve kuyruğa eklenir. `any(p is process ...)`: aynı process kuyruğa iki kez girmesin. Günlüğe "boşta yalnızca N var" yazılır ve `False` döner (istek karşılanmadı). RAG'deki **istek oku (P → R)** tam olarak bu kuyruk kaydıdır.

## 41-45 @244b5d · Boşta varsa: ver
Birim iki tarafta birden kaydedilir: kaynağın `allocation`'ı ve process'in `held_resources`'u. Process READY olur, `True` döner. RAG'deki **atama oku (R → P)** bu kayıttır.

## 47-54 @3f7fdc · Bırakma: doğrulama
Process elinde olandan fazlasını bırakamaz. Hata mesajındaki `held` değeri kullanıcıya gerçek durumu söyler: "P1, elinde olandan (0) fazla R1 bırakamaz".

## 56-58 @01d31f · Kaynak tarafını güncelle
Adet düşülür; sıfıra inerse process `allocation`'dan tamamen silinir. Böylece "tutanlar" listesinde 0 birimli hayalet kayıt kalmaz.

## 60-62 @934ee4 · Process tarafını güncelle
Aynı işlem process'in kendi kaydında yapılır; iki taraf yine eşit kalır.

## 64-65 @19ade1 · Günlük ve kuyruk hizmeti
Bırakma günlüğe yazılır ve hemen kuyruk hizmeti çalışır: boşalan birim bekleyen varsa ona verilir. Arayüzdeki "R2 boşaldı, bekleyen P1 aldı" anı budur.

## 67-69 @8b4161 · Beklemeyi iptal et
Kurtarmada bir process sonlandırılınca, bu kaynaktaki bekleyen isteği kuyruktan çıkarılır. Liste üretimi (list comprehension) o process dışındaki herkesi tutar.

## 71-78 @35528d · Kuyruk hizmeti (FIFO)
Kuyruk baştan sona gezilir: isteği şu an sığan process'e `acquire` ile verilir; sığmayan yeni kuyruğa aktarılır. Sırayla gidildiği için önce gelen önce hizmet alır. Not: büyük bir isteği bekleyen process, arkasındaki küçük isteğin önünü kesmez; sığan herkes alır.

## 80-86 @a24356 · Okunur gösterim
Kaynağın tam fotoğrafı: toplam, boş, kimin ne tuttuğu, kimin beklediği. Hata ayıklarken kullanılır.

## neden: Bekleyen process neden hemen reddedilmiyor?
Gerçek işletim sistemlerinde kaynak doluysa istek reddedilmez, process **bloke** olur ve kaynak boşalınca devam eder. Deadlock da tam bu beklemeden doğar: bekleyenler birbirinin tuttuğunu bekler. İsteği reddetseydik deadlock hiç oluşamazdı ve simüle edecek bir şey kalmazdı.

## dikkat: Kuyruk hizmeti process'i READY yapar
`acquire` başarılı olunca process READY olur. Bizim modelimizde bekleyen process yeni istek yapamadığı için bir process aynı anda yalnızca bir kaynağı bekleyebilir; bu yüzden tek kaynağın hizmeti process'i güvenle READY yapabilir.

## sunum
"Kaynak sınıfı kimin kaç birim tuttuğunu ve kimin beklediğini tutar. İstek sığmazsa process bloke olup kuyruğa girer; biri bıraktığında kuyruk sırayla hizmet alır. RAG'deki oklar bu iki kaydın resmidir."
