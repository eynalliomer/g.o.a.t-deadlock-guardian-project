# src/explain.py
Arayüzdeki **açıklama kutucuklarının** metnini üretir: "Ne oldu, neden, nasıl önlenirdi?" Son adıma ve anlık analize bakıp bir sözlük döner: türü (bilgi, bekleme, UNSAFE, deadlock, kurtarma, red, bitiş, hata), başlığı, 1-3 satırlık nedeni, ipucunu, kutucuğun bağlanacağı düğümü ve anlatımın burada durup durmayacağını.

Metinler tarayıcıda değil **Python'da** üretilir: "P1 bitemez: R2×1 eksik" gibi bir cümle Banker's hesabını yeniden yapmayı gerektirir ve algoritmalar yalnızca Python'da yaşar. Tarayıcı yalnızca gösterir.

## 1-5 @79a415 · Sözleşme
Modül motoru değiştirmez, yalnızca okur. Anlatım ve Serbest mod aynı açıklamayı kullanır. Dönen sözlüğün alanları burada listelenir.

## 6-8 @b70f73 · Bağımlılıklar
Red ve UNSAFE açıklamaları için Banker's tabloları (`system_state`, `compute_need`) ve ortak Work/Finish döngüsü; döngüyü yazdırmak için `DeadlockReport.format_cycle`; bekleme durumunu anlamak için `ProcessState`.

## 11-12 @97b2ae · Çiftleri yaz
`{"R2": 1}` → `"R2×1"`. Boşsa uzun çizgi.

## 15-17 @a2da63 · Başlığı kısalt
Adım başlığındaki sıra numarasını atar: kutucukta "4." gereksiz, şeritte zaten görünüyor.

## 20-24 @d995dd · Kim bitemez, neyi eksik?
Banker's güvenlik hesabını yeniden yapar, ama bu kez yalnızca "evet/hayır" değil, **bitemeyen processleri** ve her birinin boşta bulamadığı eksiklerini döner. Örnek (Hikâye 2, 4. adım): `[("P1", {"R2": 1}), ("P2", {"R1": 1}), ("P3", {"R3": 2})]`. Kutucuktaki "P1 bitemez: R2×1 eksik" satırı buradan.

## 27-28 @57cf80 · Bitemeyenleri cümleye çevir
En fazla iki process yazılır: kutucuk kısa kalsın (yukarıdaki örnekte P3 kutucuğa girmez).

## 31-33 @d2444f · Açıklama sözlüğü
Her türün ortak biçimi. `note` (senaryodaki anlatıcı notu) sonradan doldurulur.

## 36-36 @e58dbd · Yazım ilkesi
Metinler bilerek kısa tutuldu: sunumda göz grafikteyken kutucuk tek can alıcı cümleyi söylemeli (kullanıcı denemesinden sonra verilen karar).

## 38-44 @8b77f6 · Red: isteği vermiş gibi yap
Koruma isteği reddettiği için gerçek durumda istek yok; "neden reddedildi?" sorusunu cevaplamak için istek **varsayımsal** olarak eklenir (boştakinden düşülür, tutulanlara eklenir). Tablolar kopya: gerçek durum değişmez.

## 45-47 @a4fe5d · Red kutucuğu
"Verilseydi güvenli sıra kalmazdı:" ve bitemeyecek olanlar. İpucu: process bekler, deadlock'a giden yol baştan kapanmıştır. `pause=True`: anlatım burada durur.

## 50-55 @a22ef4 · Kurtarma kutucuğu
Uygulanan seçenek(ler) ve maliyeti; Banker's uygulanabiliyorsa kurtarmadan sonraki güvenli sıra. İpucu olarak maliyet formülü. Kutucuk kurbana bağlanır.

## 58-60 @ee3b1b · Deadlock: hangi düğüme bağlansın?
Döngüyü **kapatan** process (son isteği yapan) deadlock'taysa kutucuk ona bağlanır; değilse deadlock'taki ilk process'e. Birden çok döngü varsa o process'in içinde olduğu döngü seçilir.

