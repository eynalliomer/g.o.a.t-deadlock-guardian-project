---
tags: [deadlock-guardian, arayuz]
tarih: 2026-09-29
---
# Canlı Simülasyon Arayüzü

Proje bittikten sonra sunumda sistemle canlı oynamak için yapılan arayüz. Tasarım: `docs/superpowers/specs/2026-09-29-canli-simulasyon-arayuzu-design.md` · Plan: `docs/superpowers/plans/2026-09-29-canli-simulasyon-arayuzu.md`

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

## Mimari
- **Motor (`src/engine.py`)**: yeni eylemler `add_process`, `add_resource`; `goto(n)` (geçmişin ilk n eylemine dön); her adımda boş birim sayısı. Senaryonun sıradaki olayı `recover` iken kurtarma seçeneği düğmeyle uygulanırsa o olayın yerine geçer.
- **JSON görünümü (`src/api.py`)**: `serialize()` motorun durumunu tarayıcının çizeceği sözlüğe çevirir: çakışma grupları, oklar ve döngü işaretleri, bekleme matrisi, risk seyri, kurtarma seçenekleri. `compare()` iki senaryonun her adımını üretir.
- **Flask (`src/app.py`)**: `/` canlı arayüz, `/api/...` JSON, `/pano` eski dashboard. Hatalı eylem → HTTP 400 + mesaj; durum değişmez.
- **Tarayıcı (`src/static/canli/`)**: `api.js` (sunucuyla konuşma), `graph.js` (kuvvet yerleşimli canlı RAG), `charts.js` (nabız, doluluk, matris), `compare.js` (karşılaştırma), `ui.js` (modlar, anlatı, menüler, klavye), `canli.css` (iki tema).

## Canlı RAG nasıl çalışıyor?
- **Kuvvet yerleşimi:** her karede düğümler birbirini iter (1/d²), oklar yay gibi çeker (doğal uzunluk 210 px), hafif merkeze çekim vardır; processler üste, kaynaklar alta yönelir. "Sıcaklık" (`alpha`) her karede azalır, graf durulur; yeni durum gelince yeniden ısınır. Düğümler adına göre eşlendiği için durum değişince graf zıplamaz, süzülür.
- **Çakışma bölgesi:** her döngünün (ve deadlock'ta ona takılan processlerin) noktalarının dışbükey zarfı, kalın yuvarlak kenarlı bir çokgen olarak çizilir. Deadlock varsa kırmızı, döngü var ama deadlock yoksa turuncu.
- **Oklar:** atama düz, istek kesikli ve "yürüyen karınca" animasyonlu. Aynı çift arasında iki ok olursa ters yönlere bükülür.

## Sunumda nasıl kullanılır?
1. **Anlatım** modunda `final_demo.json`: İleri ▶ ile adım adım. 4. adımda Banker's uyarısı (HIGH), 6. adımda deadlock (CRITICAL, kırmızı bölge). Kurtarma kartlarından birine tıkla; farklı bir seçenek denemek için ◀ Geri.
2. Hoca "şunu yapsan ne olur?" diye sorarsa **Serbest** moda geç: aynı durumdan devam eder. Process'i kaynağa sürükle, düğüme tıklayıp menüden eylem seç.
3. **Karşılaştır**: "Deadlock nasıl önlenir?" sorusuna kaynak sıralaması sahnesi; "Döngü her zaman deadlock mı?" sorusuna tek / çok örnekli sahnesi.

## Doğrulama sırasında bulunan ve düzeltilenler
- Ok başları kalın döngü oklarında çizgi kalınlığıyla büyüyordu → sabit boyutlu ok başı (`markerUnits="userSpaceOnUse"`).
- "Çizilerek belirme" animasyonu çalışmazsa atama okları görünmez kalıyordu → yalnızca opaklıkla belirme; animasyon olmasa da ok görünür.
- Durum etiketleri okların altında kalıyordu → etiket düğümün üstünde, arkasında zemin renginde hale.
- Anlatım modunda kurtarma düğmesinden sonra senaryonun `recover` olayı boşuna ikinci kez çalışıyordu → seçilen kurtarma o olayın yerine geçiyor.
- Hareket hassasiyeti olan kullanıcılar için `prefers-reduced-motion` desteği: animasyonlar kapanır, her şey görünür kalır.

## Testler
178 test (140 önceki + 38 yeni): `tests/test_canli_engine.py`, `tests/test_canli_api.py`, `tests/test_canli_app.py`. Tarayıcı tarafı Chrome başsız moduyla ekran görüntüsü alınarak kontrol edildi (anlatım, deadlock, kurtarma, serbest + açık tema, karşılaştırma, bekleme matrisi).

← [[00-Genel/Proje Ana Sayfa]]
