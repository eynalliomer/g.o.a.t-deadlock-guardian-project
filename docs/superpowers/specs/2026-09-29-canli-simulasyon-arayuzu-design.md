# Canlı Simülasyon Arayüzü: Tasarım

**Tarih:** 2026-09-29 · **Durum:** onay bekliyor
**Kapsam:** Proje bittikten sonraki iki işten birincisi. İkincisi olan kod el kitabı (PDF) bu arayüz bittikten sonra ayrı bir tasarımla yapılacak; el kitabı bu arayüzün kodunu da anlatacak.

## 1. Amaç

Deadlock Guardian'ı sınıfta sunarken ve hocanın "şunu yapsan ne olur?" sorularına canlı cevap verirken kullanılacak, sistemle oynanabilen bir arayüz. Kullanıcı sistemi kullandıkça grafikler canlı değişir; çakışan (birbirini bekleyen, deadlock'taki) ve çakışmayan (serbest çalışan) processler görsel olarak ayrılır.

**Başarı ölçütü:** Final demo senaryosu anlatım modunda baştan sona oynatılabilir; serbest modda elle deadlock kurulup düğmeyle ya da sürükle-bırakla çözülebilir; iki karşılaştırma sahnesi farkı açıkça gösterir; sınıfta internet olmadan çalışır.

## 2. Verilen kararlar

| Konu | Karar |
|---|---|
| Kullanım | Anlatım modu + serbest mod (+ hafif karşılaştırma sahnesi) |
| Çakışanlar/çakışmayanlar | Tek sistem içinde ayrım her zaman; iki sistemi yan yana karşılaştırma ayrı bir sahne |
| Canlı grafikler | A) Canlı RAG, B) Risk nabzı, C) Kaynak doluluk şeritleri, D) Bekleme matrisi |
| Yerleşim | Sahne + yan sütun: RAG büyük (≈2/3), sağda nabız + (doluluk \| matris sekmesi), altta anlatı/kontrol çubuğu |
| Etkileşim | Sürükle-bırak + tıklama menüsü (ikisi de aynı eylemleri yapar) |
| Stil | Koyu "kontrol odası" varsayılan, açık tema düğmeyle |
| Teknik | Flask JSON API + kütüphanesiz JavaScript/SVG; algoritmalar Python'da kalır |

## 3. Mimari

