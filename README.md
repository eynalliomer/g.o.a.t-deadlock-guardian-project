# Deadlock Guardian

> Process'lerin kaynak kullanımını izleyen, deadlock riskini değerlendiren, oluşan deadlock'u tespit eden ve sistemi yeniden güvenli hale getirmek için recovery seçenekleri sunan bir işletim sistemi simülasyon projesi.

**Ders:** İşletim Sistemleri · Yazılım Mühendisliği
**Süre:** 11 hafta
**Ana kaynak:** Silberschatz, Galvin, Gagne — *Operating System Concepts*, 10. baskı, Bölüm 8 (Deadlocks)

## Proje ne yapıyor?

Deadlock, birden fazla process'in birbirinin tuttuğu kaynağı beklemesi yüzünden hiçbirinin ilerleyememesi durumudur. Deadlock Guardian bu durumu kontrollü bir simülasyonda canlandırır ve üç iş yapar:

1. **Risk analizi:** deadlock oluşmadan önce tehlikeli durumu fark eder (Banker's Algorithm, risk seviyeleri).
2. **Tespit:** oluşan deadlock'u bulur (Resource Allocation Graph, döngü arama, detection algoritması).
3. **Recovery:** kurban process'i seçip sistemi tekrar güvenli duruma getirir.

## Haftalık ilerleme

| Hafta | Aşama | Durum |
|---|---|---|
| 1 | Konuyu anlama ve proje tasarımı | ✅ Tamamlandı |
| 2 | Basit simülasyon | ✅ Tamamlandı |
| 3 | Kaynak ilişkileri | ✅ Tamamlandı |
| 4 | Deadlock tespiti | ✅ Tamamlandı |
| 5 | Görselleştirme | ✅ Tamamlandı |
| 6 | Risk analizi (Banker's Algorithm) | ✅ Tamamlandı |
| 7 | Risk seviyesi sistemi | ✅ Tamamlandı |
| 8 | Recovery | ✅ Tamamlandı |
| 9 | Kullanıcı arayüzü | ✅ Tamamlandı |
| 10 | Test ve iyileştirme | ✅ Tamamlandı |
| 11 | Final: demo, rapor, sunum | ✅ Tamamlandı |

Her haftanın sonu Git'te `hafta-01`, `hafta-02`… etiketleriyle işaretlenir.

## Klasör yapısı

```
├── 00-Genel/        Proje tanımı, 11 haftalık plan, kararlar
├── 01-Notlar/       Haftalık çalışma notları
├── 02-Tasarim/      Tasarım kararları
├── 03-Gunluk/       Günlük ilerleme kayıtları
├── 04-Kaynaklar/    PDF'ler (plan, el kitabı) ve bunları üreten betikler
├── src/             Kaynak kod
├── scenarios/       JSON senaryo dosyaları
└── tests/           pytest testleri
```

Notlar [Obsidian](https://obsidian.md) ile yazılır; klasör aynı zamanda bir Obsidian kasasıdır. GitHub'da da normal Markdown olarak okunabilir.

## Belgeler

- [Proje tanımı](00-Genel/Proje%20Tanımı.md)
- [11 haftalık plan](00-Genel/11%20Haftalık%20Plan.md) · [PDF](04-Kaynaklar/Deadlock_Guardian_11_Haftalik_Plan.pdf)
- [El kitabı: 11 haftanın bilgi havuzu](04-Kaynaklar/Deadlock_Guardian_El_Kitabi.pdf)
- [**Final proje raporu (PDF)**](04-Kaynaklar/Deadlock_Guardian_Final_Rapor.pdf)
- [Test raporu](02-Tasarim/Test%20Raporu.md)

## Çalıştırma

Kurulum:

```bash
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**Canlı simülasyon arayüzü:**

```bash
python -m src.app      # ardından tarayıcıda http://127.0.0.1:5050
```

Üç mod var:

| Mod | Ne işe yarar |
|---|---|
| **Anlatım** | Bir senaryoyu adım adım ya da ▶ Oynat ile oynatır; "Şimdi ne oldu?" paneli her adımı açıklar. Final demo: `final_demo.json` (varsayılan). |
| **Serbest** | Sistemle oynamak: bir process'i bir kaynağın üstüne sürükleyince istek yapılır; düğüme tıklayınca menü açılır; + Process / + Kaynak / Otomatik kurtar / Geri al. |
| **Karşılaştır** | İki sistemi yan yana oynatır: kaynak sıralaması (ters sıra → deadlock, aynı sıra → yok) ve tek / çok örnekli kaynak. |

Grafikler her eylemde canlı güncellenir: **Resource Allocation Graph** (çakışan processler kırmızı bir bölgeyle sarılır), **risk nabzı** (bir noktaya tıklayınca o adıma dönülür), **kaynak doluluğu** ve **bekleme matrisi**. Klavye: ← → adım, boşluk oynat/duraklat, Esc menüyü kapatır. Adres kısayolları: `#serbest`, `#karsilastir`, `#anlatim,matris`, sona `,acik` eklenirse açık tema.

JavaScript'siz eski dashboard hâlâ `http://127.0.0.1:5050/pano` adresinde.

Bir senaryoyu konsolda çalıştırmak (olay kaydı, durum tablosu ve `simulation_view.html` statik önizlemesi üretir):

```bash
python -m src.run_scenario scenarios/hafta3_cok_ornekli.json
```

Deadlock tespitini görmek için (her adımda deadlock durumu konsolda, Resource Allocation Graph ise `simulation_view.html`'de adım adım gösterilir):

```bash
python -m src.run_scenario scenarios/hafta4_deadlock.json            # deadlock oluşur
python -m src.run_scenario scenarios/hafta4_dongu_deadlock_yok.json  # döngü var ama deadlock yok
```

Banker's Algorithm ile risk analizini görmek için (senaryoda `processes` bölümüyle Max bildirilir):

```bash
python -m src.run_scenario scenarios/hafta6_guvensiz_durum.json            # güvensiz durum uyarısı deadlock'tan önce gelir
python -m src.run_scenario scenarios/hafta6_guvensiz_ama_deadlock_yok.json # güvensiz ama deadlock oluşmaz
```

Her adımda risk seviyesi (LOW / MEDIUM / HIGH / CRITICAL) ve nedenleri hesaplanır; konsolda "Risk Seyri", sayfanın üstünde tıklanabilir risk seyri çubuğu olarak görünür.

Deadlock'tan kurtarmayı görmek için (normal → risk artışı → deadlock → recovery → güvenli durum):

```bash
python -m src.run_scenario scenarios/hafta8_recovery.json
```

Testler:

```bash
python -m pytest tests/ -v          # 140 test
python -m pytest tests/ --cov=src   # kod kapsamıyla (%99)
```

Test sonuçları, bulunan hatalar ve kapsam: [Test raporu](02-Tasarim/Test%20Raporu.md)
