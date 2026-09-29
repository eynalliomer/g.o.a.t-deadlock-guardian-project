# Kod El Kitabı: Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bitmiş projeyi dosya dosya ve satır satır anlatan `04-Kaynaklar/Deadlock_Guardian_Kod_El_Kitabi.pdf` kitabını, kodla uyumu testle korunan bir üreticiyle hazırlamak.

**Architecture:** `04-Kaynaklar/kod_el_kitabi/uret.py`, `bolumler/*.html` dosyalarını sırayla birleştirir. İçlerindeki yer tutucuları (`<!--DOSYA ...-->`, `<!--SEKIL ...-->`, `<!--ICINDEKILER-->`) şunlarla doldurur: `aciklamalar/*.md`'den gelen renkli kod + açıklama blokları, `sekiller.py`'nin gerçek motordan ürettiği SVG'ler ve içindekiler. Chrome başsız moduyla PDF basar. İçindekiler sayfa numaralarını ikinci geçişte, PDF metnindeki gizli işaretlerden (pypdfium2) okur. Her açıklama bloğu kapsadığı satırların kısa hash'ini taşır. `--kontrol` ve pytest, eskiyen ya da eksik açıklamayı yakalar.

**Tech Stack:** Python 3.14, Pygments 2.21, pypdfium2, Google Chrome 154 (headless `--print-to-pdf`, CSS `@page` kenar kutuları), pytest.

**Spec:** `docs/superpowers/specs/2026-09-29-kod-el-kitabi-design.md`

---

## Dosya haritası

| Dosya | İş |
|---|---|
| `04-Kaynaklar/kod_el_kitabi/uret.py` | Ayrıştırma (`oku`), doğrulama (`kontrol`), iskelet (`iskelet`), kod render'ı (`dosya_bolumu`), birleştirme, PDF (iki geçiş) |
| `04-Kaynaklar/kod_el_kitabi/sekiller.py` | `rag_svg`, `film_dfs`, `film_bankers`, `film_maliyet`, `git_zaman`, `klasor_agaci` |
| `04-Kaynaklar/kod_el_kitabi/ekran.py` | Uygulamayı iş parçacığında başlatıp Chrome ile arayüz ekran görüntüleri alır → `gorseller/*.png` |
| `04-Kaynaklar/kod_el_kitabi/sablon.css` | A4 baskı tasarımı |
| `04-Kaynaklar/kod_el_kitabi/bolumler/NN_*.html` | Elle yazılan bölümler + yer tutucular |
| `04-Kaynaklar/kod_el_kitabi/aciklamalar/*.md` | Dosya başına satır aralığı açıklamaları |
| `src/detection.py` (değişir) | `find_cycle` ve `run_to_completion` için isteğe bağlı `trace` parametresi |
| `tests/test_kod_el_kitabi.py` (yeni) | `kontrol()` boş, iskelet/hash, trace kancaları, şekiller üretilebiliyor |
| `requirements.txt` (değişir) | pygments, pypdfium2 notlu |

## Açıklama dosyası biçimi

```markdown
# src/risk.py
Dosyanın amacı (amaç kutusu olur). **kalın**, `kod`, "- " ile liste.

## 1-8 @3fa2c1 · Kısa blok başlığı
Bu satırların açıklaması.

## neden: MEDIUM neden iki koşul?
Karar kutusu metni.

## sunum
"Sunumda böyle anlat" kutusu metni.
```

`@hash` = kapsanan satırların (sağ boşlukları kırpılmış, `\n` ile birleştirilmiş) sha1'inin ilk 6 hanesi. Çekirdek dosyalarda boş olmayan her satır bir bloğun içinde olmalı.

---

### Task 1: Üretici çekirdeği: ayrıştırma, hash, doğrulama, iskelet

**Files:** Create `04-Kaynaklar/kod_el_kitabi/uret.py` · Test `tests/test_kod_el_kitabi.py`

- [ ] **Step 1: Failing test**