### 3.1 Adresler
- `/`: yeni canlı arayüz (ana sayfa).
- `/pano`: mevcut dashboard (JavaScript'siz yedek; mevcut form adresleri `/pano/...` altına taşınır).
- `/api/...`: JSON API.

### 3.2 Python tarafı (yalnızca ekleme; algoritmalar değişmez)
- **`engine.py`:**
  - Yeni eylemler `add_process` (`name`, isteğe bağlı `max`, `priority`) ve `add_resource` (`name`, `total_instances`). Normal eylem oldukları için geri alma (yeniden oynatma) onlarda da çalışır. Aynı adla ikinci kez ekleme `ValueError` verir.
  - `goto(n)`: geçmişin ilk `n` eylemine döner (yeniden oynatma). Risk nabzında bir noktaya tıklamak bunu kullanır.
  - `Step`'e `free_units` alanı: adımdan sonraki toplam boş birim (nabızdaki ikinci çizgi).
- **Senaryo olayları:** isteğe bağlı `note` alanı (anlatı paneline ek açıklama). Motor bunu yok sayar, yalnızca API iletir.
- **`api.py` (yeni):** motorun durumunu JSON'a çevirir (bkz. 3.4) ve karşılaştırma sahnelerinin tanımını tutar.
- **`app.py`:** `/api/...` adresleri; hata olursa HTTP 400 + `{"error": "..."}`.

### 3.3 API

| İstek | Gövde | Yanıt |
|---|---|---|
| `GET /api/state` | | durum |
| `GET /api/scenarios` | | senaryo adları |
| `POST /api/load` | `{"scenario": "final_demo.json"}` | durum |
| `POST /api/step` · `/api/undo` · `/api/reset` | | durum |
| `POST /api/goto/<n>` | | durum |
| `POST /api/action` | motor eylemi (`acquire`, `release`, `terminate`, `preempt`, `recover`, `add_process`, `add_resource`) | durum |
| `POST /api/option/<i>` | | durum |
| `GET /api/compare/<ad>` | | iki tarafın adım adım durum listesi |

Her POST yeni durumu döndürür; tarayıcı tek istekle ekranı günceller. Senaryo yükleme yalnızca `scenarios/` içindeki dosyalarla sınırlı (mevcut kural).

### 3.4 Durum JSON'u (özet)
```json
{
  "scenario": "final_demo.json", "description": "...",
  "cursor": 6, "total_events": 10, "next_event": {"action": "recover"},
  "processes": [{"name": "P1", "state": "WAITING", "held": {"R1": 1}, "max": {...}, "need": {...},
                 "priority": 1, "group": "deadlock|waiting|free|terminated"}],
  "resources": [{"name": "R1", "total": 1, "available": 0,
                 "allocation": {"P1": 1}, "queue": [["P2", 1]]}],
  "edges": [{"from": "R1", "to": "P1", "kind": "assign", "amount": 1, "cycle": true}],
  "cycles": [["P1", "R2", "P2", "R1"]],
  "deadlocked": ["P1", "P2"],
  "wait_matrix": {"P1": {"P2": "cycle"}, "P3": {"P1": "wait"}},
  "risk": {"level": "CRITICAL", "reasons": ["..."]},
  "safety": {"safe": false, "sequence": []},
  "options": [{"index": 0, "label": "Sonlandır: P1", "cost": 6, "kind": "terminate"}],
  "timeline": [{"step": 0, "level": "LOW", "free_units": 4, "title": "Başlangıç",
                "deadlock": false, "recovery": false}],
  "last": {"title": "...", "decision": "UNSAFE", "note": "..."}
}
```
- **`group` (çakışma ayrımı):** `deadlock` = tespit algoritmasının bulduğu; `waiting` = bekleyen ama deadlock'ta olmayan; `free` = beklemeyen; `terminated`.
- **`wait_matrix`:** Pi, Pj'nin tuttuğu bir kaynağı bekliyorsa `Pi → Pj`; ikisi de aynı döngüdeyse `"cycle"`, değilse `"wait"`.

### 3.5 Tarayıcı tarafı: `src/static/canli/`
| Dosya | Sorumluluk |
|---|---|
| `index.html` | İskelet: üst çubuk, sahne, yan sütun, alt çubuk |
| `canli.css` | İki temanın renk değişkenleri (`[data-theme=dark|light]`), yerleşim |
| `api.js` | `fetch` ile API çağrıları; hata → uyarı baloncuğu |
| `graph.js` | Kuvvet yerleşimi + canlı RAG çizimi, sürükle-bırak |
| `charts.js` | Risk nabzı, doluluk şeritleri, bekleme matrisi |
| `ui.js` | Modlar, anlatı paneli, menüler, klavye kısayolları, karşılaştırma sahnesi |

Kütüphane yok; internet gerekmez. Fontlar sistem fontları (internetsiz çalışması için).

## 4. Modlar ve etkileşimler

**Üst çubuk:** Anlatım · Serbest · Karşılaştır sekmeleri; senaryo seçimi; risk rozeti; koyu/açık tema düğmesi.

**Anlatım modu:** Senaryo seçilir (varsayılan `final_demo.json`). Alt çubuk: ◀ Geri · Oynat/Duraklat · İleri ▶ + "Olay 4 / 10". Klavye: ← → adım, boşluk oynat/duraklat. Oynat ≈2,5 sn arayla ilerler; deadlock olunca durur. "Şimdi ne oldu?" paneli: (1) adım başlığı, (2) sonuç (Banker's kararı ve en ciddi risk nedeni), (3) varsa `note`. Deadlock anında kurtarma seçenekleri kart olarak çıkar; "Uygula" seçeneği uygular.

**Serbest mod:** Mevcut durumdan devam eder ya da "Boş sistem" ile başlar.
- Sürükle-bırak: bir process'i sürükleyip bir kaynağın üstüne bırakmak = o kaynaktan 1 birim istek (sürüklerken process'ten imlece bir ok uzanır). Herhangi bir düğümü sürükleyip boş alana bırakmak yalnızca onu oraya taşır (yerleşimi elle düzeltmek için). Kaynağı bir process'in üstüne bırakmak da yalnızca taşıma sayılır; kaynağı bırakma ve diğer eylemler tıklama menüsünden yapılır.
- Tıklama menüsü: process → "Rx'i iste" (birim seçimiyle), "Rx'i bırak", "Sonlandır"; kaynak → tutanlar ve kuyruk.
- Düğmeler: + Process (ad otomatik, isteğe bağlı Max/öncelik), + Kaynak (birim sayısı), Otomatik kurtar, Geri al.
- Hatalı eylem (ör. bekleyen process'in isteği) → kısa uyarı baloncuğu; durum değişmez.

**Karşılaştır modu:** Ekran ikiye bölünür, iki küçük RAG + ortak kontrol (oynat, adım, sıfırla). Her tarafın altında risk seviyesi ve tek cümlelik açıklama.
1. **Sıralama:** sol `hafta4_deadlock.json` (ters sırayla istek → deadlock), sağ yeni `karsilastirma_ayni_sira.json` (herkes önce R1 sonra R2 ister → deadlock yok). Kaynak sıralamasıyla önlemenin gösterimi.
2. **Tek / çok örnekli kaynak:** sol yeni `karsilastirma_tek_ornek.json` (döngü → deadlock), sağ `hafta4_dongu_deadlock_yok.json` (döngü var, deadlock yok).

İki tarafın adım sayısı farklıysa kısa olan son durumunda bekler.

## 5. Grafikler

**A) Canlı RAG (sahne):**
- Kuvvet yerleşimi: düğümler birbirini iter, kenarlar yay gibi çeker, hafif merkeze çekim. Konumlar düğüm adına göre saklanır; durum değişince graf zıplamaz, süzülerek yeni yerine geçer.
- Process: daire; kenar rengi gruba göre (deadlock kırmızı, waiting turuncu, free yeşil, terminated gri kesikli ve soluk). Kaynak: yuvarlatılmış dikdörtgen, içinde birim noktaları (dolu = verilmiş).
- Atama oku düz; istek oku kesikli ve "yürüyen karınca" animasyonlu (beklemeyi hissettirir). Yeni ok çizilerek belirir.
- **Çakışma bölgesi:** her deadlock grubunun (döngü düğümleri + takılan processler) etrafında yumuşak kırmızı bir bölge; döngü okları parlak kırmızı. Döngü var ama deadlock yoksa bölge ve oklar turuncu.
- Renk tek başına anlam taşımaz: düğüm altında küçük durum etiketi (DEADLOCK / BEKLİYOR / SERBEST).

**B) Risk nabzı (yan sütun üstü):** Her adım bir nokta; dört yatay bant (LOW…CRITICAL) üzerinde basamaklı çizgi; ikinci ince çizgi boş birim sayısı. Deadlock anları kırmızı nokta, kurtarma anları yeşil elmas. Noktaya tıklamak `goto(n)` ile o adıma döner.

