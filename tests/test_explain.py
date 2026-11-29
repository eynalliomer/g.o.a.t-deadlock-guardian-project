"""Anlatım kutucukları: son adımın açıklaması (tür, hedef düğüm, durma, metin)."""
import pytest

from src.engine import Simulation
from src.explain import explain_error, explain_step


def _demo(steps, file="final_demo.json"):
    sim = Simulation.from_file(f"scenarios/{file}")
    for _ in range(steps):
        sim.step()
    return sim


def test_gecmis_bosken_aciklama_yok():
    assert explain_step(_demo(0)) is None


def test_bilgi_adimi_ve_senaryo_notu():
    e = explain_step(_demo(1))
    assert e["kind"] == "info" and e["target"] == "P1" and e["pause"] is False
    assert e["title"] == "P1, R1'den 1 birim istiyor"
    assert any("SAFE" in line for line in e["lines"])
    assert "Normal çalışma" in e["note"]


def test_bekleme_kaynaga_baglanir():
    e = explain_step(_demo(3))
    assert e["kind"] == "wait" and e["target"] == "R3" and e["pause"] is False
    assert e["lines"] == ["P3 2 birim istiyor; R3 dolu (P1)."]


def test_guvensiz_istek_durur_ve_korumayi_onerir():
    e = explain_step(_demo(4))
    assert e["kind"] == "unsafe" and e["target"] == "P2" and e["pause"] is True
    assert "P1 bitemez: R2×1 eksik." in e["lines"] and "P2 bitemez: R1×1 eksik." in e["lines"]
    assert "Banker's korumasını aç" in e["hint"]


def test_deadlock_dongu_zincirini_yazar():
    e = explain_step(_demo(6))
    assert e["kind"] == "deadlock" and e["target"] == "P2" and e["pause"] is True
    assert e["lines"][0] == "P1 → R2 → P2 → R1 → P1"


def test_kurtarma_maliyeti_ve_kurbani():
    e = explain_step(_demo(7))
    assert e["kind"] == "recovery" and e["target"] == "P1" and e["pause"] is True
    assert e["lines"][0] == "Sonlandır: P1 · maliyet 6"


def test_senaryo_sonu():
    e = explain_step(_demo(10))
    assert e["kind"] == "finish" and e["pause"] is True


def test_reddedilen_istek():
    sim = _demo(3)
    sim.apply({"action": "acquire", "process": "P2", "resource": "R2", "guard": True})
    e = explain_step(sim)
    assert e["kind"] == "refused" and e["target"] == "P2" and e["pause"] is True
    assert any("bitemez" in line for line in e["lines"])


def test_dongu_var_deadlock_yok():
    e = explain_step(_demo(5, "hafta4_dongu_deadlock_yok.json"))
    assert e["kind"] == "wait"
    assert any("deadlock yok" in line for line in e["lines"])
    assert all(len(line) <= 80 for line in e["lines"])  # kutucuk metni kısa kalmalı


def test_olaydaki_pause_her_zaman_durdurur():
    sim = Simulation({"resources": [{"name": "R1"}],
                      "events": [{"action": "acquire", "process": "P1", "resource": "R1", "pause": True},
                                 {"action": "release", "process": "P1", "resource": "R1"}]})
    sim.step()
    assert explain_step(sim)["pause"] is True


@pytest.mark.parametrize("message, action, target, hint_part", [
    ("P1, elinde olandan (0) fazla R1 bırakamaz (istenen: 1).",
     {"action": "release", "process": "P1", "resource": "R1"}, "P1", "düz oklar"),
    ("P2 şu an bir kaynağı bekliyor (WAITING); yeni acquire yapamaz.",
     {"action": "acquire", "process": "P2", "resource": "R1"}, "P2", "kurtarma"),
    ("Bilinmeyen kaynak: R9", {"action": "acquire", "process": "P1", "resource": "R9"}, "P1", None),
])
def test_gecersiz_islem_aciklamasi(message, action, target, hint_part):
    e = explain_error(message, action)
    assert e["kind"] == "error" and e["target"] == target and e["lines"] == [message]
    assert (e["hint"] is None) if hint_part is None else (hint_part in e["hint"])
