# src/detection.py
Projenin kalbi: **deadlock var mı?** sorusunu iki farklı yoldan cevaplar.
- **RAG döngü araması** (`build_rag`, `find_cycle`, `find_cycles`): kaynak-atama grafını kurar ve derinlik öncelikli aramayla (DFS) döngü bulur. Döngü, "birbirini bekleyen zincir" demektir; ekranda kırmızı/turuncu bölge olarak çizilir.
- **Tespit algoritması** (`detect_deadlock`, Silberschatz 8.7.2): Work/Finish tablosuyla "herkes sırayla bitebilir mi?" diye sınar; bitemeyenler deadlock'tadır.

İkisi neden birlikte? Tek birimli kaynakta **döngü = deadlock**; çok birimli kaynakta döngü olup deadlock olmayabilir (Hikâye 3, Perde 2). Kesin cevabı tespit algoritması verir, döngü ise "nerede, kim kimi bekliyor" sorusunu görselleştirir.

## 1-3 @41d1d9 · Renk sabitleri
DFS'in üç rengi: **WHITE** henüz ziyaret edilmedi, **GRAY** şu an üzerinde olduğumuz yolda (yığında), **BLACK** bütün komşuları incelendi, bitti. `@dataclass` rapor sınıfı (dosyanın sonu) için içe aktarılır.

## 6-12 @1aac55 · build_rag: sözleşme
Grafı **komşuluk listesi** olarak döner: her düğümün adına, oklarının gittiği düğümlerin listesi. İki ok türü docstring'de yazılı: atama R → P, istek P → R.

## 13-21 @cb77e8 · build_rag: grafı kurma
Her kaynak için: önce kaynağın kendisi düğüm olur; `allocation`'daki her process için **R → P** oku eklenir; `waiting_queue`'daki her process için **P → R** oku eklenir. `setdefault` "düğüm yoksa boş listeyle oluştur, varsa olanı ver" demektir; böylece hiçbir düğüm iki kez oluşmaz. Final demo 6. adımda sonuç: `R1: [P1]`, `P1: [R2]`, `R2: [P2]`, `P2: [R1]` … (döngü bu listelerde saklı).

## 24-29 @c19d6b · find_cycle: sözleşme
Döngü varsa düğüm listesini (`['R1', 'P1', 'R2', 'P2']`), yoksa `None` döner. `trace` parametresi yalnızca bu kitaptaki film şeridi için eklendi; verilmezse algoritma hiçbir şey fark etmez.

## 30-32 @00c4c2 · Başlangıç durumu
Bütün düğümler beyaz başlar. `path` o anki DFS yolunu, yani gri düğümleri sırasıyla tutar: döngü bulunduğunda döngünün kendisi bu listenin bir parçasıdır. `note`, trace verilmemişse hiçbir şey yapmayan boş fonksiyondur; kodun geri kalanı "trace var mı?" diye hiç sormaz.

## 34-37 @571154 · dfs: düğüme gir
Düğüm griye boyanır ve yola eklenir. (Film şeridindeki ① karesi.)

## 38-43 @fdd3a6 · Gri komşu = döngü
Komşulardan biri **gri** ise, şu an üzerinde olduğumuz yoldaki bir düğüme geri dönmüşüz demektir: döngü! Yolun o düğümden sonrası (`path[path.index(neighbor):]`) döngünün ta kendisidir ve hemen döndürülür. Beyaz değil, **gri** olması şart: siyah bir düğüme varmak döngü değildir (o düğümden çıkan her yol zaten incelenip döngüsüz bulunmuştu).

## 44-47 @4cca6a · Beyaz komşuya in
Beyaz komşu için arama özyinelemeli (recursive) olarak onda devam eder. Alt aramadan döngü dönerse yukarı doğru aynen iletilir.

## 48-51 @be5f71 · dfs: düğümden çık
Bütün komşular bitti ve döngü çıkmadı: düğüm siyah olur, yoldan çıkarılır (`pop`), `None` döner. Bir daha bu düğüme gelinirse tekrar incelenmez: algoritma her düğüm ve oku bir kez gezer, O(V + E).

## 53-58 @09aafb · Bütün bileşenleri gez
Graf bağlantısız parçalardan oluşabilir (birbirine hiç oku olmayan process grupları). Bu yüzden her beyaz düğümden ayrı bir arama başlatılır. Hiçbirinden döngü çıkmazsa `None`.

## 61-65 @2f86ab · detect_deadlock: sözleşme
Silberschatz 8.7.2'deki tespit algoritması. Çok birimli kaynaklarda da doğru çalışır; deadlock'taki process adlarını alfabetik liste olarak döner.

## 66-68 @80d645 · Tabloların hazırlanması
- `work`: her kaynağın boştaki birimi (kitaptaki **Available**, başlangıçta Work = Available).
- `allocation`: process → {kaynak: tuttuğu adet}.
- `request`: process → {kaynak: beklediği adet}.

## 69-75 @493b59 · Tabloları kaynaklardan doldur
Kaynak nesnelerindeki `allocation` ve `waiting_queue` sözlük tablolarına çevrilir. Her process iki tabloda da yer alsın diye boş kayıt açılır (`setdefault(..., {})`): bir şey tutup beklemeyen de, bekleyip bir şey tutmayan da tabloda olur.

## 77-80 @0be402 · Finish ve çalıştırma
Kitaptaki kural: elinde hiçbir kaynak olmayan process'in `Finish = true` başlar, çünkü kimseyi kilitleyemez. Asıl döngü `run_to_completion`'da; ondan **bitemeyenler** (`stuck`) döner, bunlar deadlock'taki processlerdir. `sorted` çıktının her çalıştırmada aynı sırada olmasını sağlar (testler ve ekran için).

