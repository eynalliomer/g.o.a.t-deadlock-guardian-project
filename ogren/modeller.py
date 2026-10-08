"""ADIM 1 — Process ve Resource sınıfları.

El kitabı: Bölüm 1.2 (Process durumları), 1.3 (Kaynak) ve 2.2 (Sınıf ve nesne).

Bu dosyada henüz hiçbir iş mantığı yok; sadece iki sınıfın "kalıbını" yazıyorsun:
neyi tuttuklarını (özellikler) ve kendilerini nasıl gösterdiklerini.
request/release gibi işler bir sonraki adımda gelecek.

Çalıştır:   python -m pytest ogren -q -k adim01
Hedef:      tüm testler yeşil.
"""
from collections import deque
from enum import Enum


# TODO 1 — Process'in alabileceği durumları tanımla.
#   Enum'dan türeyen bir sınıf yaz, adı "State" olsun.
#   Üç üyesi olacak: RUNNING, WAITING, TERMINATED.
#   İpucu: el kitabı 1.2'deki tabloya ve 2.3'teki "durum makinesi"ne bak.
class State(Enum):
    pass


class Process:
    """Çalışan bir programı temsil eder."""

    # TODO 2 — __init__ metodunu yaz. Process("P1") şeklinde çağrılacak.
    #   self.name  -> verilen isim
    #   self.state -> başlangıçta State.RUNNING
    #   self.held  -> tuttuğu kaynakların listesi, başlangıçta BOŞ liste
    #   Dikkat: her process'in KENDİ listesi olmalı (iki process aynı listeyi paylaşmamalı).
    def __init__(self, name):
        pass

    # TODO 3 — __repr__ yaz. print(Process("P1")) şunu göstermeli:  P1 (RUNNING)
    #   İpucu: f-string kullan, enum'un adına  self.state.name  ile ulaşılır.
    def __repr__(self):
        pass


class Resource:
    """Process'lerin kullanmak istediği tek örnekli bir kaynağı temsil eder."""

    # TODO 4 — __init__ metodunu yaz. Resource("R1") şeklinde çağrılacak.
    #   self.name  -> verilen isim
    #   self.owner -> kaynağı şu an tutan process; kimse tutmuyorsa None
    #   self.queue -> bekleyen process'ler için boş bir deque() (en üstte import edildi)
    def __init__(self, name):
        pass

    # TODO 5 — kaynak boşsa True, doluysa False döndüren is_free metodunu yaz.
    #   İpucu: kaynak ne zaman boştur? owner ne olduğunda?
    def is_free(self):
        pass

    # TODO 6 — __repr__ yaz.
    #   Boşken:  R1 (boş)
    #   Doluyken (owner = P1 olsun):  R1 (sahibi: P1)
    def __repr__(self):
        pass
