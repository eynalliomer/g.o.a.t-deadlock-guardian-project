# src/static/canli/ui.js
Arayüzün **beyni**: modlar (Anlatım, Serbest), hikâye oynatma ve tempo, kutucukların ne zaman hangi düğmelerle gösterileceği, şerit, kontroller, düğüm menüsü ve klavye. Kendi başına hiçbir şey hesaplamaz: her eylem sunucuya gider, dönen yeni durum her şeyi yeniden çizer. Bu bölümde dosyanın ilk yarısı (durum ve oynatma mantığı) satır satır anlatılır; kalan kısım (şerit, düğmeler, menüler, tema, klavye, başlangıç) aynı kalıbı izleyen doğrudan DOM kodudur.

## 1-8 @baa6de · Arayüzün durumu
Tarayıcı yalnızca **görünüm** bilgisini tutar: mod, sunucudan gelen son durum, açık sekme, oynatılıyor mu, zamanlayıcı, hikâye listesi, koruma anahtarı, kapatılan kutucuk ve son hata. Sistemin asıl durumu sunucudadır. `STEP_MS`: sıradan adımlar arası 4 saniye (kullanıcı denemesinden sonra 2,5'ten yükseltildi).

## 10-20 @c56373 · Graf ve kutucuk katmanı
Graf görünümü üç geri çağrıyla kurulur: sürükle-bırakta istek (yalnızca serbest modda; bu durumda koruma ayarı `act` içinde eklenir), düğüme tıklayınca menü ve her çizim karesinde kutucuğun yeniden konumlanması. `callouts` önce `null` tanımlanır, çünkü graf kurulurken ilk çizimde henüz yoktur.

## 22-34 @986e2c · refresh: her şeyin kalbi
Bütün sunucu çağrıları buradan geçer. Bekleyen zamanlayıcı iptal edilir, cevap beklenir. Hata gelirse durum **değişmemiştir**: açıklama kutucuğu (ör. "Olmaz: P2 şu an bir kaynağı bekliyor") gösterilir ve çıkılır. Başarılıysa yeni durum saklanır ve her şey yeniden çizilir.

## 35-38 @398748 · act: elle eylem
Koruma anahtarı açıksa istek gövdesine `guard: true` eklenir (`...body` gövdeyi kopyalar, orijinal değişmez). Gerisini sunucu ve motor yapar.

## 40-54 @c17589 · render: yeni durumu çiz
Sırayla: graf, risk nabzı (noktaya tıklamak o adıma döner), doluluk ya da matris sekmesi, risk rozeti, hikâye etiketi, şerit, kontroller, kutucuk ve son olarak bir sonraki adımın zamanlanması. Her çizim yalnızca `ui.state`'e bakar: aynı durum hep aynı ekranı üretir.

## 56-65 @547f0d · Hikâye etiketi
Açık senaryonun hangi hikâyeye ait olduğu, hikâye listesindeki perde dosyalarından bulunur: "Hikâye 2/3 · Banker's uyarısı · Perde 1: Ne oldu?".

## 66-70 @c0b5e6 · Sıradaki hikâye
Hikâyeler döngü hâlinde döner: 1 → 2 → 3 → 1. `((i % n) + n) % n` negatif sayıda da doğru kalanı verir; hikâye dışı bir senaryodayken (`-1`) sıradaki hikâye ilk hikâyedir.

## 72-76 @0185df · Kart bekliyor mu?
Otomatik ilerleme üç durumda durur: henüz hiç adım yok (giriş kartı), senaryo bitti (perde sonu kartı) ya da açıklama `pause` diyor (UNSAFE, deadlock, kurtarma, red…). Hepsinde kullanıcı "Devam ▶" demeli.

## 77-81 @8f16e6 · Tempo
Anlatımda oynatılıyorsa ve kart beklemiyorsa, 4 saniye sonra bir adım daha. `setTimeout` tek seferliktir; her yeni durum geldiğinde `render` onu yeniden kurar. Böylece tempo her zaman **son** duruma göre karar verir.

## 82-89 @fe6c17 · Devam
Sıradaki olay varsa bir adım; perde bittiyse sonraki perde yüklenir; hikâye bittiyse sıradaki hikâye.

## 90-100 @e7917a · Oynat, duraklat, kurtar
Oynat: kart bekliyorsa Devam gibi davranır, değilse hemen bir adım atar ve tempoyu başlatır. Duraklat: zamanlayıcıyı iptal eder. Kurtarma seçeneği: anlatımda seçenekten sonra oynatma sürer.

## 102-107 @e8df03 · Kutucuk: hangisi?
Hata varsa önce o; değilse moda göre anlatım ya da serbest kutucuğu.

## 109-115 @49ad20 · Anlatım: giriş kartı
Henüz adım yoksa ortalanmış giriş kartı: hikâye adı, perde ve senaryonun kısa açıklaması, "▶ Oynat" düğmesi.

## 116-121 @ab2d0b · Anlatım: perde sonu kartı
Senaryo bitti ve açıklama "bitiş" ise ortalanmış ders kartı: senaryodaki `lesson` cümlesi. Perde 1'de düğme "Perde 2: Nasıl önlerdik? ▶", Perde 2'de "Sıradaki hikâye ▶".

## 122-128 @c62f32 · Anlatım: deadlock kartı
Birincil düğme önerilen (en ucuz) kurtarma: "Devam ▶ Geri al: R1, sahibi P1 · 8". Yanında en fazla üç alternatif seçenek. Önerilenden farklı bir seçeneğe tıklamak, hikâyenin farklı bir sonla sürmesini sağlar (motor bu seçimi senaryonun `recover` olayının yerine koyar).

## 129-131 @ae4d09 · Anlatım: diğer kutucuklar
`pause` diyen açıklama "Devam ▶" düğmeli büyük kart; diğerleri küçük balon. Oynatılıyorsa balonun altında 4 saniyelik geri sayım çizgisi.

## 133-139 @5b153c · Serbest: ipucu
Henüz adım yokken ne yapılacağını söyleyen küçük balon.

## 140-141 @21a62a · Serbest: kapatılan kutucuk
"Tamam" ya da "Kapat" ile kapatılan kutucuk, aynı adım için tekrar açılmaz (yeni bir eylem gelene kadar).

## 142-148 @6003d5 · Serbest: deadlock kartı
Bütün seçenekler (en fazla dört) maliyetleriyle; önerilen ★ ve yeşil çerçeveyle. "Kapat" kutucuğu kaldırır, deadlock sürer: kullanıcı başka bir şey deneyebilir.

## 149-151 @1246ee · Serbest: diğerleri
Önemli açıklamalar (UNSAFE, red, kurtarma) "Tamam" düğmeli kart; sıradan adımlar küçük balon.

## neden: Tempo neden setTimeout ile, setInterval değil?
İlk sürümde `setInterval` her 2,5 saniyede bir adım atıyordu; kritik bir anda durmak için aralığın ayrıca yakalanıp durdurulması gerekiyordu. Şimdi her durum geldiğinde "bir sonraki adım gerekli mi?" sorusu yeniden soruluyor: kart bekliyorsa zamanlayıcı hiç kurulmuyor. Karar tek yerde ve her zaman güncel duruma göre.

## sunum
"ui.js arayüzün beyni ama hiçbir şey hesaplamıyor: her eylemi sunucuya gönderiyor, dönen durumu çiziyor. Anlatımda sıradan adımlar 4 saniyede kendiliğinden geçiyor; açıklama 'dur' diyorsa kart Devam'ı bekliyor."
