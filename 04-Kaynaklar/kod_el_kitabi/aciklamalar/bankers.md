# src/bankers.py
**Banker's Algorithm** (Silberschatz 8.6.3): deadlock'tan **kaçınma** (avoidance). Her process en fazla ne isteyeceğini (**Max**) baştan bildirir. Sistem bir isteği vermeden önce şunu sorar: "Bu isteği verirsem, herkesin sırayla bitebileceği bir sıra hâlâ var mı?" Varsa durum **SAFE**, yoksa **UNSAFE**.

UNSAFE henüz deadlock değildir, ama deadlock'un kapısı açılmıştır (Hikâye 2'de uyarı deadlock'tan iki adım önce gelir). Projede Banker's iki şekilde kullanılır: uyarı olarak (risk seviyesi HIGH) ve koruma açıksa **reddetme** olarak (motordaki `guard`).

## 1-4 @443ba5 · Modül açıklaması
Bütün tablolar iç içe sözlüktür: `maximum["P1"]["R2"] == 1`. Kitaptaki matrislerin (Max, Allocation, Need) satırları process, sütunları kaynaktır; sözlük kullanınca adlarla erişilir, sıra numarası karıştırılmaz.

## 5-8 @baf31f · Bağımlılıklar
`run_to_completion` tespit algoritmasıyla paylaşılan Work/Finish döngüsüdür (bkz. `detection.py`). `ProcessState` sonlandırılmış processleri ayıklamak için.

## 11-16 @c6392a · Need = Max − Allocation
Her process için, her kaynaktan **daha kaç birim isteyebileceği**. Örnek: P1'in Max'ı R2 için 1, elinde R2 yok → Need 1. İç içe sözlük üretimi (comprehension) iki `for` döngüsünü tek ifadede yazar; process hiçbir şey tutmuyorsa `allocation.get(p, {})` boş sözlük verir, `.get(r, 0)` sıfır.

## 19-26 @17c1aa · Güvenlik algoritması (8.6.3.1)
Need hesaplanır, herkes "bitmedi" başlar ve ortak döngü çalışır: Work'e (boştaki) sığan Need'e sahip process bitmiş sayılır ve tuttuklarını geri verir. Bitemeyen varsa (`stuck`) durum güvensizdir, sıra boş döner; yoksa güvenli ve bitiş sırası **güvenli sıradır**.

## 29-32 @29c57a · İsteğin kararı
Üç olası cevap: **SAFE** (verilebilir), **UNSAFE** (verilirse güvenli sıra kalmaz), **WAIT** (zaten boşta yeterli birim yok, process beklemek zorunda). SAFE ise o sıra da taşınır; arayüzdeki "SAFE: herkes hâlâ bitebilir" yazısı buradan.

## 35-37 @9bcd40 · Kaynak isteği algoritması (8.6.3.2)
Bir isteği **gerçekleştirmeden** değerlendirir: girdileri değiştirmez. `request` `{"R2": 1}` gibi bir sözlüktür; önce istekte bulunan process'in Need'i hesaplanır.

## 39-44 @48f336 · Kural 1: Max aşılamaz
Process baştan söz verdiğinden fazlasını isteyemez: istek > Need ise hata. Banker's'ın bütün garantisi bu söze dayanır; aşılırsa hesaplar anlamsız olur.

## 46-48 @b64c40 · Kural 2: boşta yoksa bekle
Boşta yeterli birim yoksa istek güvenli olsa bile şu an verilemez: WAIT. Bu kontrol güvenlikten önce gelir, çünkü olmayan birimi "vermiş gibi yapmak" anlamsız olurdu.

## 50-55 @10528c · Kural 3: vermiş gibi yap
İsteğin verildiği **varsayımsal** durum kurulur: boştakinden düşülür, process'in tuttuklarına eklenir. Tablolar kopyalanır (`dict(held)`), gerçek durum hiç değişmez.

## 57-58 @377c2c · Varsayımsal durum güvenli mi?
Güvenlik algoritması varsayımsal durumda çalışır. Güvenliyse SAFE (ve güvenli sıra), değilse UNSAFE.

## 61-68 @65c452 · Nesnelerden tablolara
Buraya kadarki fonksiyonlar yalnızca sözlüklerle çalışır (kitaptaki gibi, test etmesi kolay). `system_state`, simülasyonun `Process`/`Resource` nesnelerini bu tablolara çevirir.

## 69-71 @4e36f1 · Banker's ne zaman uygulanamaz?
Sonlandırılmış processler çıkarılır (artık istek yapmayacaklar). Kalanlardan biri bile Max bildirmemişse Banker's hesaplanamaz: `None` döner ve sistem yalnızca tespitle çalışır (Hikâye 1 ve 3 böyle).

## 72-76 @45d6d0 · Available, Max, Allocation
Boştakiler kaynaklardan, tutulanlar process'lerden okunur. Max'ta adı geçmeyen kaynak için Max 0 sayılır: process o kaynağı hiç isteyemez demektir.

## 79-82 @4c11a0 · Şu anki durum güvenli mi?
Risk modülü ve arayüz her adımda bunu sorar. `is_safe(*state)`: üçlü tablo tek tek argüman olarak açılır.

## 85-90 @5cc6e5 · Acquire öncesi değerlendirme
Motor her `acquire`'dan **önce** bunu çağırır. Banker's uygulanamıyorsa `None`; uygulanıyorsa SAFE/UNSAFE/WAIT kararı. Koruma açıksa motor UNSAFE kararında isteği reddeder.

## 93-100 @5b9584 · Okunur metin
Konsol aracı ve eski dashboard için üç durum: analiz yok, güvenli (ve sırası), güvensiz.

## neden: Banker's neden varsayılan olarak yalnızca uyarıyor?
Projenin amacı deadlock'u **göstermek**, tespit etmek ve kurtarmak. Banker's baştan her güvensiz isteği reddetseydi deadlock hiç oluşmaz, tespit ve kurtarma hiç görünmezdi. Bu yüzden varsayılan davranış "uyar ama ver"; kaçınmayı göstermek için koruma anahtarı (ve Hikâye 2, Perde 2) ayrıca eklendi. Aynı algoritma iki davranışı da destekliyor.

## sunum
"Banker's her isteği vermeden önce 'bu isteği verirsem herkes sırayla bitebilir mi?' diye bakıyor. Need = Max − Allocation; Work'e sığan process bitmiş sayılıp kaynaklarını geri veriyor. Kimse bitemiyorsa istek UNSAFE."
