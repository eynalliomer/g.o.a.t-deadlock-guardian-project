"""Kod el kitabı: açıklamalar kodla uyumlu mu, üretici ve şekiller çalışıyor mu."""
import importlib.util
from pathlib import Path

from src.detection import build_rag, find_cycle, run_to_completion
from src.engine import Simulation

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


def test_sekiller_uretiliyor():
    sekiller = _yukle("sekiller")
    for f in (sekiller.film_dfs, sekiller.film_bankers, sekiller.film_maliyet, sekiller.git_zaman, sekiller.klasor_agaci):
        html = f()
        assert "<svg" in html or "<table" in html
