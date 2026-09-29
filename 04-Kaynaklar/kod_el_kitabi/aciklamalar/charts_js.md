# src/static/canli/charts.js
Sağ sütundaki üç grafik: **risk nabzı**, **kaynak doluluğu** ve **bekleme matrisi**. Üçü de sunucudan gelen durumu olduğu gibi çizer; burada fonksiyon düzeyinde anlatılır.

## 21-25 @585783 · drawPulse: risk nabzı
Her adımın risk seviyesi dört yatay bant (LOW → CRITICAL) üzerinde basamaklı bir çizgiyle gösterilir. Her çağrıda SVG temizlenip baştan çizilir; boyut sahnenin o anki boyutundan alınır.

## 32-40 @6687ff · Ölçekler ve iki çizgi
`xs`: adım no → yatay konum; `yLevel`: seviye → bandın ortası; `yFree`: boş birim → yükseklik. Kesikli turuncu çizgi boştaki birim sayısını, düz çizgi riski çizer (`H` yatay, `V` dikey hareket: basamak şekli). Grafikteki her nokta tıklanabilir ve o adıma döner; deadlock kırmızı, kurtarma yeşil elmas olarak işaretlenir.

## 56-60 @775da6 · drawFill: kaynak doluluğu
Her kaynak bir satır, her birim bir kutucuk. Kutucuk onu tutan process'in kimlik rengini alır (grafikle aynı renk).

## 74-76 @b23f7d · Kuyruk rozetleri
Kaynağı bekleyen her process için "P3 bekliyor (2)" gibi turuncu bir rozet.

## 81-86 @10cc26 · drawMatrix: bekleme matrisi
Satır bekleyen, sütun beklenen process: kitaptaki **wait-for graph**'ın tablo hâli. Sonlandırılmış processler çıkarılır.

## 104-109 @e68d89 · Hücreler
Hücrenin türü sunucudan gelir (`wait_matrix`): "döngü" kırmızı, "bekliyor" turuncu. Fare hücrenin üstündeyken hangi kaynak yüzünden beklendiği yazar.

## 116-117 @2a85ae · Dışarı aç
Üç fonksiyon `DG.charts` adıyla `ui.js`'e açılır.