## 61-64 @154556 · Deadlock kutucuğu
İlk satır döngünün kendisi (arayüzde renkli çip zinciri olur): `P1 → R2 → P2 → R1 → P1`. İpucu iki şey söyler: şimdi çıkış yolu kurtarma, önlemek için sıralama ya da Banker's.

## 67-73 @65dd83 · UNSAFE kutucuğu
İstek verilmiş, durum güvensiz: "Deadlock yok ama güvenli sıra da kalmadı" ve kimin neden bitemeyeceği. İpucu koruma anahtarını gösterir: tespit ile kaçınma arasındaki bağ tam bu cümlede kurulur.

## 76-80 @f729fa · Bekleme kutucuğu
Kim kaç birim istiyor, kaynak kimde. Kutucuk **kaynağa** bağlanır: bakılması gereken yer orası.

## 81-83 @79342e · Döngü var ama deadlock yok
Bekleme bir döngü kurduysa ama tespit deadlock bulmadıysa (çok birimli kaynak) bunu açıkça söyler: Hikâye 3, Perde 2'nin ana cümlesi.

## 86-94 @1b802a · Bilgi kutucuğu
Sıradan adımlar (atama, bırakma, ekleme): başlık yeter; istek SAFE ise ya da sistem hâlâ güvensizse bir satır eklenir. Kutucuk ilgili process'e (ya da eklenen düğüme) bağlanır.

## 97-100 @5f628a · explain_step: giriş
Geçmiş boşsa açıklanacak adım yok: `None` (arayüz giriş kartını gösterir).

## 101-105 @41b571 · Girdiler
Son adım, anlık analiz, eylem ve process. `finished`: senaryonun son olayı uygulandı ve risk LOW; anlatım "perde bitti" kartına geçer.

## 107-120 @7a2152 · Türü seç (öncelik sırasıyla)
Sıra önemlidir: bir adım aynı anda hem deadlock hem bekleme olabilir (son istek hem bekletti hem döngüyü kapattı); daha önemli olan kazanır. Sıra: red → kurtarma → deadlock → UNSAFE → bekleme → bitiş → bilgi.

## 121-124 @352909 · Not ve durma
Senaryodaki anlatıcı notu eklenir. Olayda `"pause": true` varsa, türü ne olursa olsun anlatım burada durur (Hikâye 3, Perde 2'deki "döngü var ama deadlock yok" anı böyle).

## 127-130 @48f047 · Hata kutucuğu: giriş
Geçersiz bir işlemde (motor `ValueError` fırlatınca) Flask bunu çağırır. Kutucuk eylemdeki process'e, yoksa kaynağa ya da eklenmek istenen ada bağlanır.

## 131-139 @0362e9 · Hataya göre ipucu
Motorun hata mesajındaki anahtar kelimeye göre bir "ne yapabilirsin?" ipucu; eşleşme yoksa ipucu yok. Başlık kısa: "Olmaz".

## neden: Açıklamalar neden tarayıcıda değil Python'da?
Tarayıcı yalnızca JSON'da gelenleri bilir. "P2'nin isteği neden reddedildi?" sorusunun cevabı, Banker's hesabını varsayımsal bir durumda yeniden yapmayı gerektirir. Bu hesabı JavaScript'te tekrar yazmak algoritmayı iki dilde, iki kez tutmak olurdu. Python'da üretilince kutucuktaki cümle her zaman motorun gerçek hesabıyla aynıdır ve pytest ile test edilir (`tests/test_explain.py`).

## sunum
"Kutucuk metinleri Python'da, motorun gerçek hesabından üretiliyor: bir istek reddedildiyse Banker's'ı varsayımsal durumda yeniden çalıştırıp kimin neden bitemeyeceğini yazıyor. Tarayıcı yalnızca gösteriyor."
