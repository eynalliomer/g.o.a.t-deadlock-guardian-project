---
tags: [deadlock-guardian, arayuz]
tarih: 2026-09-29
---
# Canlı Simülasyon Arayüzü

Proje bittikten sonra sunumda sistemle canlı oynamak için yapılan arayüz. Tasarım: `docs/superpowers/specs/2026-09-29-canli-simulasyon-arayuzu-design.md` · Plan: `docs/superpowers/plans/2026-09-29-canli-simulasyon-arayuzu.md`

İkinci tur (kutucuklar ve hikâyeler): `docs/superpowers/specs/2026-09-29-anlatim-kutucuklari-design.md` · Plan: `docs/superpowers/plans/2026-09-29-anlatim-kutucuklari.md`

```bash
python -m src.app      # http://127.0.0.1:5050
```

## Kararlar (2026-09-29)
| Konu | Karar |
|---|---|
| Kullanım | Anlatım modu + serbest mod + hafif karşılaştırma sahnesi |
| Çakışanlar | Tek sistemde her zaman ayrılır (deadlock / bekliyor / serbest / sonlandı); iki sistem yan yana ayrı sahnede |
| Canlı grafikler | RAG, risk nabzı, kaynak doluluğu, bekleme matrisi |
| Yerleşim | Büyük RAG sahnesi + sağ sütun (nabız, doluluk / matris sekmesi) + alt anlatı çubuğu |
| Etkileşim | Sürükle-bırak + tıklama menüsü |
| Stil | Koyu varsayılan, açık tema düğmeyle |
| Teknik | Flask JSON API + kütüphanesiz JavaScript/SVG; algoritmalar Python'da kalır |

### İkinci tur (2026-09-29): arayüz karışık bulundu
| Sorun | Karar |
|---|---|
| Anlatım metni alttaki tek satırdaydı, grafiğe bakarken okunmuyordu | Açıklama **kutucukları**: düğüme çizgiyle bağlı, sahnenin sol sütununda; graf sağa kayar, kutucuk grafiği örtmez |
| "Oynat" yalnızca olayları akıtıyordu | **3 hikâye × 2 perde** (Ne oldu? / Nasıl önlerdik?); sıradan adımlar 4 sn'de geçer, kritik anlarda (UNSAFE, deadlock, kurtarma, perde sonu) kart "Devam ▶" bekler |
| Serbest modda olumsuz sonucun nedeni anlatılmıyordu | Her sonuç için "neden + nasıl önlenirdi" kutucuğu; geçersiz işlemde hata kutucuğu; **🛡 Banker's koruması** anahtarı (avoidance) |
| Karşılaştır modu anlaşılmadı | Kaldırıldı; dersleri 1. ve 3. hikâyenin önleme perdesine taşındı |
| Tempo hızlı, yazı çok (kullanıcı denemesi) | Adım arası 4 sn; kutucuklar tek can alıcı cümle, dersler tek satır; P1/R2 gibi adlar grafikteki renkleriyle çip olarak; deadlock döngüsü çip zinciri; otomatik ilerlemede kutucuğun altında geri sayım çizgisi |

## Mimari
- **Motor (`src/engine.py`)**: yeni eylemler `add_process`, `add_resource`; `goto(n)` (geçmişin ilk n eylemine dön); her adımda boş birim sayısı. Senaryonun sıradaki olayı `recover` iken kurtarma seçeneği düğmeyle uygulanırsa o olayın yerine geçer. **Banker's koruması:** `"guard": true` taşıyan (ya da `banker_guard` senaryosundaki) bir acquire UNSAFE ise istek verilmez, durum değişmez, adım `refused` olarak geçmişe yazılır. Koruma eylemin içinde saklandığı için geri alma/yeniden oynatma aynı sonucu verir.
- **Açıklama motoru (`src/explain.py`)**: son adıma bakıp kutucuğun türünü (info, wait, unsafe, deadlock, recovery, refused, finish, error), başlığını, "neden" satırlarını, "nasıl önlenirdi" ipucunu, bağlanacağı düğümü ve oynatmanın durup durmayacağını üretir. UNSAFE ve red kutucuklarındaki "kim bitemez, neyi eksik" bilgisi Banker's'ın Work/Finish döngüsü (`run_to_completion`) yeniden çalıştırılarak bulunur.
- **JSON görünümü (`src/api.py`)**: `serialize()` motorun durumunu tarayıcının çizeceği sözlüğe çevirir: çakışma grupları, oklar ve döngü işaretleri, bekleme matrisi, risk seyri, kurtarma seçenekleri, `explain` ve `story`. `story_list()` üç hikâyeyi ve perde dosyalarını verir.
- **Flask (`src/app.py`)**: `/` canlı arayüz, `/api/...` JSON (`/api/stories` dahil), `/pano` eski dashboard. Hatalı eylem → HTTP 400 + mesaj + hata kutucuğu; durum değişmez.
- **Tarayıcı (`src/static/canli/`)**: `api.js` (sunucuyla konuşma), `graph.js` (kuvvet yerleşimli canlı RAG), `charts.js` (nabız, doluluk, matris), `callout.js` (kutucuklar), `ui.js` (hikâye oynatma, tempo, şerit, menüler, klavye), `canli.css` (iki tema).
- **Hikâyeler (`scenarios/hikaye{1,2,3}_{deadlock,onleme}.json`)**: senaryo dosyasına `story`, `part`, `part_title`, `next`, `lesson`, `banker_guard` alanları; olaylara `note` (anlatıcı notu) ve `pause`.