## 83-88 @d12369 · find_cycles: sözleşme
Birden fazla bağımsız deadlock olabilir (`hafta10_coklu_deadlock.json`: P1-P2 ve P3-P4 ayrı ayrı). `find_cycle` yalnızca ilkini bulur; bu fonksiyon hepsini bulur.

## 89-99 @9afd8b · Bul, çıkar, tekrarla
Grafın bir kopyası alınır. Döngü bulundukça listeye eklenir ve düğümleri graftan (hem düğüm olarak hem komşu listelerinden) silinir; kalan grafta arama tekrarlanır. `:=` (walrus) atamayı ve koşulu tek satırda yapar: "döngü bul, `None` değilse döngüye devam et". Ortak düğümü olan döngülerden yalnızca biri raporlanır; ekranda çizilecek bölgeler için bu yeterli.

## 102-110 @159eb2 · run_to_completion: ortak çekirdek
Kitapta iki ayrı algoritma olarak anlatılan **tespit** ve **Banker's güvenlik kontrolü** aynı döngüyü kullanır; tek farkları "bitmek için ne istiyor?" sorusunun cevabıdır: tespitte **Request** (şu an beklediği), Banker's'ta **Need** (en kötü durumda isteyebileceği). Bu yüzden döngü bir kez yazıldı, iki yerden çağrılıyor.

## 111-116 @760ce4 · Kopyalar ve döngü koşulu
Çağıranın sözlükleri bozulmasın diye kopyalanır. `progress` bayrağı: bir turda en az bir process biterse bir tur daha dönülür (biten process kaynak bıraktı, belki başkası artık sığar). Hiç kimse bitmediğinde durulur.

## 117-119 @0146ea · Bitenleri atla
Zaten bitmiş sayılan process tekrar incelenmez.

## 120-123 @d8133c · İsteği sığıyor mu?
Kitaptaki koşul: **Need_i ≤ Work** (ya da Request_i ≤ Work). Process'in istediği her kaynak için istek ≤ boştaki olmalı. `all(...)` hepsi sağlanıyorsa `True`; isteği boş olan process (hiçbir şey beklemiyor) her zaman sığar. Trace satırı yalnızca bu kitap içindir.

## 124-128 @863874 · Bitir ve bırak
"İsteği karşılandı, işini bitirdi ve tuttuklarını bıraktı" varsayılır: **Work = Work + Allocation_i**, `Finish_i = true`, sıraya eklenir. Bu sıra Banker's'taki **güvenli sıradır**.

## 129-130 @293e31 · Bitemeyenler
Döngü durduğunda hâlâ bitmemiş olanlar döner. Tespitte bunlar **deadlock'taki processler**, Banker's'ta boş değilse durum **UNSAFE**.

## 133-136 @d20990 · DeadlockReport
Tespitin iki cevabını bir arada tutan rapor. `@dataclass` kurucu ve yazdırma kodunu otomatik üretir; iki alan: deadlock'takiler ve döngüler.

## 138-145 @1b9cfa · Kısayol özellikler
`cycle` ilk döngüyü (tek döngülü eski kodlar için), `has_deadlock` "deadlock var mı?" cevabını verir. `bool([])` False, dolu liste True.

## 147-152 @d723a3 · Döngüyü yazma
Aynı döngü DFS'in nereden başladığına göre `R1 → P1 → …` ya da `P2 → R1 → …` diye farklı yazılabilirdi. Alfabetik en küçük düğümden başlatılınca hep aynı yazılır: `P1 → R2 → P2 → R1 → P1`. Sona ilk düğüm eklenir ki döngünün kapandığı görünsün.

## 154-163 @460582 · Birden fazla döngüyü yazma
Tek döngüde düz metin, birden fazlada "Döngü 1: … | Döngü 2: …" biçimi. `cycles_text` başına "Döngü:" etiketini ekler.

## 165-170 @b23bf1 · Özet cümle
Konsol ve eski dashboard için üç durumdan biri: deadlock var; döngü var ama deadlock yok (çok birimli kaynak sayesinde çözülebilir); hiçbir şey yok.

## 173-178 @47a21e · analyze: tek giriş noktası
Motor ve risk modülü yalnızca bunu çağırır: tespit algoritması + bütün döngüler tek raporda.

## neden: DFS'te neden üç renk?
İki renk (ziyaret edildi / edilmedi) yönlü grafta yetmez: siyah bir düğüme (daha önce bitmiş bir kola) varmak döngü değildir, ama iki renkte bu durum "ziyaret edilmiş" olarak görünür ve yanlış alarm verir. Gri, "**şu anki yolda**" demektir; yalnızca griye geri dönmek döngüdür.

## neden: Tespit ve Banker's neden aynı fonksiyonu kullanıyor?
Kitapta iki algoritma ayrı sayfalarda anlatılır ama gövdeleri aynıdır: Work'e sığan process'i bitir, tuttuklarını Work'e ekle, tekrarla. Ortak fonksiyon hem kod tekrarını önler hem de iki algoritmanın **akraba** olduğunu kodda görünür kılar; birinde düzeltilen bir hata ötekinde de düzelmiş olur.

## sunum
"Deadlock'u iki yoldan buluyoruz: RAG'de üç renkli DFS ile döngü arıyoruz, Silberschatz'ın Work/Finish tespit algoritmasıyla da kimin bitemeyeceğini hesaplıyoruz. Çok birimli kaynakta döngü deadlock demek değil; kesin cevabı tespit algoritması veriyor."
