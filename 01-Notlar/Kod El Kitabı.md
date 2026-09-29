---
tags: [deadlock-guardian, el-kitabi]
tarih: 2026-09-29
---
# Kod El Kitabı

Bitmiş projeyi dosya dosya (çekirdekte satır satır) anlatan PDF: `04-Kaynaklar/Deadlock_Guardian_Kod_El_Kitabi.pdf` (~97 sayfa). 1. haftanın kavram kitabından (`Deadlock_Guardian_El_Kitabi.pdf`) ayrıdır; o kavramları, bu kodu anlatır.

Tasarım: `docs/superpowers/specs/2026-09-29-kod-el-kitabi-design.md` · Plan: `docs/superpowers/plans/2026-09-29-kod-el-kitabi.md`

## İçerik
Okuma yolları (hızlı ~30 dk / derin) · 1 Proje nedir, neyi açıklar · 2 Çalıştırma · 3 Büyük resim (klasör ağacı, katmanlar, bir isteğin yolculuğu, sınıflar) · 4 Çekirdek modüller (satır satır; DFS, Banker's ve kurtarma maliyeti film şeritleri; Silberschatz ↔ kod eşleştirmeleri) · 5 Senaryolar · 6 Web sunucusu · 7 Tarayıcı · 8 Testler · 9 Git ve GitHub (zaman çizelgesi) · Ekler.

## Nasıl üretilir?
```bash
python 04-Kaynaklar/kod_el_kitabi/uret.py --kontrol   # açıklamalar kodla uyumlu mu?
python 04-Kaynaklar/kod_el_kitabi/ekran.py            # arayüz ekran görüntüleri (gorseller/)
python 04-Kaynaklar/kod_el_kitabi/uret.py             # PDF (Google Chrome gerekir)
```
- **Hazırlayanlar:** `uret.py` başındaki `HAZIRLAYANLAR = []` listesine adları yaz; boşsa kapakta bu satır çıkmaz.
- **Kod değişince:** `--kontrol` (ve `tests/test_kod_el_kitabi.py`) hangi açıklama bloğunun eskidiğini söyler. Bloğu güncelle, başlığındaki hash'i `@000000` yap, `uret.py --doldur aciklamalar/<dosya>.md` ile yeniden hesaplat.

## Nasıl çalışıyor?
- `aciklamalar/*.md`: kaynak dosya başına `## 42-47 @hash · başlık` blokları; kod kitaba dosyadan canlı alınır, satır numaraları gerçektir.
- `bolumler/NN_*.html`: elle yazılan bölümler; `<!--DOSYA yol-->`, `<!--SEKIL ad-->`, `<!--ICINDEKILER-->` yer tutucuları.
- `sekiller.py`: film şeritleri gerçek motordan (detection'daki `trace` kancasıyla), git zaman çizelgesi `git log`'dan, test tablosu pytest sayımından.
- İçindekiler sayfa numaraları iki geçişle: Chrome'un PDF yer imlerinden (outline) okunur.

## Doğrulama sırasında bulunan ve düzeltilenler
- `ekran.py` port 5061'de Chrome'da açılmıyordu: 5060-5061 Chrome'un "güvensiz port" listesinde (SIP) → 5057.
- İlk içindekiler yöntemi (başlıklara gizli işaret) PDF yer imi adlarına sızıyordu → işaretsiz, yer imlerini başlık metinleriyle sırayla eşleştirme.
- Kutucuk başlıkları, şema etiketleri ve Banker's tablosundaki taşmalar sayfa sayfa görüntüye çevrilerek bulunup düzeltildi.

← [[00-Genel/Proje Ana Sayfa]]
