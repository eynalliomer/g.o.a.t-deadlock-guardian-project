# Anlatım Kutucukları ve Hikâyeler: Tasarım

**Tarih:** 2026-09-29 · **Dal:** `canli-arayuz` · **Önceki tasarım:** `2026-09-29-canli-simulasyon-arayuzu-design.md`

## 1. Sorun

Canlı arayüz karışık bulundu:
- **Anlatım:** "Oynat" olayları 2,5 sn'de bir akıtıyor; açıklama alttaki tek metin satırında, göz grafikteyken okunmuyor.
- **Serbest:** olumsuz bir sonuç (bekleme, UNSAFE, deadlock, geçersiz işlem) yalnızca küçük bir uyarı baloncuğu; *neden* olduğu ve *nasıl önleneceği* anlatılmıyor.
- **Karşılaştır:** hangi soruya cevap verdiği yazmıyor, anlaşılmadı.

## 2. Kararlar

| Konu | Karar |
|---|---|
| Modlar | Yalnızca **Anlatım** ve **Serbest**. Karşılaştır kaldırılır; dersleri hikâyelerin "önleme" perdesine taşınır. |
| Anlatım içeriği | 3 elle yazılmış hikâye; her "Oynat" (hikâye bittiğinde) sıradakini açar: 1 → 2 → 3 → 1. |
| Hikâye yapısı | Perde 1 "Ne oldu?" (istek → uyarı → deadlock → kurtarma), Perde 2 "Nasıl önlerdik?" (aynı sistem, tek fark, deadlock yok). |
| Tempo | Kendi akar (2,5 sn); kritik anlarda durur, büyük kart + "Devam ▶". |
| Kutucuklar | Grafikteki ilgili düğüme bağlı konuşma balonu; metni Python (`src/explain.py`) üretir. |
| Serbest mod | Her işlemden sonra aynı açıklama motoru; olumsuzsa büyük kart (neden + nasıl önlenirdi). |
| Banker's koruması | Serbest modda üst çubukta anahtar. Açıkken UNSAFE istek reddedilir (avoidance); kapalıyken verilir ve açıklanır. |

## 3. Hikâyeler

Her hikâye iki senaryo dosyasıdır. Perde 1 dosyası `"next"` ile Perde 2'yi gösterir. Yeni senaryo alanları (hepsi opsiyonel, eski senaryolar etkilenmez):

```json
{
  "story": "Ters sıra",
  "part": 1,
  "part_title": "Ne oldu?",
  "next": "hikaye1_onleme.json",
  "lesson": "Perde sonunda gösterilen tek cümlelik ders",
  "banker_guard": false
}
```

Olaylara opsiyonel `"pause": true` eklenebilir (kritik anların dışında elle durdurma).

### Hikâye 1: Ters sıra (`hikaye1_deadlock.json` → `hikaye1_onleme.json`)
- R1, R2 (tek birim); P1, P2 (öncelikler eşit).
- Perde 1: P1←R1, P2←R2, P1→R2 (bekler), P2→R1 → **deadlock** (döngü R1→P1→R2→P2). `recover` → maliyetler eşit (8), eşitlikte geri alma önce: **Geri al: R1, sahibi P1**. Sonra P2 bırakır, P1 R1'i yeniden alır, bitirir. Son risk LOW.
- Perde 2 (önleme: **kaynak sıralaması**): herkes önce R1, sonra R2 ister (eski `karsilastirma_ayni_sira.json` olayları). P2 R1'i beklerken hiçbir şey tutmaz; döngü kurulamaz.
- Ders: "Herkes kaynakları aynı sırayla isterse bekleme zinciri geri dönüp kapanamaz: döngü yoksa deadlock yok."

