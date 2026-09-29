# src/process.py
Simülasyondaki bir **process**'i temsil eder: adı, durumu, elinde tuttuğu kaynaklar. Banker's için baştan bildirdiği en fazla istek (Max) ve kurtarmada kurban seçimi için önceliği de buradadır. Kendi başına hiçbir şey yapmaz; kaynak alma/bırakma `Resource` sınıfında, kurtarma `recovery.py`'de olur. Process yalnızca **durumu tutan veri nesnesidir**.

## 1-1 @ac4f8a · Enum içe aktarımı
`Enum` sabit değerlerden oluşan bir tip tanımlamayı, `auto()` her değere otomatik numara vermeyi sağlar. Böylece durumlar `"WAITING"` gibi yazım hatasına açık dizgiler yerine `ProcessState.WAITING` gibi sabitler olur.

## 4-7 @cb3e62 · Process'in üç durumu
- **READY**: çalışabilir; istediği her şeyi almış ya da hiçbir şey beklemiyor.
- **WAITING**: bir kaynağı bekliyor, bloke; bu durumdayken yeni istek ya da bırakma yapamaz (motor bunu engeller).
- **TERMINATED**: kurtarmada kurban seçilip sonlandırıldı; bütün kaynaklarını bırakmıştır.

Gerçek işletim sistemlerindeki RUNNING/NEW durumlarını kullanmıyoruz: deadlock için önemli olan yalnızca "bekliyor mu, beklemiyor mu" sorusu.

## 10-11 @198334 · Kurucu
Process üç bilgiyle oluşturulur: ad, isteğe bağlı `max_claim` ve `priority` (varsayılan 1). `dict | None` tip ipucu: Max bildirilmeyebilir; bu durumda Banker's o sistem için çalışmaz.

## 12-17 @9d1572 · Durum alanları
- `state`: her process READY başlar.
- `held_resources`: `{"R1": 1, "R3": 2}` gibi; process'in elindekilerin **kendi tarafındaki** kaydı. Aynı bilgi kaynak tarafında `Resource.allocation`'da da tutulur; iki taraf hep birlikte güncellenir.
- `max_claim`: Banker's Algorithm'in Max satırı.
- `priority`: yüksek öncelikli process'i kurban seçmek pahalıdır (maliyete ×10 girer).
- `victim_count`: kaç kez kurban seçildiği; her seferinde maliyet +5 artar, böylece aynı process sürekli kurban edilmez (starvation önlenir).

## 19-20 @b974ed · Okunur gösterim
`__repr__`, process'i yazdırınca ya da hata ayıklarken `Process(P1, state=WAITING, held={'R1': 1})` gibi okunur bir metin verir.

## neden: Kaynak listesi neden iki tarafta da tutuluyor?
`held_resources` (process tarafı) "P1'in elinde ne var?" sorusunu, `Resource.allocation` (kaynak tarafı) "R1 kimde?" sorusunu tek adımda cevaplar. Tek tarafta tutsaydık ötekini her seferinde bütün listeyi tarayarak hesaplamak gerekirdi. Karşılığında iki kaydı hep birlikte güncellemek gerekir; bunu yalnızca `Resource.acquire/release` yapar, başka hiçbir yer bu alanlara dokunmaz.

## sunum
"Process sınıfı yalnızca veri tutar: durum (READY, WAITING, TERMINATED), elindeki kaynaklar, Banker's için Max ve kurtarma için öncelik ile kurban sayısı. Davranış kaynak sınıfında ve algoritma modüllerinde."
