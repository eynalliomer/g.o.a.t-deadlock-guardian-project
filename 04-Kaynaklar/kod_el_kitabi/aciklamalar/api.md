# src/api.py
Motorun durumunu tarayıcının **çizebileceği** tek bir JSON sözlüğüne çevirir. Hiçbir algoritma çalıştırmaz; soruyu değiştirir: "sistemin durumu ne?" yerine "tarayıcı neyi, hangi renkte çizecek?". Düğümlerin çakışma grubu, okların döngüde olup olmadığı, bekleme matrisi, risk seyri, kurtarma seçenekleri, kutucuk açıklaması ve hikâye bilgisi burada hazırlanır.

## 1-6 @812ffb · Modülün görevi
Algoritmalar motordan gelir; bu modül yalnızca görünümü hazırlar.

## 7-12 @046475 · Bağımlılıklar
Hikâye dosyalarını okumak için `json`/`os`; "Sıradaki: …" metni için eski dashboard'daki `describe_event`; kutucuk için `explain_step`; grup için `ProcessState`.

## 14-15 @bf74be · Hikâyeler
Anlatımın sırayla açtığı üç hikâyenin Perde 1 dosyaları. Perde 2 her dosyanın `next` alanındadır.

## 18-20 @a9c2fe · Döngüdeki ok çiftleri
`['R1', 'P1', 'R2', 'P2']` döngüsünden `{(R1,P1), (P1,R2), (R2,P2), (P2,R1)}` çiftleri: sonuncudan başa dönüş `% len(c)` ile eklenir. Bir okun döngüde olup olmadığı bu kümede tek adımda aranır; döngü okları kırmızı çizilir.

## 23-31 @18f8da · Çakışma grubu
Her process dört gruptan birine girer ve ekranda rengini buradan alır: sonlandı (gri), deadlock (kırmızı), bekliyor (turuncu), serbest (yeşil). Sıra önemli: deadlock'taki bir process aynı zamanda WAITING'dir; deadlock önce kontrol edildiği için kırmızı görünür.

## 34-37 @62f803 · Bekleme matrisi: kim kimi bekliyor?
Sağ paneldeki matris. "Pi, Pj'nin tuttuğu bir kaynağı bekliyor" ilişkisi (kitaptaki **wait-for graph**). İki process aynı döngüdeyse hücre "cycle" (kırmızı), değilse "wait" (turuncu).

## 39-48 @3c6f11 · Matrisi doldur
Her kaynağın her bekleyeni için, o kaynağı tutan her process bir hücre olur (kendi kendini bekleme atlanır). Bir çift hem döngüde hem dışında görünebilir; "cycle" bir kez yazıldıysa "wait" ile ezilmez.

## 51-59 @f0ab3e · Risk seyri
Risk nabzı grafiği ve hikâye şeridinin verisi: başlangıç (adım 0) ve her adım için seviye, boştaki birim, başlık, deadlock mı, kurtarma mı, red mi. Nabızdaki kırmızı nokta, yeşil elmas ve şeritteki 🛡 bu bayraklardan gelir.

## 62-67 @e5f371 · serialize: analiz
Anlık analiz bir kez alınır; döngüler, döngü çiftleri ve deadlock kümesi hazırlanır.

## 69-76 @ecf6e6 · Processler
Her process için ad, durum, elindekiler, Max, **Need** (Max − elindeki; Max yoksa `None`), öncelik ve grup. Düğüme tıklayınca açılan menüdeki bilgiler bunlardır.

## 78-82 @274bd8 · Kaynaklar
Toplam ve boş birim, kimin kaç birim tuttuğu, kuyruk. Nesneler yerine adlar: JSON yalnızca metin ve sayı taşıyabilir.

## 83-88 @cfa467 · Oklar
Her atama bir `assign` oku (R → P), her bekleme bir `request` oku (P → R); miktar ve döngüde olup olmadığı ile. Tarayıcı okları bu listeden çizer.

## 90-95 @ff2fb8 · Son adım
Son adımın özeti: başlık, Banker's kararı, senaryo notu, uygulanan kurtarmalar, red bayrağı.

## 97-103 @7abd38 · Cevap: genel bilgiler
Senaryo adı ve açıklaması, imleç, olay sayısı, geçmiş uzunluğu ve sıradaki olayın okunur metni ("P2, R1'den 1 birim istiyor").

## 104-118 @75c6d1 · Cevap: çizilecek her şey
Düğümler, oklar, döngüler, deadlock'takiler, bekleme matrisi, risk, Banker's güvenliği (`safe`, `sequence`), kurtarma seçenekleri (arayüzdeki düğmeler), risk seyri, son adım, **açıklama kutucuğu** ve **hikâye bilgisi**. Tarayıcının ihtiyaç duyduğu her şey bu tek sözlükte.

## 121-127 @e99e95 · Hikâye bilgisi
Senaryo dosyasında `story` alanı varsa: hikâye adı, perde no ve başlığı, sonraki perde, ders cümlesi, koruma bayrağı. Anlatımdaki giriş ve perde sonu kartları bunlardan kurulur. Hikâye olmayan senaryolarda `None`.

## 130-137 @7fdac6 · Hikâye listesi
Üç hikâyenin adı ve perde dosyaları (`[Perde 1, Perde 2]`). Tarayıcı, açık olan senaryonun hangi hikâyeye ait olduğunu bu listeden bulur ve "Sıradaki hikâye" düğmesi bir sonrakini açar.

## sunum
"api.py bir çevirmen: motorun durumunu tarayıcının çizeceği tek bir JSON sözlüğüne çeviriyor: düğüm renkleri, döngüdeki oklar, bekleme matrisi, risk seyri ve kutucuk metni hazır geliyor."
