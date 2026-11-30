# Kendi Elimizle: Deadlock Guardian (öğrenme sürümü)

Ana proje (`src/`) bitti ve çalışıyor. Bu klasör, **aynı projenin çekirdeğini sıfırdan kendi ellerinle yazman** içindir.
Ana proje ~1000 satır; burada hedef yaklaşık 250-300 satır.

## Çalışma kuralı
1. Her adımda bir **iskelet dosya** ve **testler** verilir. Testler başta kırmızıdır (başarısız).
2. Sen iskeletteki `TODO` yerlerini doldurursun. Testler yeşile dönünce adım biter.
3. Takılırsan: önce hata mesajını oku, sonra Claude'dan **ipucu** iste (çözüm değil). En son birlikte yazılır.
4. Adım bitince `src/` içindeki karşılığıyla karşılaştırırız. Farkı konuşuruz.

> Ana projedeki dosyalara bakmak serbest ama **önce kendin dene**. Cevabı görünce öğrenme biter.

## Çalıştırma
```bash
source .venv/bin/activate          # sanal ortam (Windows: .venv\Scripts\activate)
python -m pytest ogren -q          # öğrenme sürümünün testleri
python -m pytest ogren -q -k adim01   # yalnızca bir adım
```

## Yol haritası
| # | Yazacağın şey | Öğreneceğin | Durum |
|---|---|---|---|
| 1 | `Process` ve `Resource` sınıfları | sınıf, nesne, enum, liste/kuyruk | ⏳ |
| 2 | `request` ve `release`, bekleme kuyruğu | durum geçişleri, FIFO | |
| 3 | Bekleme grafı ve DFS ile döngü bulma | graf, özyineleme | |
| 4 | Çok örnekli kaynak için tespit algoritması | vektör karşılaştırma, döngüler | |
| 5 | Banker's güvenli durum kontrolü | safe sequence | |
| 6 | Risk seviyeleri | kural yazma | |
| 7 | Kurban seçimi ve kurtarma | maliyet hesabı | |
| 8 | Komut satırı arayüzü | JSON senaryo okuma, çıktı basma | |

Kavramlar için: `04-Kaynaklar/Deadlock_Guardian_El_Kitabi.pdf` (her adımın bölümü aşağıda belirtilir).