```python
"""Kod el kitabı: açıklamalar kodla uyumlu mu, üretici ve şekiller çalışıyor mu."""
import importlib.util
from pathlib import Path

KITAP = Path(__file__).resolve().parents[1] / "04-Kaynaklar" / "kod_el_kitabi"


def _yukle(ad):
    spec = importlib.util.spec_from_file_location(ad, KITAP / f"{ad}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


uret = _yukle("uret")


def test_ozet_sag_boslugu_yok_sayar():
    assert uret.ozet(["a  ", "b"]) == uret.ozet(["a", "b"]) != uret.ozet(["a", "c"])


def test_ayristirma(tmp_path):
    md = tmp_path / "x.md"
    md.write_text("# src/turkish.py\nGiriş metni.\n\n## 1-4 @abcdef · Başlık\nMetin.\n\n"
                  "## neden: Neden?\nÇünkü.\n\n## sunum\nİki cümle.\n", encoding="utf-8")
    a = uret.oku(md)
    assert a.kaynak == "src/turkish.py" and a.giris.strip() == "Giriş metni."
    assert [(b.bas, b.son, b.hash, b.baslik) for b in a.bloklar] == [(1, 4, "abcdef", "Başlık")]
    assert [(k[0], k[1]) for k in a.kutular] == [("neden", "Neden?"), ("sunum", "")]


def test_iskelet_hashleri_dogru():
    satirlar = (uret.KOK / "src/turkish.py").read_text(encoding="utf-8").splitlines()
    for line in uret.iskelet("src/turkish.py").splitlines():
        m = uret.BLOK.match(line)
        if m:
            bas, son = int(m[1]), int(m[2])
            assert son - bas < 8 and m[3] == uret.ozet(satirlar[bas - 1:son])


def test_aciklamalar_kodla_uyumlu():
    assert uret.kontrol() == []
```