**C) Doluluk şeritleri (sekme):** Her kaynak bir satır, her birim bir kutucuk; kutucuk onu tutan process'in kimlik rengini alır (kırmızı/turuncu/yeşil dışında 8 renklik palet); boş birim soluk. Yanında bekleme kuyruğu rozetleri. Renk değişimi yumuşak geçişli.

**D) Bekleme matrisi (sekme):** Satır bekleyen, sütun beklenen process. `cycle` hücreleri kırmızı, `wait` hücreleri turuncu; karşılıklı bekleme köşegene göre simetrik parlar. Hücre üzerine gelince "P1, P2'yi bekliyor (R2 yüzünden)".

## 6. Hata yönetimi
- API: `ValueError`, `KeyError`, `IndexError` → HTTP 400 `{"error": mesaj}`; durum değişmez (motor zaten doğrulamayı değişiklikten önce yapıyor).
- Tarayıcı: 400 → uyarı baloncuğu (4 sn); ağ hatası → "Sunucuya ulaşılamıyor, `python -m src.app` çalışıyor mu?" baloncuğu.
- Sunucu tek kullanıcılı ve yalnızca `127.0.0.1`'de dinliyor (mevcut kural).

## 7. Testler
- **pytest (Python):**
  - `add_process`, `add_resource`, `goto`, `free_units`; yeni eylemlerin geri alınması; aynı adla ekleme hatası.
  - `api.py`: `group` ayrımı (deadlock / waiting / free / terminated), `wait_matrix` (`cycle` ve `wait`), kenar listesi ve `cycle` işaretleri, `timeline`.
  - API adresleri (Flask test istemcisi): durum, eylem, hata → 400, goto, karşılaştırma, klasör dışı senaryo engeli.
  - Mevcut dashboard testleri `/pano` adresine güncellenir; önceki 140 testin hepsi geçmeye devam eder.
- **Tarayıcı (elle + ekran görüntüsü):** Her aşamada Chrome başsız modla ekran görüntüsü alınıp kontrol edilir: anlatım modunda final demo, serbest modda elle deadlock + kurtarma, iki karşılaştırma sahnesi, iki tema.

## 8. Kapsam dışı
- Çok kullanıcılı çalışma, kalıcı kayıt, senaryo düzenleyici (serbest modda kurulan durum dosyaya kaydedilmez).
- Kaçınma modu (Banker's'ın güvensiz isteği engellemesi): yalnızca uyarı, mevcut davranış.
- Mobil düzen: hedef dizüstü ve projeksiyon (en az 1280 px genişlik).
