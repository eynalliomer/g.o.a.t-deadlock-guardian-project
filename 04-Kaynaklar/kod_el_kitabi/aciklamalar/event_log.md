# src/event_log.py
Kaynaklarla ilgili her olayı (aldı, bekledi, bıraktı, kurtarma) sırasıyla kaydeden basit bir günlük. Konsol aracı (`run_scenario`) ve eski dashboard olay tablosunu buradan basar.

## 1-3 @817820 · Boş günlük
Olaylar sıralı bir listede tutulur; ekleme sırası olayların gerçekleşme sırasıdır.

## 5-13 @7c2b51 · Olay ekleme
Her olay bir sözlüktür: `step` (1'den başlayan sıra no), `type` (`ACQUIRED`, `WAITING`, `RELEASED`, `RECOVERY`), ilgili process ve kaynak adı, birim sayısı ve serbest açıklama. Nesnelerin kendisi değil **adları** saklanır: günlük, sonradan değişen nesnelerden etkilenmesin.

## 15-20 @477d96 · Konsola yazdırma
Hizalı bir tablo satırı basar: `:>2` sayıyı iki haneye sağa, `:<9` türü dokuz haneye sola yaslar. Çıktı örneği: `[ 3] WAITING   P3 x R3(2) boşta yalnızca 1 var`.

## 22-23 @8f614b · Özet gösterim
`EventLog(12 olay)` gibi kısa bir özet.

## sunum
"Her kaynak olayı sıra numarasıyla bir günlüğe yazılır; konsol çıktısı ve eski dashboard'daki olay tablosu buradan gelir."