- [ ] **Step 2:** `python -m pytest tests/test_kod_el_kitabi.py -q` → FAIL (dosya yok).
- [ ] **Step 3: Implement** `uret.py`: sabitler (`KITAP`, `KOK`, `CIKTI`, `CHROME`, `CEKIRDEK`, `HAZIRLAYANLAR = []`), `ozet`, dataclass `Blok(bas, son, hash, baslik, metin)`, `Aciklama(kaynak, giris, bloklar, kutular)`, `oku(md_path)`, `kontrol()` (şu hatalar: çekirdek dosyanın açıklaması yok; kaynak yok; aralık dosya dışında; bloklar sırasız/çakışık; hash uyuşmuyor "kod değişti"; çekirdekte açıklamasız satır aralıkları), `iskelet(kaynak)` (boş satırlarda ve `def`/`class`/`function` başlarında böl, en çok 8 satır; `## a-b @hash · ` satırları üretir), `main()` bayrakları `--kontrol`, `--iskelet <yol>`. Açıklama dosyası yokken `kontrol()` her çekirdek dosya için hata döner; bu yüzden test 4 Task 6 bitene kadar kırmızı kalır (beklenen; o test Task 6'da yeşile döner).
- [ ] **Step 4:** İlk üç test PASS.
- [ ] **Step 5:** `git commit -m "Kod el kitabı: üretici iskeleti (ayrıştırma, hash, doğrulama)"`

### Task 2: Trace kancaları ve şekiller

**Files:** Modify `src/detection.py` · Create `04-Kaynaklar/kod_el_kitabi/sekiller.py` · Test ekle `tests/test_kod_el_kitabi.py`

- [ ] **Step 1: Tests**

```python
from src.detection import build_rag, find_cycle, run_to_completion
from src.engine import Simulation


def _demo(n):
    sim = Simulation.from_file("scenarios/final_demo.json")
    for _ in range(n):
        sim.step()
    return sim


def test_dfs_izi_dongu_bulunana_kadar():
    olaylar = []
    cycle = find_cycle(build_rag(_demo(6).resource_list), trace=lambda *e: olaylar.append(e))
    assert cycle is not None and olaylar[0][0] == "gri" and olaylar[-1][0] == "dongu"


def test_work_finish_izi():
    olaylar = []
    order, stuck = run_to_completion({"R1": 1}, {"A": {"R1": 1}, "B": {"R1": 2}}, {"A": {"R1": 1}, "B": {}},
                                     {"A": False, "B": False}, trace=lambda *e: olaylar.append(e))
    assert order == ["A", "B"] and [e[0] for e in olaylar] == ["A", "B"]


sekiller = _yukle("sekiller")


def test_sekiller_uretiliyor():
    for f in (sekiller.film_dfs, sekiller.film_bankers, sekiller.film_maliyet, sekiller.git_zaman, sekiller.klasor_agaci):
        html = f()
        assert "<svg" in html or "<table" in html
```

- [ ] **Step 2:** FAIL.
- [ ] **Step 3: Implement.**
  - **`find_cycle(graph, trace=None)`:** Şu anlarda `trace(olay, düğüm, list(path))` çağrılır:
    - `"gri"`: düğüm yola girdiğinde
    - `"geri"`: gri bir komşu görüldüğünde
    - `"siyah"`: düğüm bittiğinde
    - `"dongu"`: döngü döndürülürken
  - **`run_to_completion(..., trace=None)`:** Her bitişte `trace(ad, work_önce, demand[ad])` çağrılır.
  - **`sekiller.py`:**
    - `rag_svg(state, renk=None, vurgu=None)`: sabit yerleşim; processler üst sırada, kaynaklar alt sırada. Atama okları düz, istek okları kesikli; döngü okları kırmızı. `renk` parametresi düğüm dolgularını, `vurgu` parametresi kalın çizilecek okları belirler.
    - `film_dfs()`: final demo 6. adım; her iz olayı için bir kare (mini RAG, düğüm renkleri, yığın, ilgili kod satırı numarası).
    - `film_bankers()`: final demo 3. adımdan sonra P2→R2 isteği varsayımı; Need tablosu ve Work/Finish kareleri; sonuç UNSAFE. Karşılaştırma için 2. adımdaki bir SAFE istek de gösterilir.
    - `film_maliyet()`: 6. adımdaki `recovery_options` tablosu (öncelik×10, −birim×2, +kurban×5, toplam); 0. seçenek uygulanınca tespitin yeniden çalışması.
    - `git_zaman()`: `git log --reverse --date=short` ve etiketlerden dikey zaman çizelgesi SVG.
    - `klasor_agaci()`: gerçek depo listesinden katmana göre renkli ağaç HTML'i.
    - Kod satır numaraları sabit yazılmaz; `satir(kaynak, parca)` fonksiyonu kaynakta parçayı arayıp bulur.
- [ ] **Step 4:** `python -m pytest -q` → yeni testler PASS (kontrol testi hâlâ kırmızı, beklenen).
- [ ] **Step 5:** `git commit -m "Kod el kitabı: trace kancaları ve motordan üretilen şekiller"`

### Task 3: Render ve PDF

**Files:** Modify `uret.py` · Create `sablon.css`, `bolumler/00_kapak.html`

- [ ] `renkli(kaynak)`: Pygments ile dosyanın tamamını renklendirir (`HtmlFormatter(nowrap=True)`), satırlara böler ve satır başına HTML döndürür.
- [ ] `dosya_bolumu(aciklama)`:
  - Dosya başlığı ve amaç kutusu.
  - Her blok için şunlar gösterilir: numaralı işaret, kod paneli (satır numarası + renkli kod, tam genişlik) ve altında açıklama.
  - Çekirdek olmayan dosyalarda iki blok arasında atlanan satırlar için "⋯ satır a–b" işareti konur.
  - Kutular dosya sonunda gösterilir: `neden` (mavi), `sunum` (turuncu), `dikkat` (kırmızı).
- [ ] `md(metin)`: paragraf, `- ` listesi, `**kalın**`, `` `kod` `` desteklenir. Önce HTML kaçışı yapılır.
- [ ] `birlestir()`:
  - `bolumler/*.html` dosyalarını ad sırasıyla okur.
  - Yer tutucuları değiştirir: `<!--DOSYA yol-->`, `<!--SEKIL ad-->`, `<!--ICINDEKILER-->`, `<!--HAZIRLAYANLAR-->`.
  - h1 ve h2 başlıklarına kimlik verir ve gizli işaret ekler (`§§h12§§`, beyaz, 1px).
- [ ] `pdf()`:
  1. HTML geçici bir dosyaya yazılır.
  2. Chrome ile basılır: `--headless=new --no-pdf-header-footer --generate-pdf-document-outline --print-to-pdf`.
  3. pypdfium2 ile her sayfanın metni okunur, işaretlerin hangi sayfada olduğu bulunur.
  4. İçindekiler numaralarıyla yeniden basılır. İçindekilerde sabit genişlikli numara kullanılır, sayfa kaymaz.
- [ ] `sablon.css`:
  - Sayfa: `@page` A4, kenar boşlukları, `@bottom-right` sayfa numarası. `:first` (kapak) sayfasında numara yok.
  - Tipografi: Helvetica/Arial; kod için Menlo 7.6pt.
  - Kod paneli: satır numaraları, `white-space: pre-wrap`, `break-inside: avoid`.
  - Öğeler: kutular, film şeridi ızgarası, tablolar, içindekiler noktalı çizgileri.
  - Renkler baskıya uygun olmalı, koyu zemin kullanılmaz.
- [ ] Doğrulama: `python uret.py` ile yalnızca kapak ve tek bir örnek dosya bölümü (`src/turkish.py`, geçici açıklamayla) basılır. PDF sayfaları görüntüye çevrilip incelenir: sayfa numarası, renkli kod, kutu ve içindekiler.
- [ ] `git commit -m "Kod el kitabı: HTML/CSS şablonu ve iki geçişli PDF"`

### Task 4: Ekran görüntüleri

**Files:** Create `ekran.py`, `gorseller/*.png`

- [ ] `ekran.py`:
  - `create_app()` uygulamasını `werkzeug.serving.make_server` ile 127.0.0.1:5061'de bir iş parçacığında başlatır.
  - Her görüntü için durumu `urllib` ile `/api/load`, `/api/step` ve `/api/action` üzerinden hazırlar.
  - Chrome ile şu ayarlarla ekran görüntüsü alır: `--screenshot`, `--window-size=1440,900`, `--force-prefers-reduced-motion`, `--virtual-time-budget=6000`.
  - Alınacak görüntüler:
    - `01_giris`: hikâye 1 başlangıcı
    - `02_bekleme`: hikâye 1, 3. adım
    - `03_deadlock`: hikâye 1, 4. adım
    - `04_kurtarma`: hikâye 1, 5. adım
    - `05_unsafe`: hikâye 2, 4. adım
    - `06_red`: hikâye 2 önleme, 4. adım
    - `07_dongu_deadlock_yok`: hikâye 3 önleme, 7. adım
    - `08_serbest_acik`: serbest mod, açık tema, korumalı red
    - `09_perde_sonu`: hikâye 1, 10. adım
- [ ] Her görüntü incelenir.
- [ ] `git commit -m "Kod el kitabı: arayüz ekran görüntüleri"`

### Task 5: Giriş, çalıştırma, büyük resim

**Files:** `bolumler/00_kapak.html`, `01_okuma.html`, `02_giris.html`, `03_calistirma.html`, `04_buyuk_resim.html`

- [ ] **Kapak:** başlık, alt başlık, tarih, `<!--HAZIRLAYANLAR-->`, GitHub adresi.
- [ ] **Okuma yolları + lejant:** hızlı yol ve derin yol; kutu türlerinin örnekleri.
- [ ] **Giriş:**
  - deadlock problemi (yemek yiyen filozoflar yerine kendi 2P/2R örneğimiz)
  - dört Coffman koşulu, her birinin projede nerede göründüğü
  - üç strateji tablosu: strateji → projedeki karşılığı → dosya → hangi hikâye
  - kontrollü simülasyonun gerekçesi
  - projenin açıklamadığı şeyler: gerçek OS çekirdeği, zamanlayıcı
- [ ] **Çalıştırma:**
  - komutlar ve beklenen çıktılar
  - 5050 portu
  - ilk 5 dakika: ekran görüntüleri 01–04 ile anlatılır
  - sorun giderme tablosu
- [ ] **Büyük resim:**
  - `<!--SEKIL klasor_agaci-->`
  - katman şeması SVG'si (4 katman, oklar)
  - "isteğin yolculuğu": P2'yi R2'ye sürüklemenin 11 durağı; her durakta dosya, fonksiyon ve satır aralığı (satır numaraları kontrol sırasında gerçek kodla doğrulanır)
  - sınıf diyagramı SVG'si: Process, Resource, Step, Analysis, Simulation, RecoveryOption, DeadlockReport
- [ ] `git commit -m "Kod el kitabı: giriş, çalıştırma ve büyük resim bölümleri"`

### Task 6: Çekirdek modüllerin açıklamaları

**Files:** `aciklamalar/{process,resource,event_log,turkish,detection,bankers,risk,recovery,engine,explain}.md` · `bolumler/05_cekirdek.html`

- [ ] Her dosya için şu adımlar izlenir:
  1. `python uret.py --iskelet src/<x>.py` ile iskelet üretilir.
  2. Bloklar anlamlı sınırlarda birleştirilir ya da bölünür (en çok ~8 satır). Hash'ler yeniden alınır.
  3. Her blok açıklanır: ne yapıyor ve neden böyle. Doğrudan satır ve değişken adlarına atıf yapılır.
  4. En az bir `neden:` kutusu ve bir `sunum` kutusu eklenir.
- [ ] `05_cekirdek.html`:
  - Bölüm girişi ve bağımlılık sırası şeması.
  - Her dosya için `<!--DOSYA src/x.py-->`.
  - `detection`'dan sonra `<!--SEKIL film_dfs-->` ve "kitap ↔ kod" tablosu (Silberschatz 8.7.2 sözde kodu ↔ `detect_deadlock`/`run_to_completion`).
  - `bankers`'tan sonra `<!--SEKIL film_bankers-->` ve kitap ↔ kod (8.6.3.1 / 8.6.3.2).
  - `recovery`'den sonra `<!--SEKIL film_maliyet-->`.
- [ ] `python uret.py --kontrol` → hata yok. `python -m pytest -q` → hepsi geçer (kontrol testi yeşile döner).
- [ ] Commit'ler iki grup halinde atılır: (process, resource, event_log, turkish, detection) ve (bankers, risk, recovery, engine, explain).

### Task 7: Senaryolar, web sunucusu, tarayıcı

**Files:** `aciklamalar/{api,app,api_js,graph_js,charts_js,callout_js,ui_js}.md` · `bolumler/06_senaryolar.html`, `07_web.html`, `08_tarayici.html`

- [ ] **Senaryolar:** `final_demo.json` ve `hikaye2_onleme.json`'dan açıklamalı JSON örnekleri; alan tablosu.
- [ ] **Web sunucusu:**
  - `app.py`: `create_app`, `api()`, `api_action` ve rota tablosu.
  - `api.py`: `serialize`, `_wait_matrix`, `_story`, `story_list`.
  - Açıklamalı örnek JSON cevabı: hikâye 1, 4. adım; `serialize` çıktısından alınıp kısaltılır.
- [ ] **Tarayıcı:**
  - `graph.js`: `update`, `simulate`, `separate`, `setInset`, `drawHulls`, sürükle-bırak; kuvvetler şekille anlatılır.
  - `callout.js`: tamamı.
  - `ui.js`: `refresh`, `render`, oynatma temposu (`waitingForCard`, `schedule`, `next`, `play`), `showNarration`, `showFree`, `act`.
  - `api.js`, `charts.js`: fonksiyon düzeyinde.
  - Oynatma durum şeması SVG'si.
  - CSS özeti: renk token'ları, iki tema, azaltılmış hareket.
- [ ] `--kontrol` temiz.
- [ ] `git commit`

### Task 8: Testler, Git, ekler

**Files:** `bolumler/09_testler.html`, `10_git.html`, `11_ekler.html`

- [ ] **Testler:** test dosyası tablosu (dosya, test sayısı, ne doğruluyor). Sayılar `pytest --collect-only -q`'dan alınır. TDD örneği olarak `test_guard.py` kullanılır. Çalıştırma ve kapsam komutları eklenir.
- [ ] **Git:**
  - `<!--SEKIL git_zaman-->`
  - kavramlar: depo, commit, dal, etiket, uzak depo
  - komut tablosu: `status`, `add`, `commit`, `log`, `tag`, `push`, `push --tags`, `branch`, `checkout -b`, `merge --ff-only`
  - haftalık iş akışımız: hafta sonunda commit, `hafta-XX` etiketi, push
  - `canli-arayuz` ve `kod-el-kitabi` dallarının hikâyesi
  - `.gitignore` ne işe yarar
  - GitHub adresi
- [ ] **Ekler:**
  - A: yardımcı/eski dosyalar tablosu
  - B: sözlük
  - C: dosya dizini (dosya → bölüm/sayfa bağlantısı)
- [ ] `git commit`

### Task 9: Üretim, görsel kontrol, son işler

- [ ] `requirements.txt`'e şunlar eklenir: `pygments  # yalnızca 04-Kaynaklar'daki PDF betikleri için`, `pypdfium2  # ...`.
- [ ] `python 04-Kaynaklar/kod_el_kitabi/uret.py` → PDF.
- [ ] Bütün sayfalar 100 dpi PNG'ye çevrilir ve incelenir. Aranacak kusurlar: taşan kod, bölünmüş kutu, boş sayfa, okunmayan şekil, içindekiler numaraları. Düzeltilir ve tekrar incelenir.
- [ ] `01-Notlar/Kod El Kitabı.md` notu yazılır: nasıl üretilir, nasıl güncellenir, `HAZIRLAYANLAR`. README'ye tek satır eklenir.
- [ ] `python -m pytest -q` → hepsi geçer.
- [ ] `git commit`
