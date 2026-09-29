# src/app.py
**Flask web sunucusu** (MVC'deki Controller). Tarayıcıdan gelen HTTP isteklerini motora iletir ve sonucu JSON olarak döner. Durum sunucunun belleğinde tek bir `Simulation` nesnesidir; iki arayüz (canlı arayüz ve eski `/pano`) aynı nesneyi paylaşır.

## 1-11 @e6a4e7 · Adres haritası
Üç tür adres: `/` canlı arayüzün HTML sayfası, `/pano` 9. haftanın JavaScript'siz dashboard'u, `/api/...` JSON uç noktaları. Port 5050'nin gerekçesi de burada yazılı.

## 12-19 @5caa36 · Bağımlılıklar
Flask'tan: uygulama nesnesi, sözlüğü JSON cevaba çeviren `jsonify`, eski dashboard için `redirect`, gelen isteği okumak için `request`. Projeden: JSON görünümü, eski dashboard, motor ve hata açıklaması.

## 21-24 @35dfdf · Sabitler
- `SCENARIO_DIR`: bu dosyanın iki üst klasöründeki `scenarios/`; sunucu nereden çalıştırılırsa çalıştırılsın doğru klasörü bulur.
- `DEFAULT_SCENARIO`: açılışta Hikâye 1.
- `EMPTY`: "Boş sistem" düğmesinin başlangıç verisi.
- `ERRORS`: motorun kullanıcı hatası sayılan istisnaları; bunlar 400 cevabına çevrilir, sunucu çökmez.

## 27-28 @ee56fa · Senaryo listesi
Klasördeki `.json` dosyaları, alfabetik.

## 31-34 @b71da7 · Uygulama fabrikası
`create_app` her çağrıda yeni bir Flask uygulaması ve yeni bir durum üretir (testler her testte temiz bir uygulama alır). Durum sözlüğü (`state`) aşağıdaki bütün rota fonksiyonlarının ortak değişkenidir (closure). Tek kullanıcılı yerel demo için bellek yeterli; veritabanı yok.

## 36-43 @89f94e · Senaryo yükleme ve sıfırlama
Yalnızca `scenarios/` içindeki dosya adları kabul edilir: `../README.md` gibi bir adla klasör dışına çıkılamaz (testte var). Sıfırlama, aynı senaryo verisinden yeni bir simülasyon kurmaktır.

## 45-49 @5e9a2a · Canlı arayüz sayfası
`/` adresi `src/static/canli/index.html`'i gönderir. JavaScript ve CSS dosyaları Flask'ın `/static/...` adresinden kendiliğinden sunulur.

## 51-57 @f5a97a · api(): bütün JSON uç noktalarının ortak kalıbı
Her uç nokta bir "eylem" fonksiyonu verir. Eylem çalışır; motor `ValueError` gibi bir hata fırlatırsa **durum değişmemiştir** (motor önce doğrular) ve cevap **400** + hata mesajı + açıklama kutucuğu olur. Başarılıysa motorun yeni durumunun tamamı JSON olarak döner: tarayıcı her cevaptan sonra her şeyi yeniden çizer.

## 59-63 @efc657 · İstek gövdesi
Gövde bir JSON nesnesi (sözlük) olmalı. `silent=True`: bozuk JSON'da Flask'ın kendi hatası yerine `None` döner ve anlaşılır bir mesaj verilir.

## 65-75 @80bc98 · Durum, senaryolar, yükleme
`GET /api/state`: hiçbir şey yapmayan eylemle mevcut durum. `GET /api/scenarios`: dosya listesi. `POST /api/load`: gövdedeki senaryoyu yükle.

## 77-82 @5294ca · Boş sistem
Serbest modda sıfırdan başlamak için kaynaksız, processsiz, olaysız bir simülasyon.

## 84-102 @26356a · Adım, geri al, sıfırla, geçmişe git, kurtarma seçeneği
Her biri motorun tek bir yöntemine karşılık gelir. `<int:n>` adresin bir parçasını tam sayı olarak okur: `/api/goto/3`, `/api/option/0`. Geçersiz bir adım ya da seçenek numarası motorda hata verir ve 400 döner.

## 104-115 @cf029a · Elle eylem
Serbest moddaki sürükle-bırak ve menü eylemleri. Gövde doğrulanır: nesne olmalı, birim sayısı tam sayı olmalı (`"2"` ya da `true` reddedilir). Gövde olduğu gibi motora gider; Banker's koruması açıksa içinde `"guard": true` vardır. Hata olursa açıklama kutucuğu, eylemdeki process'e bağlansın diye gövde `api()`'ye verilir.

## 117-119 @ede071 · Hikâye listesi
Anlatım modunun döndürdüğü üç hikâye ve perde dosyaları.

## neden: Neden her cevapta bütün durum?
Tarayıcıya yalnızca "ne değişti" bilgisini göndermek daha az veri demekti, ama tarayıcı bu değişiklikleri kendi kopyasına doğru uygulamak zorunda kalırdı: iki yerde tutulan durum er geç birbirinden ayrılır. Her cevapta bütün durum gönderilince tarayıcı hiçbir şey hatırlamak zorunda değildir: gelen durumu çizer. Durum birkaç kilobayttır; fark hissedilmez.

## sunum
"Flask sunucusu yalnızca bir aracı: gelen isteği motora iletiyor, motor hata verirse durum değişmeden 400 ve açıklama dönüyor, başarılıysa bütün durumu JSON olarak gönderiyor. Algoritma burada çalışmıyor."
