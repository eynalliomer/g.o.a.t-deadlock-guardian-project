# src/turkish.py
Arayüzdeki cümlelerin doğal Türkçe olması için tek bir iş yapar: bir kaynak adına doğru **ayrılma ekini** (-den/-dan/-ten/-tan) getirir. "P1, R3'ten 1 birim istiyor" cümlesindeki `R3'ten` buradan gelir. Motor (`engine.py`) adım başlıklarını bu fonksiyonla kurar.

## 1-4 @d8ce84 · Modül açıklaması
Dosyanın ne yaptığını ve kuralı özetler: ek, adın **yazılışına** değil **okunuşuna** göre seçilir. "R3" "R üç" diye okunur; "üç" sert ünsüzle (ç) bittiği için ek `-ten` olur.

## 6-12 @60f818 · Rakamların okunuşu
Adın son karakteri rakamsa ek, o rakamın okunuşuna bakılarak seçilir. Her rakam için üç bilgi tutulur: okunuşu, son ünlüsü kalın mı (a, ı, o, u), sert ünsüzle mi bitiyor. Örneğin `"6": ("altı", True, False)`: son ünlü "ı" kalın → `-dan`; `"4": ("dört", False, True)`: ince ünlü ve sert "t" → `-ten`.

## 13-15 @33bc32 · Ünlü ve ünsüz kümeleri
Rakamla bitmeyen adlar (ör. "Yazıcı", "Disk") için harf kümeleri. Sert ünsüzler Türkçe dilbilgisindeki "fıstıkçı şahap" kuralıdır: bu harflerle biten kelimeler `-ten/-tan` alır. `set` kullanıldığı için "harf kümede mi?" sorusu tek adımda cevaplanır.

## 18-19 @f3b293 · Fonksiyonun imzası
`ablative` (ayrılma hâli) bir ad alır, ekli hâlini döner. Tip ipuçları (`name: str -> str`) okuyana ne verip ne alacağını söyler.

## 20-23 @2db775 · Ad rakamla bitiyorsa
Tablodan son rakamın bilgisi alınır. Yorum satırı bilinen sınırı dürüstçe yazar: yalnızca son rakama bakıldığı için "R20" (yirmi) gibi adlarda ek yanlış olabilir; senaryolarımız R1–R10 kullandığı için sorun çıkmaz.

## 24-28 @5f1806 · Ad harfle bitiyorsa
Adın içindeki ünlüler sırayla toplanır, **sonuncusu** kalın mı ona bakılır (büyük ünlü uyumu). Son harf sert ünsüz mü diye de kontrol edilir. `bool(vowels) and ...`: ünlüsü hiç olmayan adlarda hata vermemek için.

## 29-30 @b40f2a · Eki birleştir
İki kararın birleşimi: sert → `t`, değilse `d`; kalın → `an`, ince → `en`. Dört olası ek: `den`, `dan`, `ten`, `tan`. Sonuç kesme işaretiyle eklenir: `R3'ten`.

## neden: Küçük bir dosya neden ayrı?
İlk sürümde başlıklar `f"{name}'den"` diye yazılıyordu ve "R3'den" gibi yanlış ekler çıkıyordu. Kuralı tek bir yerde toplamak hem hatayı düzeltti hem de `tests/test_week11_suffix.py` ile her ekin ayrı ayrı test edilmesini sağladı.

## sunum
"Ekranda 'R3'ten' yazması için adın okunuşuna bakan küçük bir yardımcı yazdık; son rakamın okunuşundan ünlü uyumunu ve sert ünsüzü çıkarıp dört ekten birini seçiyor."
