# src/static/canli/api.js
Tarayıcının sunucuyla konuştuğu tek yer. Her çağrı yeni durumu (JSON) döner; hata olursa hatayı, varsa açıklama kutucuğuyla birlikte fırlatır. Arayüzün geri kalanı `fetch`, adres ya da HTTP bilmez: yalnızca `DG.api.step()` gibi fonksiyonları çağırır.

## 1-12 @c67c3c · Uyarı baloncuğu
Sağ altta 4 saniye görünüp kaybolan küçük bildirim. Artık yalnızca açıklaması olmayan hatalarda (ör. sunucuya ulaşılamıyor) kullanılır.

## 14-25 @b6752e · İstek gönder
`fetch` ile istek; gövde varsa JSON'a çevrilir. `await`: cevap gelene kadar bekle (bu sırada sayfa donmaz). Sunucu hiç cevap vermezse (kapalıysa) kullanıcıya ne yapacağı söylenir.

## 26-34 @8e81af · Cevap ve hata
Cevap JSON olarak okunur. HTTP hata koduysa (400) bir `Error` fırlatılır ve üzerine sunucunun açıklama kutucuğu (`explain`) eklenir: `ui.js` bu kutucuğu ilgili düğümün yanında gösterir.

## 36-49 @c8bccf · Uç noktalar
Sunucudaki her `/api/...` adresinin tek satırlık karşılığı. Arayüzün tamamı bu 11 fonksiyonla çalışır.
