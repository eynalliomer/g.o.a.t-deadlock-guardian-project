# src/engine.py
**Simülasyon motoru**: projenin bütün parçalarını birleştiren tek sınıf (`Simulation`). Durumu tutar (kaynaklar, processler, geçmiş), eylemleri uygular (iste, bırak, kurtar, ekle), her adımdan sonra analiz eder (tespit, Banker's, risk, kurtarma seçenekleri). Ekranı hiç bilmez: konsol aracı, eski dashboard ve canlı arayüz aynı motoru kullanır. MVC'deki **Model** budur.

Tasarımın merkezinde **event sourcing** vardır: durum, "başlangıç senaryosu + o ana kadar uygulanan eylemlerin listesi"dir. Geri almak ya da geçmişte bir adıma gitmek, eylemleri baştan yeniden oynatmaktır.

## 1-7 @fd934e · Tasarımın özeti
Modülün en önemli fikri docstring'de: motor ekranı bilmez; geri al, son eylem hariç hepsini yeniden oynatmaktır. Bu, simülasyon **deterministik** olduğu için doğrudur: aynı eylemler hep aynı durumu üretir (rastgelelik yok).

## 8-19 @2c7fbe · Bağımlılıklar
Motor, çekirdek modüllerin hepsini kullanan tek yerdir: Banker's (değerlendirme ve güvenlik), tespit, olay günlüğü, process ve kaynak sınıfları, kurtarma, risk ve Türkçe ek yardımcısı.

## 21-22 @563415 · İzin verilen eylemler ve ad kuralı
Yalnızca bu yedi eylem kabul edilir; başka bir `action` hata verir. Düğüm adları tarayıcıda HTML'e yazıldığı için yalnızca harf, rakam, `_` ve `-` içerebilir ve en çok 12 karakterdir: `<b>x</b>` gibi bir ad reddedilir (testte var).

## 25-30 @7d188a · Senaryoda bildirilen processler
Senaryonun `processes` bölümündeki processler (Max ve öncelikleriyle) en baştan sisteme eklenir. Bölüm yoksa boş sözlük: processler ilk istekleriyle ortaya çıkar (bkz. `_get_process`).

## 33-43 @2f6463 · Step: bir adımın kaydı
Geçmişteki her adım: başlığı ("4. P2, R1'den 1 birim istiyor"), eylemin kendisi, senaryodan mı elle mi geldiği, adımdan sonraki risk, Banker's kararı, uygulanan kurtarmalar, boştaki birim sayısı (risk nabzındaki kesikli çizgi) ve Banker's korumasıyla reddedilip reddedilmediği.

## 46-52 @a1f434 · Analysis: anlık analiz
Bir anın bütün analizleri tek pakette: tespit raporu, Banker's güvenliği, risk ve kurtarma seçenekleri. Arayüz her durumda bunu ister.

## 55-58 @c10e82 · Simülasyonu kur
Senaryo verisi (JSON'dan okunmuş sözlük) saklanır ve durum sıfırdan kurulur. Aynı `_reset`, geri alma ve geçmişe gitmede de kullanılır.

## 60-67 @7e5baf · Dosyadan yükle, açıklama
`from_file` bir JSON senaryo dosyasını okuyup simülasyon üretir (`@classmethod`: nesne değil sınıf üzerinden çağrılır). `description` senaryonun açıklaması; yoksa boş metin.

## 69-74 @f4c2dd · Sıfırdan kur: kaynaklar
Yeni bir olay günlüğü açılır; senaryodaki her kaynak `Resource` nesnesi olur (birim sayısı verilmemişse 1). Hepsi aynı günlüğe yazar.

## 75-79 @f54236 · Sıfırdan kur: processler ve sayaçlar
Bildirilen processler eklenir, senaryo imleci (`cursor`) başa alınır, geçmiş boşalır. Başlangıç riski ve boştaki birim sayısı saklanır: risk nabzının ilk noktası.

## 81-90 @946d6f · Yardımcı özellikler
Toplam boş birim; processler ve kaynaklar liste olarak (algoritma modülleri liste bekler, motor sözlükte tutar).

## 92-94 @2c362b · Sıradaki olay
Senaryoda sıradaki olay; bittiyse `None`. Arayüzdeki "Sıradaki: …" yazısı ve anlatım temposu buna bakar.

## 96-102 @508ba9 · Anlık analiz
Dört analiz her çağrıda yeniden hesaplanır. Önbellek yok: sistem küçük, hesap ucuz, yanlış (eskimiş) önbellek riski yok.

## 104-104 @7de35b · Bölüm işareti
Buradan sonrası durumu değiştiren yöntemler: yukarısı okuma ve kurulum, aşağısı eylemler.

## 106-109 @616f06 · step: senaryoda bir adım ilerle
Sıradaki olay "senaryodan geldi" işaretiyle uygulanır; senaryo bittiyse `None` döner.

## 111-113 @25ede2 · apply: elle eylem
Serbest modda kullanıcının yaptığı eylemler: senaryo imleci ilerlemez.

## 115-120 @d1cceb · apply_option: karttan kurtarma seçmek
Arayüzde bir kurtarma kartına tıklanınca çağrılır. Docstring'deki ince nokta: senaryonun sıradaki olayı zaten `recover` ise, seçilen kurtarma **o olayın yerine geçer**; yoksa anlatımda kurtarma iki kez çalışırdı (bu hata test sırasında bulundu ve düzeltildi).

## 121-124 @82742c · Seçeneği eyleme çevir
Seçenek, sıradan bir `terminate` ya da `preempt` eylemine dönüştürülür. Böylece geçmişe **eylem** olarak yazılır ve geri al/yeniden oynat onu da doğru tekrarlar.

## 125-129 @f48cae · Senaryo olayının yerine geç
Sıradaki olay `recover` ise eylem "senaryodan" sayılır (imleç ilerler). Önerilen seçenek (0) seçildiyse senaryonun anlatıcı notu da taşınır; başka seçenek seçildiyse not taşınmaz, çünkü not önerileni anlatıyor.

## 131-134 @8f8d3d · goto: geçmişe git (doğrulama)
Geçmişin ilk `n` adımına dönülür; `n` geçmişin dışındaysa hata. Arayüzde risk nabzındaki ya da şeritteki bir noktaya tıklamak bunu çağırır.

## 135-138 @f70b92 · Yeniden oynat
Event sourcing'in kalbi: ilk `n` eylem (ve senaryodan mı geldikleri) alınır, durum sıfırlanır, eylemler aynı sırayla yeniden uygulanır. Kopyalanması gereken karmaşık bir durum nesnesi yoktur; eylem listesi yeter.

## 140-143 @aba0a7 · undo: geri al
Son eylem hariç hepsine git. "Geri al" için ayrı bir tersine çevirme kodu yazmaya gerek kalmadı.

## 145-148 @375dd7 · Process'i bul ya da oluştur
Senaryoda bildirilmemiş bir process ilk kez bir eylemde geçerse (Max'sız) o an oluşturulur.

## 150-153 @fbfdf6 · Kurtarmayı günlüğe yaz
Kurtarma seçeneği olay günlüğüne `RECOVERY` olarak yazılır: kurban, kaynak (sonlandırmada "tümü"), serbest kalan birim ve maliyet.

## 155-161 @a3d79b · Düğüm ekleme: ortak kontroller
Serbest moddaki "+ Process" ve "+ Kaynak" düğmeleri. Ad kurala uymalı ve ne bir process ne bir kaynak adıyla çakışmalı (RAG'de iki düğüm aynı adı taşıyamaz).

## 162-167 @62b97d · Kaynak ekle
Birim sayısı en az 1 tam sayı olmalı. `isinstance(total, bool)` ayrıca kontrol edilir, çünkü Python'da `True` da bir tam sayıdır (`True == 1`); JSON'dan `true` gelirse kabul edilmemeli.

## 168-179 @792a76 · Process ekle
Öncelik en az 1. Max verildiyse sözlük olmalı, yalnızca var olan kaynakları içermeli, değerleri 0 ya da pozitif tam sayı olmalı. Geçerliyse process eklenir ve adım başlığı döner.

## 181-188 @d6cb2a · _apply: her eylemin tek kapısı
Bütün eylemler (senaryo, elle, kurtarma, yeniden oynatma) buradan geçer. Önce eylem türü doğrulanır; adım numarası ve adımın sonuç alanları hazırlanır.

## 190-193 @91ec58 · recover: otomatik kurtarma
En ucuz seçeneği uygula, tespiti tekrarla, deadlock bitene kadar (bkz. `recovery.recover`). Her seçenek uygulanmadan önce `_record` ile günlüğe yazılır. Deadlock yoksa başlık bunu söyler.

## 194-195 @994bce · Düğüm ekleme
Kontrol ve ekleme `_add_node`'da.

## 196-200 @285b59 · Önce doğrula, sonra değiştir
Kalan eylemler (acquire, release, terminate, preempt) bir process ister. Önemli ilke: **durumu değiştirmeden önce** bütün kontroller yapılır; hatalı bir eylem sistemi yarım bırakmaz. Hata olursa `ValueError` fırlar ve arayüz 400 + açıklama kutusu gösterir.

## 201-205 @014c48 · Sonlandırılmış process ve bilinmeyen kaynak
Sonlandırılmış bir process yeni eylem alamaz. Sonlandırma dışındaki eylemler var olan bir kaynağı göstermeli.

## 206-208 @af50ca · Bekleyen process bloke
WAITING durumundaki process yeni istek ya da bırakma yapamaz: gerçek sistemde bloke process CPU'da çalışmaz, dolayısıyla hiçbir şey isteyemez. Bu kural sayesinde bir process aynı anda yalnızca bir kaynağı bekleyebilir.

## 209-211 @9f9a4a · Nesneleri hazırla
Process bulunur ya da oluşturulur, kaynak alınır, miktar (varsayılan 1) okunur.

## 213-219 @4556f4 · Elle kurtarma
Menüden "Sonlandır" ya da senaryodaki `terminate`/`preempt`: kurbanı kullanıcı seçer. Seçenek oluşturulur, günlüğe yazılır, uygulanır.

## 220-222 @46cd1b · İstek: önce Banker's
İstek **gerçekleşmeden önce** Banker's'a sorulur (SAFE/UNSAFE/WAIT ya da Max bildirilmemişse `None`). Max aşılıyorsa `check_request` burada hata fırlatır; durum değişmemiştir.

## 223-229 @3cd85d · Banker's koruması
Koruma açıksa (eylemde `"guard": true` ya da senaryonun `banker_guard` alanı) ve karar UNSAFE ise istek **verilmez**: durum aynen kalır ama adım "Reddedildi" başlığıyla geçmişe yazılır. Koruma bilgisi eylemin içinde saklandığı için geri al/yeniden oynat aynı reddi tekrar üretir; event sourcing'in deterministik kuralı bozulmaz.

## 230-232 @512baa · İsteği uygula
Koruma yoksa ya da istek güvenliyse kaynağa istenir: boşta varsa verilir, yoksa process bekler (`Resource.acquire`). Banker's UNSAFE dese bile varsayılan davranış vermektir: deadlock'u göstermek istiyoruz.

## 233-235 @80a59f · Bırakma
Kaynak bırakılır; kuyrukta bekleyen varsa ona geçer.

## 237-242 @bccff6 · Adımı kaydet
Adım sonrası risk, boştaki birim ve diğer bilgilerle bir `Step` oluşturulur ve geçmişe eklenir. Eylem senaryodan geldiyse imleç bir ilerler. Adım döndürülür (arayüz ve testler başlığı ve kararı buradan okur).

## neden: Event sourcing neden?
"Geri al" ve "3. adıma dön" özelliklerini doğrudan yazmak, her eylemin tersini (release'in tersi acquire, terminate'in tersi… ?) tanımlamayı gerektirirdi; kurtarma gibi karmaşık eylemlerin tersini yazmak zor ve hataya açık. Eylemleri kaydedip baştan yeniden oynatmak ise tek satırlık bir çözüm: simülasyon deterministik olduğu için sonuç hep aynı. Bedeli her geri almada baştan hesaplamak; sistem küçük olduğu için fark edilmez.

## neden: Doğrulama neden durumu değiştirmeden önce?
Bir eylem yarıda hata verirse (ör. kaynak alındı ama process kaydı güncellenemedi) sistem tutarsız kalır ve bir sonraki adımda anlamsız sonuçlar çıkar. Bütün kontroller önce yapılıp hata varsa hiçbir şeye dokunulmadığında, hata mesajı gösterilir ve kullanıcı kaldığı yerden devam eder.

## sunum
"Motor bütün modülleri birleştiriyor: her eylem tek bir kapıdan geçiyor, önce doğrulanıyor, sonra uygulanıyor ve adım geçmişe yazılıyor. Geçmiş eylem listesi olduğu için geri almak baştan yeniden oynatmak; Banker's koruması da eylemin içinde saklanıyor, böylece reddedilen istek yeniden oynatmada da reddediliyor."
