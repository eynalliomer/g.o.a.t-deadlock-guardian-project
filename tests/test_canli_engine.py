"""Canlı arayüz için motor eklemeleri: düğüm ekleme, goto, boş birim sayısı."""
import pytest

from src.engine import Simulation
from src.process import ProcessState


def _bos():
    return Simulation({"resources": [], "events": []})


def test_kaynak_ve_process_eklenir():
    sim = _bos()
    sim.apply({"action": "add_resource", "name": "R1", "total_instances": 2})
    sim.apply({"action": "add_process", "name": "P1", "max": {"R1": 2}, "priority": 3})
    assert sim.resources["R1"].total_instances == 2
    p = sim.processes["P1"]
    assert p.max_claim == {"R1": 2} and p.priority == 3 and p.state == ProcessState.READY
    assert sim.history[-1].title == "2. Yeni process: P1"


def test_eklenen_kaynak_hemen_kullanilabilir():
    sim = _bos()
    sim.apply({"action": "add_resource", "name": "R1"})
    sim.apply({"action": "add_process", "name": "P1"})
    sim.apply({"action": "acquire", "process": "P1", "resource": "R1"})
    assert sim.processes["P1"].held_resources == {"R1": 1}


@pytest.mark.parametrize("action", [
    {"action": "add_resource", "name": "R1"},  # aynı ad
    {"action": "add_process", "name": "R1"},  # kaynak adıyla çakışıyor
    {"action": "add_resource", "name": ""},
    {"action": "add_resource", "name": "<b>x</b>"},  # HTML'e sızabilecek ad
    {"action": "add_resource", "name": "R2", "total_instances": 0},
    {"action": "add_process", "name": "P9", "priority": 0},
    {"action": "add_process", "name": "P9", "max": {"R7": 1}},  # olmayan kaynak
    {"action": "add_process", "name": "P9", "max": {"R1": -1}},
])
def test_gecersiz_ekleme_reddedilir_durum_bozulmaz(action):
    sim = _bos()
    sim.apply({"action": "add_resource", "name": "R1"})
    with pytest.raises(ValueError):
        sim.apply(action)
    assert len(sim.history) == 1
    assert set(sim.resources) == {"R1"} and sim.processes == {}


def test_ekleme_geri_alinabilir():
    sim = _bos()
    sim.apply({"action": "add_resource", "name": "R1"})
    sim.apply({"action": "add_process", "name": "P1"})
    sim.undo()
    assert sim.processes == {} and "R1" in sim.resources


def test_goto_gecmisin_ilk_n_eylemine_doner():
    sim = Simulation.from_file("scenarios/final_demo.json")
    for _ in range(5):
        sim.step()
    sim.goto(2)
    assert sim.cursor == 2 and len(sim.history) == 2
    assert sim.processes["P1"].held_resources == {"R1": 1, "R3": 1}


@pytest.mark.parametrize("n", [-1, 4])
def test_goto_gecersiz_adim(n):
    sim = Simulation.from_file("scenarios/final_demo.json")
    for _ in range(3):
        sim.step()
    with pytest.raises(ValueError):
        sim.goto(n)
    assert len(sim.history) == 3


def test_bos_birim_sayisi_her_adimda_kaydedilir():
    sim = Simulation.from_file("scenarios/final_demo.json")
    assert sim.initial_free == 4
    sim.step()
    sim.step()
    assert [s.free_units for s in sim.history] == [3, 2]


def test_senaryodaki_recover_sirasinda_secilen_kurtarma_o_olayin_yerine_gecer():
    sim = Simulation.from_file("scenarios/final_demo.json")
    for _ in range(6):
        sim.step()
    assert sim.next_event()["action"] == "recover"
    step = sim.apply_option(1)  # önerilenden farklı bir seçenek: "Geri al: R1, sahibi P1"
    assert sim.cursor == 7 and step.from_scenario is True
    assert step.applied[0].label() == "Geri al: R1, sahibi P1"
    assert "note" not in step.action  # senaryonun notu önerilen seçeneği anlatıyor: başka seçenekte taşınmaz
    sim.undo()
    assert sim.cursor == 6 and sim.next_event()["action"] == "recover"
    step = sim.apply_option(0)
    assert "En ucuz kurban P1" in step.action["note"]  # önerilen seçenekte senaryodaki not korunur


def test_serbest_kurtarma_senaryo_sirasini_ilerletmez():
    sim = Simulation.from_file("scenarios/hafta4_deadlock.json")
    for _ in range(4):
        sim.step()
    assert sim.next_event() is None
    sim.apply_option(0)
    assert sim.cursor == 4
