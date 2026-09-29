# Kod El Kitabı: Tasarım

**Tarih:** 2026-09-29 · **Dal:** `kod-el-kitabi` (main'den; `canli-arayuz` main'e birleştirildi)

## 1. Amaç

Bitmiş Deadlock Guardian projesini ekibin tamamen anlayabileceği, dosya dosya ve satır satır anlatan bir PDF kitap. Kitap GitHub iş akışını, mimariyi ve proje yapısını görsellerle anlatır. Girişte projenin ne olduğunu ve neyi açıkladığını söyler.

1. haftadaki `Deadlock_Guardian_El_Kitabi.pdf` (kavram kitabı) olduğu gibi kalır. Yeni kitap ayrıdır, bitmiş kodu anlatır ve gerekirse kavramlar için eskisine yönlendirir.

**Çıktı:** `04-Kaynaklar/Deadlock_Guardian_Kod_El_Kitabi.pdf` (A4, tahmini 80–100 sayfa).

## 2. İçerik

| # | Bölüm | İçerik |
|---|---|---|
| — | Kapak, okuma yolları, içindekiler, lejant | Hızlı yol (~30 dk: 1, 3, film şeritleri, "sunumda böyle anlat" kutuları) ve derin yol (tamamı); kutu/renk/ikon lejantı |
| 1 | Giriş: proje nedir, neyi açıklar | Deadlock problemi, 4 Coffman koşulu, 3 strateji (önleme / kaçınma / tespit + kurtarma) ve projenin her birini nerede ve nasıl simüle ettiği; neden kontrollü simülasyon |
| 2 | Çalıştırma | Kurulum, `.venv`, `python -m src.app` (5050, 5000 neden değil), `pytest`, konsol aracı, arayüzde ilk 5 dakika (ekran görüntüleriyle) |
| 3 | Büyük resim | Klasör ağacı (katmana göre renkli), katman şeması, **bir isteğin yolculuğu** (sürükle-bırak → `api.js` → Flask → `engine._apply` → `bankers` → `resource` → `detection` → `risk` → `explain` → `serialize` → `ui.js` çizimi), sınıf diyagramı |
| 4 | Çekirdek modüller (tam satır satır) | `process`, `resource`, `event_log`, `turkish`, `detection`, `bankers`, `risk`, `recovery`, `engine`, `explain` |
| 5 | Senaryo dosyaları | JSON biçimi açıklamalı; hikâye alanları (`story`, `part`, `next`, `lesson`, `banker_guard`, `note`, `pause`) |
| 6 | Web sunucusu | `app.py`, `api.py` (önemli fonksiyonlar satır satır); açıklamalı örnek JSON cevabı |
| 7 | Tarayıcı | `api.js`, `graph.js` (kuvvet yerleşimi şekilli), `charts.js`, `callout.js`, `ui.js` (oynatma durum şeması); önemli fonksiyonlar satır satır, diğerleri fonksiyon düzeyinde; CSS özeti |
| 8 | Testler | Strateji, dosya başına ne test edildiği, çalıştırma |
| 9 | Git ve GitHub | Gerçek geçmişten zaman çizelgesi (commit'ler, `hafta-01`…`hafta-11` etiketleri, `canli-arayuz` dalı, birleştirme); komutlar ve ne yaptıkları; haftalık iş akışı |
| Ek A | Yardımcı / eski dosyalar | `dashboard_view`, `html_view`, `graph_view`, `run_scenario`, `simulation`, `state_table`: kısa özet |
| Ek B | Sözlük, dosya dizini | |

### Derinlik (katmanlı)
- **Çekirdek (bölüm 4):** dosyanın tamamı satır numaralı; her 1–8 satırlık blok açıklanır, açıklamasız satır kalmaz (boş satırlar ve yalnızca import satırları dosya girişindeki "bağımlılıklar" kutusunda toplu anlatılabilir).
- **Web ve tarayıcı (6–7):** önemli fonksiyonlar tam satır satır; diğerleri imza + ne yaptığı.
- **Ek A ve CSS:** özet.

### Öne çıkan gösterimler
1. **Algoritma film şeritleri** (3 sayfa grubu): DFS döngü arama, Banker's güvenlik kontrolü, kurtarma maliyeti. Final demo kare kare: küçük RAG çizimi + o anki tablo (Work/Finish/Need ya da ziyaret renkleri) + o an çalışan kod satırı vurgulu.
2. **Kitap ↔ kod:** Silberschatz sözde kodu solda, bizim Python kodumuz sağda, eşleşen satırlar aynı numarayla.
3. **"Sunumda böyle anlat"** kutusu: her çekirdek modülün sonunda 2 cümle.
4. **"Neden böyle yaptık?"** karar kutuları: ekip kararları (MEDIUM tanımı, maliyet formülü, event sourcing, port 5050, koruma kaydı vb.).

## 3. Üretim

Klasör: `04-Kaynaklar/kod_el_kitabi/`

| Dosya | İş |
|---|---|
| `uret.py` | Tek komutla PDF: kaynakları okur, Pygments ile renklendirir, açıklamaları bağlar, bölümleri birleştirir, HTML yazar, Chrome başsız moduyla PDF'e çevirir, içindekiler sayfa numaralarını ikinci geçişte doldurur (pypdfium2 ile başlıkların sayfası okunur). `--kontrol` yalnızca doğrulama yapar. |
| `aciklamalar/<dosya>.md` | Kaynak dosya başına açıklamalar: `## 42-47 · <kısa özet>` başlığı + metin. Başlıkta satır aralığı ve o satırların içeriğinin kısa özeti (hash) bulunur. |
| `bolumler/*.html` | Elle yazılan bölümler (giriş, çalıştırma, büyük resim, senaryolar, testler, Git, ekler) |
| `sekiller.py` | Film şeridi RAG çizimleri ve tabloları gerçek motordan; Git zaman çizelgesi `git log`'dan (SVG) |
| `sablon.css` | A4 baskı tasarımı: kod + açıklama yan yana, kutu stilleri, sayfa sonu kuralları |
| `gorseller/` | Arayüz ekran görüntüleri (Chrome başsız, gerçek uygulamadan) |

Elle çizilen SVG'ler (klasör ağacı, katman şeması, isteğin yolculuğu, sınıf diyagramı, oynatma durum şeması) `bolumler/` içindeki HTML'e gömülür.

**Bağımlılık:** yalnızca mevcut araçlar (Python standart kütüphanesi, Pygments, pypdfium2, Google Chrome). Pygments ve pypdfium2 `requirements.txt`'e "yalnızca 04-Kaynaklar'daki PDF betikleri için" notuyla eklenir (reportlab gibi).

## 4. Doğrulama

`uret.py --kontrol` ve `tests/test_kod_el_kitabi.py` şunlarda başarısız olur:
- Çekirdek modüllerde açıklamasız (boş olmayan, import olmayan) satır.
- Bir açıklama bloğunun hash'i kodun şimdiki hâliyle uyuşmuyor (kod değişti, açıklama eskidi).
- Açıklama bloğu var olmayan satırlara işaret ediyor ya da bloklar çakışıyor.
- Film şeridindeki değerler motorun gerçek çıktısıyla uyuşmuyor (şekiller zaten motordan üretilir; test üretimin hatasız çalıştığını doğrular).

Görsel kontrol: PDF sayfaları pypdfium2 ile görüntüye çevrilip incelenir (taşan kod, kopuk tablo, okunmayan yazı, boş sayfa).

## 5. Kapsam dışı
- Eski kavram kitabının güncellenmesi.
- İngilizce sürüm.
- Kitabın web artifact olarak yayımlanması (istenirse sonra).
- Ekip üyesi adları uydurulmaz: `uret.py` başındaki `HAZIRLAYANLAR = []` listesini kullanıcı doldurur; liste boşsa kapakta bu satır hiç çıkmaz.
