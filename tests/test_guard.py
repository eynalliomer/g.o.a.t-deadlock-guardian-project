"""Banker's koruması (avoidance): koruma açıkken güvensiz istek reddedilir, durum değişmez."""
import json

from src.engine import Simulation

UNSAFE = {"action": "acquire", "process": "P2", "resource": "R2"}  # final_demo'da 3 olaydan sonra UNSAFE


def _demo(steps):
    sim = Simulation.from_file("scenarios/final_demo.json")
    for _ in range(steps):
        sim.step()
    return sim


def test_koruma_acikken_guvensiz_istek_reddedilir_durum_degismez():
    sim = _demo(3)
    step = sim.apply({**UNSAFE, "guard": True})
    assert step.refused is True and step.decision.status == "UNSAFE"
    assert step.title == "4. Reddedildi: P2, R2'den 1 birim istiyor (Banker's koruması)"
    assert sim.processes["P2"].held_resources == {} and sim.resources["R2"].available_instances == 1
    assert len(sim.history) == 4 and sim.cursor == 3


def test_koruma_kapaliyken_ayni_istek_verilir():
    sim = _demo(3)
    step = sim.apply(dict(UNSAFE))
    assert step.refused is False and sim.processes["P2"].held_resources == {"R2": 1}


def test_guvenli_istek_korumada_da_verilir():
    sim = _demo(0)
    step = sim.apply({"action": "acquire", "process": "P1", "resource": "R1", "guard": True})
    assert step.refused is False and sim.processes["P1"].held_resources == {"R1": 1}


def test_red_geri_alma_ve_yeniden_oynatmada_ayni_kalir():
    sim = _demo(3)
    sim.apply({**UNSAFE, "guard": True})
    sim.apply({"action": "acquire", "process": "P1", "resource": "R2"})
    sim.undo()
    assert sim.history[-1].refused is True and sim.processes["P2"].held_resources == {}
    sim.goto(4)
    assert sim.history[-1].refused is True


def test_senaryo_duzeyinde_koruma():
    with open("scenarios/final_demo.json", encoding="utf-8") as f:
        data = json.load(f)
    data["banker_guard"] = True
    sim = Simulation(data)
    for _ in range(4):
        sim.step()
    assert sim.history[-1].refused is True and sim.cursor == 4
