# src/recovery.py
Deadlock tespit edildikten sonra **kurtarma** (Silberschatz 8.8). Kitaptaki iki yol da uygulanır:
- **Sonlandırma** (terminate): kurban process öldürülür, bütün kaynakları serbest kalır.
- **Kaynak geri alma** (preempt): kurbanın tek bir kaynağı zorla alınır; process yaşamaya devam eder, o kaynağı sonra yeniden ister (rollback).

Hangi process'in kurban seçileceği bir **maliyet formülüyle** belirlenir. Kurtarma **birer birer** yapılır: en ucuz seçenek uygulanır, tespit yeniden çalışır, deadlock hâlâ varsa bir sonraki seçenek uygulanır.

## 1-9 @414b83 · Maliyet formülü
**maliyet = öncelik × 10 − serbest bırakılan birim × 2 + kurban seçilme sayısı × 5**. Üç terimin her birinin gerekçesi yazılı: önemli process korunur; çok birim açan seçenek deadlock'u çözme ihtimali yüksek olduğu için ucuzdur; sık kurban edilen pahalılaşır (starvation önlenir). Eşitlikte geri alma önce gelir: kimse gereksiz yere öldürülmez.

## 10-13 @78580b · Bağımlılıklar
Seçenekleri yalnızca deadlock'taki processler için üretmek üzere `detect_deadlock`; sonlandırılan process'i işaretlemek için `ProcessState`.

## 15-17 @315fbc · Ağırlıklar
Formülün katsayıları adlandırılmış sabitler: değiştirmek tek satır, okuması kolay.

## 20-23 @87ff11 · Maliyet hesabı
Formülün kod hâli. Final demo 6. adımda P1'i sonlandırmak: öncelik 1 × 10 − 2 birim × 2 + 0 × 5 = **6**; P2'yi sonlandırmak: 10 − 1 × 2 = **8**. En ucuz P1.

## 26-32 @96e759 · Seçenek kaydı
Bir kurtarma seçeneği: türü, kurban process, (geri almada) kaynak, maliyeti ve serbest kalacak birim sayısı. `object | None`: sonlandırmada kaynak yoktur.

## 34-37 @de29af · Ekrandaki ad
Arayüzdeki kart ve düğmelerde görünen metin: "Sonlandır: P1" ya da "Geri al: R1, sahibi P1".

## 40-45 @1faf48 · Seçenek üretme
Serbest kalacak birim: sonlandırmada process'in tuttuğu **bütün** birimler, geri almada yalnızca **o kaynaktaki** birimler. Maliyet buradan hesaplanıp seçeneğe yazılır.

## 48-52 @1091f6 · Bütün seçenekler: hazırlık
Önce deadlock'takiler bulunur (deadlock yoksa liste boş döner ve kurtarma hiçbir şey yapmaz). `by_name`: kaynağa adından tek adımda ulaşmak için sözlük.

## 53-59 @2b1285 · Her kurban adayı için
Deadlock'taki her process için bir "sonlandır" seçeneği ve tuttuğu her kaynak için bir "geri al" seçeneği. Ama geri alma yalnızca o kaynağı **birisi bekliyorsa** eklenir: kimsenin beklemediği bir kaynağı almak zinciri kırmaz, boşuna kurban eder.

## 61-63 @e92689 · Sıralama
Önce maliyete göre; eşitlikte geri alma (0) sonlandırmadan (1) önce; sonra ad sırasına göre. Son iki ölçüt sonucu **deterministik** yapar: aynı durumda hep aynı seçenek önerilir (testler ve anlatım için şart). Hikâye 1'de dört seçeneğin de maliyeti 8'dir; kural gereği "Geri al: R1, sahibi P1" seçilir.

## 66-69 @8f8fb1 · Sonlandırma: önce kuyruktan çık
Kurbanın bütün bekleyen istekleri iptal edilir. Sıra önemli: önce kuyruktan çıkılmazsa, kurbanın bıraktığı kaynak kuyruk hizmetiyle yine kurbana verilebilirdi.

## 70-75 @cecbce · Sonlandırma: her şeyi bırak
Tuttuğu her kaynak bırakılır; `release` kuyruk hizmetini çalıştırdığı için boşalan birimler bekleyenlere hemen dağıtılır. Process TERMINATED olur, kurban sayısı artar.

## 78-83 @afd84c · Geri alma
Kaynaktaki bütün birimleri bırakılır (bekleyene geçer), kurban sayısı artar. Process başka bir kaynağı hâlâ bekliyorsa WAITING kalır, beklemiyorsa READY olur. Geri alınan kaynağı daha sonra yeniden istemesi gerekir (Hikâye 1'de P1 R1'i yeniden ister).

## 86-90 @06f72a · Seçeneği uygula
Türüne göre doğru fonksiyonu çağırır. Motor, arayüzdeki bir karta tıklandığında bunu kullanır.

## 93-97 @d20b8c · Otomatik kurtarma
Senaryodaki `recover` olayı ve "Otomatik kurtar" düğmesi bunu çağırır. `on_apply` isteğe bağlı bir geri çağırmadır: motor her seçeneği uygulanmadan hemen önce olay günlüğüne yazar, böylece günlükteki sıra gerçek sırayla aynı olur.

## 98-106 @dc5942 · En ucuzu uygula, tekrar bak
Döngü: seçenekler yeniden hesaplanır; boşsa (deadlock kalmadı) uygulananlar listesi döner. Değilse en ucuzu uygulanır ve listeye eklenir. Her turda tespit yeniden çalıştığı için gereğinden fazla kurban seçilmez: ilk kurban zinciri kırdıysa döngü orada biter.

## neden: Neden hepsini birden değil, birer birer?
Kitap iki yol sayar: deadlock'taki herkesi birden sonlandırmak (kesin ama pahalı) ya da birer birer sonlandırıp her seferinde tespiti tekrarlamak (ucuz ama daha çok hesap). Simülasyonda hesap ucuz, kurban pahalı; ekip 8. haftada birer birer yolu ve kaynak geri almayı birlikte seçti.

## sunum
"Kurtarmada iki seçenek var: process'i sonlandırmak ya da tek bir kaynağını geri almak. Her seçeneğin maliyeti öncelik×10 − serbest birim×2 + kurban sayısı×5; en ucuzu uygulanıyor, tespit tekrar çalışıyor, deadlock bitene kadar."
