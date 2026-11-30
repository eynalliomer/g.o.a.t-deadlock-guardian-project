"""ADIM 1 testleri: Process ve Resource sınıfları."""
from collections import deque

from ogren.modeller import Process, Resource, State


# --- State -----------------------------------------------------------------
def test_state_uc_uyesi_var():
    assert {s.name for s in State} == {"RUNNING", "WAITING", "TERMINATED"}


# --- Process ---------------------------------------------------------------
def test_process_baslangic_degerleri():
    p = Process("P1")
    assert p.name == "P1"
    assert p.state == State.RUNNING
    assert p.held == []


def test_process_listeleri_birbirinden_bagimsiz():
    p1, p2 = Process("P1"), Process("P2")
    p1.held.append("R1")
    assert p2.held == []          # p2'nin listesi etkilenmemeli


def test_process_repr():
    assert repr(Process("P1")) == "P1 (RUNNING)"


def test_process_repr_durum_degisince_guncellenir():
    p = Process("P2")
    p.state = State.WAITING
    assert repr(p) == "P2 (WAITING)"


# --- Resource --------------------------------------------------------------
def test_resource_baslangic_degerleri():
    r = Resource("R1")
    assert r.name == "R1"
    assert r.owner is None
    assert isinstance(r.queue, deque)
    assert len(r.queue) == 0


def test_resource_kuyruklari_birbirinden_bagimsiz():
    r1, r2 = Resource("R1"), Resource("R2")
    r1.queue.append(Process("P1"))
    assert len(r2.queue) == 0


def test_resource_bossa_is_free_true():
    assert Resource("R1").is_free() is True


def test_resource_doluysa_is_free_false():
    r = Resource("R1")
    r.owner = Process("P1")
    assert r.is_free() is False


def test_resource_repr_bos():
    assert repr(Resource("R1")) == "R1 (boş)"


def test_resource_repr_dolu():
    r = Resource("R1")
    r.owner = Process("P1")
    assert repr(r) == "R1 (sahibi: P1)"
