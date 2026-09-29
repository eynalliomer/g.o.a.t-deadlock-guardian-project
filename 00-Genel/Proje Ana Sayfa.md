---
tags: [proje, isletim-sistemleri, deadlock-guardian]
olusturma: 2026-09-23
durum: tamamlandı
---
# Deadlock Guardian

> Process'lerin kaynak kullanımını izleyen, deadlock riskini değerlendiren, oluşan deadlock'u tespit eden ve sistemi yeniden güvenli hale getirmek için recovery seçenekleri sunan bir işletim sistemi projesi.

**Ders:** İşletim Sistemleri (Yazılım Mühendisliği) · **Süre:** 11 hafta · **Referans:** Silberschatz, *Operating System Concepts* 10. baskı
**Kaynak belge:** ![[04-Kaynaklar/Deadlock_Guardian_Proje_Dosyasi.pdf]]

## GitHub
https://github.com/eynalliomer/g.o.a.t-deadlock-guardian-project · her hafta `hafta-XX` etiketiyle işaretlenir

## Proje Belgeleri
- 📘 **El kitabı (11 haftanın bilgi havuzu):** ![[04-Kaynaklar/Deadlock_Guardian_El_Kitabi.pdf]]
- 📕 **Final proje raporu:** ![[04-Kaynaklar/Deadlock_Guardian_Final_Rapor.pdf]]
- 🎞 Sunum: https://claude.ai/artifact/4SJH2ECynnxoMgHvsXrAG4
- 🧪 [[02-Tasarim/Test Raporu]]
- 🕹 [[01-Notlar/Canlı Arayüz]]: sunumda sistemle canlı oynamak için (`python -m src.app`)
- 📘 [[01-Notlar/Kod El Kitabı]]: bitmiş kodun dosya dosya, satır satır anlatımı (PDF, ~97 sayfa)
- 📄 Hocaya teslim edilen plan: [[04-Kaynaklar/Deadlock_Guardian_11_Haftalik_Plan.pdf]]
- [[00-Genel/Proje Tanımı]]: amaç, 3 ana aşama, örnek, kullanılan OS konuları
- [[00-Genel/11 Haftalık Plan]]: haftalık yol haritası
- [[00-Genel/Ekip ve Teknoloji]]: görev dağılımı ve teknoloji yığını
- [[00-Genel/Demo ve Başarı Kriterleri]]: final demo akışı ve kabul kriterleri
- [[00-Genel/Karar Geçmişi]]: fikir havuzundan Deadlock Guardian'a nasıl gelindi

## Haftalar
- [[01-Notlar/Haftalar/Hafta 01 - Konuyu Anlama ve Tasarım]] ✅
- [[01-Notlar/Haftalar/Hafta 02 - Basit Simülasyon]] ✅
- [[01-Notlar/Haftalar/Hafta 03 - Kaynak İlişkileri]] ✅
- [[01-Notlar/Haftalar/Hafta 04 - Deadlock Tespiti]] ✅
- [[01-Notlar/Haftalar/Hafta 05 - Görselleştirme]] ✅
- [[01-Notlar/Haftalar/Hafta 06 - Risk Analizi]] ✅
- [[01-Notlar/Haftalar/Hafta 07 - Risk Seviyesi Sistemi]] ✅
- [[01-Notlar/Haftalar/Hafta 08 - Recovery]] ✅
- [[01-Notlar/Haftalar/Hafta 09 - Kullanıcı Arayüzü]] ✅
- [[01-Notlar/Haftalar/Hafta 10 - Test ve İyileştirme]] ✅ · [[02-Tasarim/Test Raporu]]
- [[01-Notlar/Haftalar/Hafta 11 - Final Hazırlığı]] ✅

## Açık Kararlar
- [x] Arayüz: web (Flask + tarayıcı), hafta 9
- [x] Veri: JSON senaryo dosyaları (`scenarios/`), hafta 3
- [x] Ekip 4 kişi (roller: [[00-Genel/Ekip ve Teknoloji]])
- [ ] Rollerin hangi üyeye verileceği
- [x] GitHub deposu kuruldu (tek geliştirici, `main` dalı)
- [x] Geliştirme ortamı: macOS + VS Code

## İlerleme
- [[03-Gunluk/2026-09-23]]
- [[03-Gunluk/2026-09-24]]
- [[03-Gunluk/2026-09-25]]
- [[03-Gunluk/2026-09-27]]
- [[03-Gunluk/2026-09-28]]
