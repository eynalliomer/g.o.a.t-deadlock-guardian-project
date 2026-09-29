"""api.py: motor durumunun JSON görünümü ve karşılaştırma sahneleri."""
from src.api import COMPARISONS, compare, serialize
from src.engine import Simulation

SCEN = "scenarios"


def _demo(steps):
    sim = Simulation.from_file(f"{SCEN}/final_demo.json")
    for _ in range(steps):
        sim.step()
    return serialize(sim, "final_demo.json")


def test_baslangic_durumu():
    s = _demo(0)
    assert s["scenario"] == "final_demo.json" and s["cursor"] == 0 and s["total_events"] == 10
    assert s["next_event"]["text"] == "P1, R1'den 1 birim istiyor"
    assert {p["group"] for p in s["processes"]} == {"free"}
    assert s["edges"] == [] and s["cycles"] == [] and s["last"] is None
    assert s["timeline"] == [{"step": 0, "level": "LOW", "free_units": 4, "title": "Başlangıç",
                              "deadlock": False, "recovery": False}]


def test_deadlockta_gruplar_cakisanlari_ayirir():
    s = _demo(6)
    assert {p["name"]: p["group"] for p in s["processes"]} == {"P1": "deadlock", "P2": "deadlock", "P3": "waiting"}
    assert s["deadlocked"] == ["P1", "P2"]
    assert s["risk"]["level"] == "CRITICAL"
    assert s["options"][0] == {"index": 0, "label": "Sonlandır: P1", "cost": 6, "kind": "terminate"}


def test_kenarlar_ve_dongu_isaretleri():
    s = _demo(6)
    by_key = {(e["from"], e["to"], e["kind"]): e for e in s["edges"]}
    assert by_key[("R1", "P1", "assign")]["cycle"] is True
    assert by_key[("P2", "R1", "request")]["cycle"] is True
    assert by_key[("P3", "R3", "request")]["cycle"] is False
    assert by_key[("P3", "R3", "request")]["amount"] == 2


def test_bekleme_matrisi():
    s = _demo(6)
    assert s["wait_matrix"] == {"P1": {"P2": "cycle"}, "P2": {"P1": "cycle"}, "P3": {"P1": "wait"}}


def test_zaman_cizelgesi_ve_son_adim():
    s = _demo(7)
    assert len(s["timeline"]) == 8
    assert s["timeline"][6]["deadlock"] is True
    assert s["timeline"][7]["recovery"] is True
    assert s["last"]["applied"] == ["Sonlandır: P1"]
    assert s["safety"] == {"safe": True, "sequence": ["P2", "P3"]}


def test_bankers_karari_ve_not_iletilir():
    s = _demo(4)
    assert s["last"]["decision"] == "UNSAFE"
    assert "iki adım önce" in s["last"]["note"]


def test_siralama_karsilastirmasi():
    c = compare("siralama", SCEN)
    assert c["title"] == COMPARISONS["siralama"]["title"]
    left, right = c["left"]["frames"], c["right"]["frames"]
    assert len(left) == 5  # başlangıç + 4 olay
    assert left[-1]["risk"]["level"] == "CRITICAL"
    assert all(f["risk"]["level"] != "CRITICAL" for f in right)


def test_tek_cok_ornek_karsilastirmasi():
    c = compare("ornek", SCEN)
    assert c["left"]["frames"][-1]["deadlocked"] == ["P1", "P2"]
    assert all(not f["deadlocked"] for f in c["right"]["frames"])
    assert any(f["cycles"] for f in c["right"]["frames"])
