"""Kod el kitabının arayüz ekran görüntüleri: uygulamayı kendi içinde başlatır, durumu API ile hazırlar,
Chrome başsız moduyla fotoğraflar.  python 04-Kaynaklar/kod_el_kitabi/ekran.py  →  gorseller/*.png
"""
import json
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.request
from pathlib import Path

KITAP = Path(__file__).resolve().parent
KOK = KITAP.parents[1]
sys.path.insert(0, str(KOK))

from werkzeug.serving import make_server  # noqa: E402

from src.app import create_app  # noqa: E402

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PORT = 5057  # 5060-5061 Chrome için "güvensiz port" (SIP): sayfa hiç açılmaz
ADRES = f"http://127.0.0.1:{PORT}"

# (dosya adı, adres #kısmı, senaryo, adım sayısı, ek eylemler)
GORUNTULER = [
    ("01_giris", "anlatim,koyu", "hikaye1_deadlock.json", 0, []),
    ("02_bekleme", "anlatim,koyu", "hikaye1_deadlock.json", 3, []),
    ("03_deadlock", "anlatim,koyu", "hikaye1_deadlock.json", 4, []),
    ("04_kurtarma", "anlatim,koyu", "hikaye1_deadlock.json", 5, []),
    ("05_unsafe", "anlatim,koyu", "hikaye2_deadlock.json", 4, []),
    ("06_red", "anlatim,koyu", "hikaye2_onleme.json", 4, []),
    ("07_dongu_deadlock_yok", "anlatim,koyu", "hikaye3_onleme.json", 7, []),
    ("08_serbest_acik", "serbest,acik,koruma", "hikaye2_deadlock.json", 3,
     [{"action": "acquire", "process": "P2", "resource": "R2", "guard": True}]),
    ("09_perde_sonu", "anlatim,koyu", "hikaye1_deadlock.json", 10, []),
]


def post(yol, govde=None):
    istek = urllib.request.Request(ADRES + yol, method="POST", headers={"Content-Type": "application/json"},
                                   data=json.dumps(govde or {}).encode())
    urllib.request.urlopen(istek).read()


def main():
    import logging
    logging.getLogger("werkzeug").setLevel(logging.ERROR)  # istek günlüğü çıktıyı boğmasın
    sunucu = make_server("127.0.0.1", PORT, create_app(), threaded=True)  # Chrome aynı anda birkaç dosya ister
    threading.Thread(target=sunucu.serve_forever, daemon=True).start()
    hedef = KITAP / "gorseller"
    hedef.mkdir(exist_ok=True)
    try:
        for ad, kisim, senaryo, adim, eylemler in GORUNTULER:
            post("/api/load", {"scenario": senaryo})
            for _ in range(adim):
                post("/api/step")
            for eylem in eylemler:
                post("/api/action", eylem)
            # Önce geçici klasöre yaz, sonra taşı: yarım kalan bir çekim eski görüntüyü bozmasın.
            gecici = Path(tempfile.gettempdir()) / f"dg_{ad}.png"
            gecici.unlink(missing_ok=True)
            subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                            "--force-prefers-reduced-motion", "--window-size=1440,900", "--virtual-time-budget=6000",
                            f"--screenshot={gecici}", f"{ADRES}/#{kisim}"], check=True, capture_output=True, timeout=90)
            if not gecici.exists():
                raise RuntimeError(f"{ad}: Chrome ekran görüntüsünü yazmadı")
            shutil.move(gecici, hedef / f"{ad}.png")
            print("✓", ad)
    finally:
        sunucu.shutdown()


if __name__ == "__main__":
    main()
