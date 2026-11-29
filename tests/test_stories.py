"""Anlatım hikâyeleri: Perde 1 deadlock'a gidip kurtarılır, Perde 2 aynı sistemi deadlock'suz bitirir."""
import json
import os

import pytest

from src.engine import Simulation
from src.process import ProcessState

STORIES = ["hikaye1", "hikaye2", "hikaye3"]


def _play(file):
    sim = Simulation.from_file(os.path.join("scenarios", file))
    levels = []
    while sim.step() is not None:
        levels.append(sim.history[-1].risk.level.name)
    return sim, levels


@pytest.mark.parametrize("story", STORIES)
def test_perde1_deadlock_ve_kurtarma(story):
    sim, levels = _play(f"{story}_deadlock.json")
    assert "CRITICAL" in levels
    assert any(s.applied for s in sim.history)
    assert sim.data["next"] == f"{story}_onleme.json" and sim.data["part"] == 1
    assert levels[-1] == "LOW" and all(p.state != ProcessState.WAITING for p in sim.process_list)


@pytest.mark.parametrize("story", STORIES)
def test_perde2_deadlock_yok(story):
    sim, levels = _play(f"{story}_onleme.json")
    assert "CRITICAL" not in levels
    assert sim.data["part"] == 2 and "next" not in sim.data
    assert levels[-1] == "LOW" and all(p.state != ProcessState.WAITING for p in sim.process_list)


@pytest.mark.parametrize("file", [f"{s}_{p}.json" for s in STORIES for p in ("deadlock", "onleme")])
def test_hikaye_alanlari(file):
    with open(os.path.join("scenarios", file), encoding="utf-8") as f:
        data = json.load(f)
    for key in ("story", "part", "part_title", "lesson", "description"):
        assert data[key]


def test_hikaye2_uyari_deadlocktan_once():
    _, levels = _play("hikaye2_deadlock.json")
    assert "HIGH" in levels[:levels.index("CRITICAL")]


def test_hikaye2_onlemede_red_var():
    sim, _ = _play("hikaye2_onleme.json")
    assert sim.data["banker_guard"] is True
    assert any(s.refused for s in sim.history)


def test_hikaye3_dusuk_oncelikli_kurban():
    sim, _ = _play("hikaye3_deadlock.json")
    assert next(s for s in sim.history if s.applied).applied[0].process.name == "P3"


def test_hikaye3_onlemede_deadlocksuz_dongu():
    sim = Simulation.from_file("scenarios/hikaye3_onleme.json")
    saw_cycle = False
    while sim.step() is not None:
        a = sim.analysis()
        saw_cycle |= bool(a.report.cycles) and not a.report.has_deadlock
    assert saw_cycle