## Canlı RAG nasıl çalışıyor?
- **Kuvvet yerleşimi:** her karede düğümler birbirini iter (1/d²), oklar yay gibi çeker (doğal uzunluk 210 px), hafif merkeze çekim vardır; processler üste, kaynaklar alta yönelir. Ayrıca sert bir çarpışma kuralı: iki düğüm 110 px'ten fazla yaklaşamaz (bağlantısız düğümler üst üste binmesin). Kutucuk açıkken graf sol sütunu boşaltır: düğümler orantılı olarak sağa taşınır. "Sıcaklık" (`alpha`) her karede azalır, graf durulur; yeni durum gelince yeniden ısınır. Düğümler adına göre eşlendiği için durum değişince graf zıplamaz, süzülür.
- **Çakışma bölgesi:** her döngünün (ve deadlock'ta ona takılan processlerin) noktalarının dışbükey zarfı, kalın yuvarlak kenarlı bir çokgen olarak çizilir. Deadlock varsa kırmızı, döngü var ama deadlock yoksa turuncu.
- **Oklar:** atama düz, istek kesikli ve "yürüyen karınca" animasyonlu. Aynı çift arasında iki ok olursa ters yönlere bükülür.

## Sunumda nasıl kullanılır?
1. **Anlatım** açılışta Hikâye 1'in giriş kartını gösterir → **▶ Oynat**. Sıradan adımlar kendiliğinden geçer; kritik anlarda kart durur, anlat, **Devam ▶** (ya da boşluk).
   - Deadlock kartında önerilen kurtarma "Devam ▶"dır; başka bir seçeneğe tıklayıp farklı sonucu göstermek mümkün (◀ Geri ile dön).
   - Perde 1 bitince ders kartı → "Perde 2: Nasıl önlerdik? ▶". Perde 2 bitince "Sıradaki hikâye ▶". ⏭ ile hikâye atlanabilir.
2. Hoca "şunu yapsan ne olur?" diye sorarsa **Serbest** moda geç: aynı durumdan devam eder. Process'i kaynağa sürükle; olumsuz sonuçta kutucuk nedenini anlatır. **🛡 Banker's koruması**nı açıp aynı isteği tekrar dene: bu sefer reddedilir.
3. Alttaki şeritte bir noktaya ya da risk nabzında bir noktaya tıklamak o adıma döndürür.

## Doğrulama sırasında bulunan ve düzeltilenler
- Ok başları kalın döngü oklarında çizgi kalınlığıyla büyüyordu → sabit boyutlu ok başı (`markerUnits="userSpaceOnUse"`).
- "Çizilerek belirme" animasyonu çalışmazsa atama okları görünmez kalıyordu → yalnızca opaklıkla belirme; animasyon olmasa da ok görünür.
- Durum etiketleri okların altında kalıyordu → etiket düğümün üstünde, arkasında zemin renginde hale.
- Anlatım modunda kurtarma düğmesinden sonra senaryonun `recover` olayı boşuna ikinci kez çalışıyordu → seçilen kurtarma o olayın yerine geçiyor.
- Hareket hassasiyeti olan kullanıcılar için `prefers-reduced-motion` desteği: animasyonlar kapanır, her şey görünür kalır.
- (İkinci tur) Düğüm yanına konan balon grafiği örtüyordu → kutucuklar sol sütunda, graf sağa kayar. Bağlantı çizgisi düğümlerin üstünden geçiyordu → çizgi SVG'de düğümlerin arkasındaki katmanda. Bağlantısız düğümler üst üste biniyordu → çarpışma kuralı; kutucuk açılınca düğümler sınıra yığılmak yerine orantılı taşınıyor. Başlıkta ve ikonda çift simge → başlıktan kaldırıldı.

## Testler
216 test: ilk turun 38 testi + ikinci tur `tests/test_guard.py` (5), `tests/test_explain.py` (13), `tests/test_stories.py` (16) ve API/app güncellemeleri (karşılaştırma testleri kaldırıldı). Tarayıcı tarafı: Chrome başsız moduyla ekran görüntüleri (üç hikâyenin durma kartları, perde sonu, serbest mod, açık tema) ve Chrome DevTools Protocol ile gerçek tıklama/sürükleme denemesi: Oynat → kendiliğinden ilerleme → deadlock'ta durma → Devam → Perde 2 → Hikâye 2; serbest modda hata, UNSAFE, deadlock ve 🛡 red kutucukları.

← [[00-Genel/Proje Ana Sayfa]]