### Hikâye 2: Banker's uyarısı (`hikaye2_deadlock.json` → `hikaye2_onleme.json`)
- Perde 1: bugünkü `final_demo.json` ile aynı olaylar (4. olayda UNSAFE, 6. olayda deadlock, `recover` → P1 sonlandırılır).
- Perde 2 (önleme: **Banker's koruması**): `"banker_guard": true`. Aynı olaylar; P2'nin R2 isteği UNSAFE olduğu için **reddedilir**, P2 bir şey tutmadan bekler. P1 işini bitirir, bıraktıkları P3'e geçer; P2 sonra tekrar ister, bu sefer SAFE. Hiç deadlock yok, son risk LOW.
- Ders: "Banker's, isteği vermeden önce 'herkes yine bitebilir mi?' diye bakar; bakamıyorsa bekletir. Uyarıyı dinlemek deadlock'u önler."

### Hikâye 3: Üçlü zincir (`hikaye3_deadlock.json` → `hikaye3_onleme.json`)
- R1, R2, R3 (tek birim); P1, P2 öncelik 3, P3 öncelik 1.
- Perde 1: P1←R1, P2←R2, P3←R3, P1→R2, P2→R3, P3→R1 → **üç process'lik deadlock** (R1→P1→R2→P2→R3→P3). Seçenekler: P3'le ilgili olanlar 8, diğerleri 28 → **Geri al: R3, sahibi P3** (düşük öncelikli kurban). Sonra zincir çözülür, herkes bitirir, son risk LOW.
- Perde 2 (önleme: **fazladan birim**): R1'in 2 birimi var, ikinci birimi zincirde olmayan P4 tutuyor. Aynı istekler → **döngü var ama deadlock yok** (turuncu bölge, risk MEDIUM). P4 R1'i bırakınca P3 devam eder, zincir çözülür, son risk LOW.
- Ders: "Çok birimli kaynakta döngü deadlock demek değildir: döngünün dışındaki biri birimi bırakınca zincir çözülür."

Kesin olay listeleri uygulama sırasında motorla çalıştırılarak sabitlenir; testler bu değişmezleri (bölüm 7) doğrular.

## 4. Açıklama motoru (`src/explain.py`)

Saf fonksiyonlar; motoru değiştirmez, `Simulation`'ı ve son `Step`'i okur.

```python
explain_step(sim) -> dict | None     # son adımın açıklaması (geçmiş boşsa None)
explain_error(message, action) -> dict  # geçersiz işlem açıklaması
```

Açıklama sözlüğü:

```python
{
  "kind": "info" | "wait" | "unsafe" | "deadlock" | "recovery" | "refused" | "finish" | "error",
  "title": str,            # tek satır başlık
  "lines": [str],          # 1-3 satır "neden"
  "hint": str | None,      # "Nasıl önlenirdi?" / "Ne yapabilirsin?"
  "target": str | None,    # balonun bağlanacağı düğüm adı
  "note": str | None,      # senaryodaki elle yazılmış anlatıcı notu
  "pause": bool,           # anlatımda oynatma burada durur mu
}
```

Tür seçimi (öncelik sırasıyla):
1. **refused**: adım Banker's korumasıyla reddedildi. Satırlar: istek verilseydi kalacak boş birimler; bitemeyecek processler ve eksikleri. Hedef: istekte bulunan process. `pause: true`.
2. **recovery**: adım kurtarma uyguladı. Satırlar: uygulanan seçenek(ler) ve maliyeti, serbest kalan birimler, varsa güvenli sıra. Hedef: kurban. `pause: true`.
3. **deadlock**: adımdan sonra deadlock var. Satırlar: döngü ok zinciri ("P1 → R2 → P2 → R1 → P1"), "döngüyü kıracak boş birim yok". İpucu: 3 yol (sıralama / Banker's / kurtarma). Hedef: döngüyü kapatan process. `pause: true`.
4. **unsafe**: istek Banker's'a göre UNSAFE ama verildi. Satırlar: kalan boş birimler; bitemeyecek processlerin Need'i. İpucu: "Banker's korumasını aç: bu istek bekletilirdi." Hedef: istekte bulunan process. `pause: true`.
5. **wait**: istekte bulunan process bekliyor. Satırlar: kaynağın toplam/boş birimi ve sahipleri. İpucu: "Sahibi bırakınca devam eder." Hedef: kaynak. `pause: false`.
6. **finish**: senaryo bitti ve risk LOW. `pause: true`.
7. **info**: diğer her şey (atama, bırakma, ekleme). Hedef: eylemdeki process ya da eklenen düğüm. `pause: false`.

`explain_error`: `kind: "error"`, başlık "Bu işlem yapılamadı", satır: motorun hata mesajı, hedef: eylemdeki process (yoksa kaynak), ipucu hata türüne göre (bekleyen process → "Önce beklediği kaynak serbest kalmalı ya da kurtarma uygula"; tutmadığı kaynağı bırakma → "Process'in tuttuğu kaynaklar düz oklarla gösterilir"; diğer → None).

Olayda `"pause": true` varsa `pause` her zaman true olur. Perde geçişi ve hikâye sonu kartlarını tarayıcı `story` bilgisinden kurar.

## 5. Motor ve API değişiklikleri

### `src/engine.py`
- `Step`'e `refused: bool = False` alanı.
- `acquire` işlenirken koruma: `guarded = action.get("guard") or (from_scenario and self.data.get("banker_guard"))`. `guarded` ve karar `UNSAFE` ise istek **uygulanmaz**, adım `refused=True` ile yazılır, başlık "`n`. `P2`'nin `R2` isteği reddedildi (Banker's koruması)". Durum değişmez, senaryo imleci ilerler.
- Koruma bilgisi eylemin içinde saklandığı için `goto`/`undo` yeniden oynatması aynı sonucu verir (event sourcing deterministik kalır).

### `src/api.py`
- `serialize` iki alan ekler:
  - `"explain": explain_step(sim)`
  - `"story": {"title", "part", "part_title", "next", "lesson", "banker_guard"}` (senaryoda yoksa None)
- `COMPARISONS` ve `compare()` silinir.
- `STORIES = ["hikaye1_deadlock.json", "hikaye2_deadlock.json", "hikaye3_deadlock.json"]`.

### `src/app.py`
- `GET /api/stories` → `{"stories": [{"file", "title"}]}`.
- `POST /api/action` gövdesindeki `"guard": true` motora olduğu gibi geçer.
- 400 cevabı: `{"error": mesaj, "explain": explain_error(mesaj, eylem)}`.
- `/api/compare/<name>` silinir. Varsayılan senaryo `hikaye1_deadlock.json`.

## 6. Tarayıcı

- **`index.html`:** Karşılaştır düğmesi, `#compare` bölümü ve senaryo açılır menüsü kalkar. Üst çubuğa hikâye adı ("Hikâye 2/3 · Banker's uyarısı · Perde 1: Ne oldu?") ve Serbest modda görünen `🛡 Banker's koruması` anahtarı gelir. Alttaki anlatı kutusu yerine **hikâye şeridi**: her adım bir nokta (perdeler renkle ayrılır, kritik anlar ikonla); noktaya tıklamak `goto`.
- **Yeni `callout.js`:** grafik sahnesinin üstünde HTML katmanı. `show(explain, anchor)` balonu düğümün konumuna yerleştirir ve düğüm hareket ettikçe her karede yeniden konumlar (`RagView` düğüm konumlarını dışa verir). Küçük balon (`pause: false`) ve büyük kart (`pause: true`, "Devam ▶" düğmeli; deadlock kartında kurtarma seçenekleri ve maliyetleri, önerilen işaretli). Renkler türe göre CSS token'larıyla, iki temada da. Kart ekran dışına taşarsa sahne içine kaydırılır.
- **`ui.js`:**
  - Oynatma: bir sonraki adımı ister; gelen `explain.pause` true ise durur, kartın "Devam ▶"ı devam ettirir. Deadlock kartında "Devam ▶" = önerilen kurtarma (senaryodaki `recover` olayı); başka seçenek tıklanırsa `option(i)`.
  - Perde 1 bitince tam ekran ara kart ("Perde 2: Nasıl önlerdik?" + ders cümlesi) → Devam → `next` yüklenir. Perde 2 bitince özet kartı → "Sıradaki hikâye ▶" (3'ten sonra 1).
  - "Oynat": hikâye bitmişse sıradakini yükleyip baştan oynatır, yoksa kaldığı yerden sürdürür.
  - Serbest mod: her işlemden sonra `explain` gösterilir; 400 hatasında `explain` hatası balonu. Koruma anahtarı açıkken `acquire` gövdesine `guard: true` eklenir; anahtarın durumu tarayıcıda (tercih olarak localStorage, try/catch).
  - Klavye: Boşluk = Devam/Duraklat, ← = Geri, → = İleri.
- `compare.js` silinir; ilgili CSS kaldırılır.
- `prefers-reduced-motion`: balonlar animasyonsuz belirir, döngü yanıp sönmesi kapanır.

## 7. Testler

**pytest (yeni):**
- `tests/test_explain.py`: her tür için (info, wait, unsafe, deadlock, recovery, refused, finish, error) başlık, hedef düğüm, `pause`, en az bir anahtar ifadenin satırlarda geçmesi (ör. deadlock satırında döngü zinciri, unsafe satırında bitemeyen process adı).
- `tests/test_guard.py`: koruma açıkken UNSAFE istek durumu değiştirmez, `refused` adım yazılır, imleç ilerler; `undo` + tekrar aynı sonucu verir; koruma kapalıyken aynı istek verilir; SAFE istek korumada da verilir; senaryo düzeyinde `banker_guard`.
- `tests/test_stories.py` (6 dosya, parametrik): senaryo sonuna kadar hatasız oynar; Perde 1'lerde en az bir CRITICAL ve bir kurtarma adımı, Hikâye 2 Perde 1'de CRITICAL'dan önce UNSAFE; Perde 2'lerde hiç CRITICAL yok; Hikâye 2 Perde 2'de bir `refused` adım; Hikâye 3 Perde 2'de deadlock'suz döngü; hepsinde son risk LOW ve WAITING process yok; Perde 1'lerin `next`'i var olan dosya.
- API/app: `serialize` içinde `explain` ve `story`; `/api/stories`; `guard` gövde alanı; 400 cevabında `explain`; `/api/compare` artık 404.

**Kaldırılan testler:** karşılaştırma testleri.

**Tarayıcı (Chrome başsız, `--force-prefers-reduced-motion`):** her hikâyenin durma kartları (UNSAFE, deadlock, kurtarma), perde geçişi, hikâye sonu, Serbest modda UNSAFE ve 🛡 reddedildi kartı, hata balonu, açık tema.

## 8. Kapsam dışı

- Rastgele senaryo üretimi (3 sabit hikâye yeterli).
- Eski `/pano` dashboard'ı, hafta senaryoları ve `final_demo.json` (mevcut testler ve /pano kullanıyor) değişmez.
- Konsol aracı (`run_scenario`) `refused` adımı yalnızca başlığıyla gösterir; ek çıktı yok.
