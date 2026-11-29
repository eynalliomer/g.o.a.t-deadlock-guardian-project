# Canlı Simülasyon Arayüzü: Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deadlock Guardian için anlatım, serbest ve karşılaştırma modları olan, sistem kullanıldıkça canlı değişen dört grafikli (RAG, risk nabzı, kaynak doluluğu, bekleme matrisi) bir web arayüzü.

**Architecture:** Mevcut Python motoru (`Simulation`) değişmeden kalır; yalnızca iki yeni eylem (`add_process`, `add_resource`), `goto(n)` ve adım başına boş birim sayısı eklenir. Yeni `src/api.py` motor durumunu JSON'a çevirir; `src/app.py` bunu `/api/...` adreslerinden sunar. Tarayıcı tarafı kütüphanesiz JavaScript + SVG'dir (`src/static/canli/`); algoritmaları yeniden yazmaz, yalnızca çizer. Eski dashboard `/pano` adresine taşınır.

**Tech Stack:** Python 3.14, Flask 3.1, pytest; düz JavaScript (ES2020), SVG, CSS değişkenleri. İnternet/kütüphane gerekmez.

**Tasarım belgesi:** `docs/superpowers/specs/2026-09-29-canli-simulasyon-arayuzu-design.md`

**Tasarımdan tek sapma:** Karşılaştırma sahnesi, `ui.js` çok büyümesin diye ayrı `compare.js` dosyasına alındı.

---

## Dosya haritası

| Dosya | Durum | Sorumluluk |
|---|---|---|
| `src/engine.py` | değişir | `add_process`, `add_resource`, `goto`, `Step.free_units`, `initial_free` |
| `src/api.py` | yeni | `serialize(sim, scenario)`, `compare(name, dir)`, `COMPARISONS` |
| `src/app.py` | değişir | `/` → canlı arayüz, `/pano/...` → eski dashboard, `/api/...` |
| `src/dashboard_view.py` | değişir | form adresleri `/pano/...` |
| `src/static/canli/index.html` | yeni | sayfa iskeleti |
| `src/static/canli/canli.css` | yeni | iki tema, yerleşim, animasyonlar |
| `src/static/canli/api.js` | yeni | `fetch` + uyarı baloncuğu |
| `src/static/canli/graph.js` | yeni | `RagView`: kuvvet yerleşimi, canlı RAG, sürükle-bırak |
| `src/static/canli/charts.js` | yeni | risk nabzı, doluluk şeritleri, bekleme matrisi |
| `src/static/canli/compare.js` | yeni | karşılaştırma sahnesi |
| `src/static/canli/ui.js` | yeni | modlar, anlatı, kontroller, menüler, klavye |
| `scenarios/final_demo.json` | değişir | olaylara `note` açıklamaları |
| `scenarios/karsilastirma_ayni_sira.json` | yeni | sıralama karşılaştırmasının sağ tarafı |
| `scenarios/karsilastirma_tek_ornek.json` | yeni | örnek karşılaştırmasının sol tarafı |
| `tests/test_canli_engine.py`, `tests/test_canli_api.py`, `tests/test_canli_app.py` | yeni | testler |
| `tests/test_week9_app.py`, `tests/test_week10_cli.py` | değişir | eski dashboard adresleri `/pano` |

---

### Task 1: Motor: düğüm ekleme, goto, boş birim sayısı

**Files:**
- Modify: `src/engine.py`
- Test: `tests/test_canli_engine.py`

- [ ] **Step 1: Write the failing tests** → `tests/test_canli_engine.py`

```python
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
```

- [ ] **Step 2: Run to verify they fail**

Run: `python -m pytest tests/test_canli_engine.py -q`
Expected: FAIL (`Bilinmeyen action: add_resource`, `goto`/`initial_free` yok).

- [ ] **Step 3: Implement** in `src/engine.py`

Import ve sabitler (dosyanın başı):
```python
import json
import re
from dataclasses import dataclass, field
...
ACTIONS = {"acquire", "release", "recover", "terminate", "preempt", "add_process", "add_resource"}
NAME_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,12}$")  # düğüm adları HTML'e girer: yalnızca güvenli karakterler
```

`Step`'in son alanı:
```python
    applied: list = field(default_factory=list)  # uygulanan kurtarma seçenekleri
    free_units: int = 0  # adımdan sonra bütün kaynaklarda boşta kalan toplam birim (risk nabzı için)
```

`_reset`'in sonuna ve yeni yardımcı:
```python
        self.initial_risk = assess_risk(self.process_list, self.resource_list)
        self.initial_free = self._free_units()

    def _free_units(self) -> int:
        return sum(r.available_instances for r in self.resource_list)
```

`undo`'yu `goto` üzerine kur:
```python
    def goto(self, n: int):
        """Geçmişin ilk n eylemine döner: baştan başlayıp yalnızca onları yeniden oynatır."""
        if not 0 <= n <= len(self.history):
            raise ValueError(f"Geçersiz adım: {n} (0 ile {len(self.history)} arasında olmalı).")
        replay = [(s.action, s.from_scenario) for s in self.history[:n]]
        self._reset()
        for action, from_scenario in replay:
            self._apply(action, from_scenario)

    def undo(self):
        """Son eylemi geri alır."""
        if self.history:
            self.goto(len(self.history) - 1)
```

Yeni düğüm ekleme yardımcısı (`_record`'un altına):
```python
    def _add_node(self, action: dict, n: int) -> str:
        """add_process / add_resource: doğrular, ekler, adım başlığını döner."""
        name = action.get("name") or ""
        if not NAME_PATTERN.match(name):
            raise ValueError("Ad 1-12 karakter olmalı; yalnızca harf, rakam, _ ve - kullanılabilir.")
        if name in self.processes or name in self.resources:
            raise ValueError(f"{name} adı zaten kullanılıyor.")
        if action["action"] == "add_resource":
            total = action.get("total_instances", 1)
            if not isinstance(total, int) or isinstance(total, bool) or total < 1:
                raise ValueError("Kaynağın birim sayısı en az 1 olmalı.")
            self.resources[name] = Resource(name, total_instances=total, event_log=self.event_log)
            return f"{n}. Yeni kaynak: {name} ({total} birim)"
        priority = action.get("priority", 1)
        if not isinstance(priority, int) or isinstance(priority, bool) or priority < 1:
            raise ValueError("Öncelik en az 1 olmalı.")
        max_claim = action.get("max")
        if max_claim is not None and (
            not isinstance(max_claim, dict)
            or any(r not in self.resources or not isinstance(v, int) or isinstance(v, bool) or v < 0
                   for r, v in max_claim.items())
        ):
            raise ValueError("Max, mevcut kaynaklar için 0 ya da daha büyük tam sayılar olmalı.")
        self.processes[name] = Process(name, max_claim=max_claim, priority=priority)
        return f"{n}. Yeni process: {name}"
```

`_apply` içinde `recover` dalından hemen sonra:
```python
        elif kind in ("add_process", "add_resource"):
            title = self._add_node(action, n)
        else:
```
(mevcut `else:` bloğu aynen kalır).

`_apply`'ın sonunda `Step` oluşturma:
```python
        step = Step(title, action, from_scenario, assess_risk(self.process_list, self.resource_list),
                    decision, applied, self._free_units())
```

- [ ] **Step 4: Run tests**

Run: `python -m pytest -q`
Expected: bütün testler geçer (140 + 16 yeni).

- [ ] **Step 5: Commit**

```bash
git add src/engine.py tests/test_canli_engine.py
git commit -m "Canlı arayüz: motora düğüm ekleme, goto ve boş birim sayısı"
```

---

### Task 2: JSON görünümü (api.py) ve karşılaştırma senaryoları

**Files:**
- Create: `src/api.py`, `scenarios/karsilastirma_ayni_sira.json`, `scenarios/karsilastirma_tek_ornek.json`
- Modify: `scenarios/final_demo.json` (olaylara `note`)
- Test: `tests/test_canli_api.py`

- [ ] **Step 1: Senaryolar**

`scenarios/karsilastirma_ayni_sira.json`:
```json
{
    "description": "Karşılaştırma (sağ): iki process de kaynakları aynı sırayla (önce R1, sonra R2) istiyor. P2, R1'i beklerken hiçbir şey tutmadığı için döngü kurulamıyor; deadlock yok.",
    "resources": [
        {"name": "R1", "total_instances": 1},
        {"name": "R2", "total_instances": 1}
    ],
    "events": [
        {"action": "acquire", "process": "P1", "resource": "R1"},
        {"action": "acquire", "process": "P2", "resource": "R1"},
        {"action": "acquire", "process": "P1", "resource": "R2"},
        {"action": "release", "process": "P1", "resource": "R2"},
        {"action": "release", "process": "P1", "resource": "R1"},
        {"action": "acquire", "process": "P2", "resource": "R2"},
        {"action": "release", "process": "P2", "resource": "R2"},
        {"action": "release", "process": "P2", "resource": "R1"}
    ]
}
```

`scenarios/karsilastirma_tek_ornek.json`:
```json
{
    "description": "Karşılaştırma (sol): hafta4_dongu_deadlock_yok ile aynı olaylar, ama R1'in tek birimi var. P3 R1'i alamayıp bekliyor; döngü kurulunca P1 ve P2 deadlock'a düşüyor.",
    "resources": [
        {"name": "R1", "total_instances": 1},
        {"name": "R2", "total_instances": 1}
    ],
    "events": [
        {"action": "acquire", "process": "P1", "resource": "R1"},
        {"action": "acquire", "process": "P3", "resource": "R1"},
        {"action": "acquire", "process": "P2", "resource": "R2"},
        {"action": "acquire", "process": "P1", "resource": "R2"},
        {"action": "acquire", "process": "P2", "resource": "R1"}
    ]
}
```

`scenarios/final_demo.json` olayları (`note` eklenir; motor bu alanı yok sayar):
```json
    "events": [
        {"action": "acquire", "process": "P1", "resource": "R1", "note": "Normal çalışma: boşta yeterli kaynak var, kimse beklemiyor."},
        {"action": "acquire", "process": "P1", "resource": "R3"},
        {"action": "acquire", "process": "P3", "resource": "R3", "amount": 2, "note": "R3'te yalnızca 1 birim boş: P3 bekliyor. Bekleme var ama sistem hâlâ güvenli."},
        {"action": "acquire", "process": "P2", "resource": "R2", "note": "Henüz kimse kilitlenmedi, ama Banker's artık herkesin bitebileceği bir sıra bulamıyor. Uyarı deadlock'tan iki adım önce geliyor."},
        {"action": "acquire", "process": "P1", "resource": "R2"},
        {"action": "acquire", "process": "P2", "resource": "R1", "note": "Döngü kapandı: P1 → R2 → P2 → R1 → P1. P1 ile P2 birbirini sonsuza kadar bekleyecek."},
        {"action": "recover", "note": "En ucuz kurban P1: hem R1'i hem R3'ü tuttuğu için sonlandırılması 2 birim serbest bırakıyor."},
        {"action": "release", "process": "P2", "resource": "R1"},
        {"action": "release", "process": "P2", "resource": "R2"},
        {"action": "release", "process": "P3", "resource": "R3", "amount": 2, "note": "Herkes işini bitirdi; sistem yeniden LOW."}
    ]
```

- [ ] **Step 2: Write failing tests** → `tests/test_canli_api.py`

```python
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
```

- [ ] **Step 3: Run to verify fail**

Run: `python -m pytest tests/test_canli_api.py -q` → Expected: `ModuleNotFoundError: src.api`.

- [ ] **Step 4: Implement** `src/api.py`

```python
"""Canlı arayüz için JSON görünümü: motorun durumunu tarayıcının çizebileceği sözlüklere çevirir.

Hiçbir algoritma burada çalışmaz; hepsi motordan (Simulation.analysis) gelir. Bu modül yalnızca
"tarayıcı neyi çizecek?" sorusunun cevabını hazırlar: düğümlerin çakışma grubu, oklar,
bekleme matrisi, risk seyri.
"""
import os

from src.dashboard_view import describe_event
from src.engine import Simulation
from src.process import ProcessState

# Karşılaştırma sahneleri: (senaryo dosyası, etiket, tek cümlelik açıklama)
COMPARISONS = {
    "siralama": {
        "title": "Kaynak sıralaması: aynı işler, farklı sıra",
        "left": ("hafta4_deadlock.json", "Ters sıra",
                 "P1 önce R1'i, P2 önce R2'yi istiyor: döngü kuruluyor, deadlock."),
        "right": ("karsilastirma_ayni_sira.json", "Aynı sıra",
                  "Herkes önce R1'i, sonra R2'yi istiyor: döngü kurulamıyor, deadlock yok."),
    },
    "ornek": {
        "title": "Tek örnekli ve çok örnekli kaynak",
        "left": ("karsilastirma_tek_ornek.json", "R1'in tek birimi var",
                 "Döngü kuruluyor ve kırılacak yedek birim yok: deadlock."),
        "right": ("hafta4_dongu_deadlock_yok.json", "R1'in iki birimi var",
                  "Aynı döngü, ama R1'in ikinci birimi beklemeyen P3'te: deadlock yok."),
    },
}


def _cycle_pairs(cycles):
    """Döngülerdeki ardışık (u, v) çiftleri; son düğümden başa dönüş dahil."""
    return {(c[i], c[(i + 1) % len(c)]) for c in cycles for i in range(len(c))}


def _group(process, deadlocked) -> str:
    """Çakışma ayrımı: deadlock / waiting / free / terminated."""
    if process.state == ProcessState.TERMINATED:
        return "terminated"
    if process.name in deadlocked:
        return "deadlock"
    if process.state == ProcessState.WAITING:
        return "waiting"
    return "free"


def _wait_matrix(sim, cycles) -> dict:
    """Pi, Pj'nin tuttuğu bir kaynağı bekliyorsa Pi → Pj: aynı döngüdelerse "cycle", değilse "wait"."""
    def same_cycle(a, b):
        return any(a in c and b in c for c in cycles)

    matrix = {}
    for r in sim.resource_list:
        for waiter, _ in r.waiting_queue:
            for holder in r.allocation:
                if holder is waiter:
                    continue
                row = matrix.setdefault(waiter.name, {})
                if row.get(holder.name) != "cycle":  # "cycle" hiçbir zaman "wait"e düşmez
                    row[holder.name] = "cycle" if same_cycle(waiter.name, holder.name) else "wait"
    return matrix


def _timeline(sim) -> list:
    first = sim.initial_risk.level.name
    items = [{"step": 0, "level": first, "free_units": sim.initial_free, "title": "Başlangıç",
              "deadlock": first == "CRITICAL", "recovery": False}]
    for i, s in enumerate(sim.history, start=1):
        level = s.risk.level.name
        items.append({"step": i, "level": level, "free_units": s.free_units, "title": s.title,
                      "deadlock": level == "CRITICAL", "recovery": bool(s.applied)})
    return items


def serialize(sim, scenario) -> dict:
    """Motorun anlık durumunun tamamı (tasarım belgesi 3.4)."""
    a = sim.analysis()
    cycles = a.report.cycles
    pairs = _cycle_pairs(cycles)
    deadlocked = set(a.report.deadlocked)

    processes = []
    for p in sim.process_list:
        need = None
        if p.max_claim is not None:
            need = {r: n - p.held_resources.get(r, 0) for r, n in p.max_claim.items()}
        processes.append({"name": p.name, "state": p.state.name, "held": dict(p.held_resources),
                          "max": p.max_claim, "need": need, "priority": p.priority,
                          "group": _group(p, deadlocked)})

    resources, edges = [], []
    for r in sim.resource_list:
        resources.append({"name": r.name, "total": r.total_instances, "available": r.available_instances,
                          "allocation": {p.name: n for p, n in r.allocation.items()},
                          "queue": [[p.name, n] for p, n in r.waiting_queue]})
        for p, n in r.allocation.items():
            edges.append({"from": r.name, "to": p.name, "kind": "assign", "amount": n,
                          "cycle": (r.name, p.name) in pairs})
        for p, n in r.waiting_queue:
            edges.append({"from": p.name, "to": r.name, "kind": "request", "amount": n,
                          "cycle": (p.name, r.name) in pairs})

    event = sim.next_event()
    last = None
    if sim.history:
        s = sim.history[-1]
        last = {"title": s.title, "decision": s.decision.status if s.decision else None,
                "note": s.action.get("note"), "applied": [o.label() for o in s.applied]}

    return {
        "scenario": scenario,
        "description": sim.description,
        "cursor": sim.cursor,
        "total_events": len(sim.data["events"]),
        "history_length": len(sim.history),
        "next_event": None if event is None else {"action": event["action"], "text": describe_event(event)},
        "processes": processes,
        "resources": resources,
        "edges": edges,
        "cycles": cycles,
        "deadlocked": sorted(deadlocked),
        "wait_matrix": _wait_matrix(sim, cycles),
        "risk": {"level": a.risk.level.name, "reasons": a.risk.reasons},
        "safety": None if a.safety is None else {"safe": a.safety[0], "sequence": a.safety[1]},
        "options": [{"index": i, "label": o.label(), "cost": o.cost, "kind": o.kind}
                    for i, o in enumerate(a.options)],
        "timeline": _timeline(sim),
        "last": last,
    }


def compare(name, scenario_dir) -> dict:
    """Karşılaştırma sahnesi: iki senaryonun her adımdaki durumu (tarayıcı adım adım oynatır)."""
    spec = COMPARISONS[name]
    result = {"name": name, "title": spec["title"]}
    for side in ("left", "right"):
        file, label, caption = spec[side]
        sim = Simulation.from_file(os.path.join(scenario_dir, file))
        frames = [serialize(sim, file)]
        while sim.step() is not None:
            frames.append(serialize(sim, file))
        result[side] = {"scenario": file, "label": label, "caption": caption, "frames": frames}
    return result
```

- [ ] **Step 5: Run tests** → `python -m pytest -q` → Expected: hepsi geçer.

- [ ] **Step 6: Commit**

```bash
git add src/api.py scenarios/ tests/test_canli_api.py
git commit -m "Canlı arayüz: motor durumunun JSON görünümü ve karşılaştırma senaryoları"
```

---

### Task 3: Flask: API adresleri, eski dashboard `/pano`'ya

**Files:**
- Modify: `src/app.py`, `src/dashboard_view.py`, `tests/test_week9_app.py`, `tests/test_week10_cli.py`
- Test: `tests/test_canli_app.py`

- [ ] **Step 1: Write failing tests** → `tests/test_canli_app.py`

```python
"""Canlı arayüzün Flask tarafı: sayfa, statik dosyalar ve JSON API."""
import pytest

from src.app import create_app


@pytest.fixture
def client():
    app = create_app("final_demo.json")
    app.config["TESTING"] = True
    return app.test_client()


def test_ana_sayfa_canli_arayuz(client):
    html = client.get("/").get_data(as_text=True)
    assert "/static/canli/ui.js" in html and 'id="rag"' in html


def test_statik_dosyalar_sunuluyor(client):
    for name in ["api.js", "graph.js", "charts.js", "compare.js", "ui.js", "canli.css"]:
        assert client.get(f"/static/canli/{name}").status_code == 200


def test_eski_dashboard_pano_adresinde(client):
    assert "Deadlock Guardian" in client.get("/pano").get_data(as_text=True)


def test_durum_ve_adim(client):
    assert client.get("/api/state").get_json()["cursor"] == 0
    s = client.post("/api/step").get_json()
    assert s["cursor"] == 1 and s["last"]["title"].startswith("1. P1")


def test_eylem_ve_hata(client):
    ok = client.post("/api/action", json={"action": "acquire", "process": "P2", "resource": "R2"})
    assert ok.status_code == 200 and ok.get_json()["processes"][1]["held"] == {"R2": 1}
    bad = client.post("/api/action", json={"action": "release", "process": "P1", "resource": "R1"})
    assert bad.status_code == 400 and "bırakamaz" in bad.get_json()["error"]
    assert client.get("/api/state").get_json()["history_length"] == 1


@pytest.mark.parametrize("body", [
    None,
    [],
    {"action": "acquire", "process": "P1", "resource": "R1", "amount": "2"},
    {"action": "acquire", "process": "P1", "resource": "R1", "amount": True},
])
def test_gecersiz_govde_400(client, body):
    assert client.post("/api/action", json=body).status_code == 400


def test_geri_al_sifirla_goto(client):
    for _ in range(3):
        client.post("/api/step")
    assert client.post("/api/undo").get_json()["cursor"] == 2
    assert client.post("/api/goto/1").get_json()["cursor"] == 1
    assert client.post("/api/goto/9").status_code == 400
    assert client.post("/api/reset").get_json()["cursor"] == 0


def test_kurtarma_secenegi(client):
    for _ in range(6):
        client.post("/api/step")
    s = client.post("/api/option/0").get_json()
    assert s["deadlocked"] == [] and s["last"]["applied"] == ["Sonlandır: P1"]
    assert client.post("/api/option/5").status_code == 400


def test_senaryo_yukleme_ve_bos_sistem(client):
    s = client.post("/api/load", json={"scenario": "hafta4_deadlock.json"}).get_json()
    assert s["scenario"] == "hafta4_deadlock.json"
    assert client.post("/api/load", json={"scenario": "../README.md"}).status_code == 400
    s = client.post("/api/empty").get_json()
    assert s["processes"] == [] and s["resources"] == []
    s = client.post("/api/action", json={"action": "add_resource", "name": "R1"}).get_json()
    assert s["resources"][0]["name"] == "R1"
    assert "final_demo.json" in client.get("/api/scenarios").get_json()


def test_karsilastirma(client):
    assert client.get("/api/compare/siralama").get_json()["left"]["label"] == "Ters sıra"
    assert client.get("/api/compare/yok").status_code == 404
```

- [ ] **Step 2: Eski dashboard testlerini `/pano`'ya taşı**

```bash
sed -i '' 's#client.post("/#client.post("/pano/#g; s#client.get("/")#client.get("/pano")#g; s#action="/option/0"#action="/pano/option/0"#g' tests/test_week9_app.py tests/test_week10_cli.py
```

- [ ] **Step 3: Run to verify fail** → `python -m pytest -q` → Expected: yeni testler ve `/pano` testleri FAIL (404).

- [ ] **Step 4: `src/dashboard_view.py` form adresleri**

Dosyanın başına (importların altına) `PREFIX = "/pano"  # eski dashboard'un adresi (ana sayfa artık canlı arayüz)` ekle ve form adreslerini değiştir:
- `action="/load"` → `action="{PREFIX}/load"`
- `_button("/reset"` → `_button(f"{PREFIX}/reset"`, aynı şekilde `/undo`, `/step`
- `_button(f"/option/{i}"` → `_button(f"{PREFIX}/option/{i}"`
- `action="/action"` → `action="{PREFIX}/action"`

- [ ] **Step 5: `src/app.py`'yi yeniden yaz**

```python
"""Web arayüzü (MVC'deki Controller).

Çalıştırma:  python -m src.app   →  http://127.0.0.1:5050
(5000 değil: macOS'te AirPlay alıcısı 5000 portunu kullanıyor.)

  /           canlı arayüz (src/static/canli/): tarayıcı /api/... adreslerinden JSON alır
  /pano       eski dashboard (JavaScript'siz yedek): form → POST → yönlendir → GET
  /api/...    JSON API: her POST yeni durumu döndürür, hata olursa 400 + {"error": ...}

İki arayüz aynı motoru (state["sim"]) paylaşır.
"""
import os

from flask import Flask, jsonify, redirect, request

from src.api import COMPARISONS, compare, serialize
from src.dashboard_view import PREFIX, render_dashboard
from src.engine import Simulation

SCENARIO_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scenarios")
DEFAULT_SCENARIO = "final_demo.json"
EMPTY = {"description": "Boş sistem: process ve kaynakları kendin ekle.", "resources": [], "events": []}
ERRORS = (ValueError, KeyError, IndexError, TypeError)


def list_scenarios() -> list:
    return sorted(f for f in os.listdir(SCENARIO_DIR) if f.endswith(".json"))


def create_app(scenario: str = DEFAULT_SCENARIO) -> Flask:
    app = Flask(__name__)
    # Tek kullanıcılı yerel demo: durum sunucunun belleğinde tutulur.
    state = {"scenario": scenario, "sim": Simulation.from_file(os.path.join(SCENARIO_DIR, scenario)), "error": None}

    def load_scenario(name):
        if name not in list_scenarios():  # yalnızca scenarios/ klasöründeki dosyalar
            raise ValueError(f"Senaryo bulunamadı: {name}")
        state["sim"] = Simulation.from_file(os.path.join(SCENARIO_DIR, name))
        state["scenario"] = name

    def reset():
        state["sim"] = Simulation(state["sim"].data)

    # ---------- canlı arayüz + JSON API ----------

    @app.get("/")
    def live():
        return app.send_static_file("canli/index.html")

    def api(action):
        """Eylemi uygular ve yeni durumu döner; hata olursa durum değişmeden 400."""
        try:
            action()
        except ERRORS as e:
            return jsonify({"error": str(e)}), 400
        return jsonify(serialize(state["sim"], state["scenario"]))

    def body() -> dict:
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise ValueError("Geçersiz istek gövdesi: JSON nesnesi bekleniyor.")
        return data

    @app.get("/api/state")
    def api_state():
        return api(lambda: None)

    @app.get("/api/scenarios")
    def api_scenarios():
        return jsonify(list_scenarios())

    @app.post("/api/load")
    def api_load():
        return api(lambda: load_scenario(body().get("scenario", "")))

    @app.post("/api/empty")
    def api_empty():
        def action():
            state["sim"] = Simulation(dict(EMPTY))
            state["scenario"] = "(boş sistem)"
        return api(action)

    @app.post("/api/step")
    def api_step():
        return api(lambda: state["sim"].step())

    @app.post("/api/undo")
    def api_undo():
        return api(lambda: state["sim"].undo())

    @app.post("/api/reset")
    def api_reset():
        return api(reset)

    @app.post("/api/goto/<int:n>")
    def api_goto(n):
        return api(lambda: state["sim"].goto(n))

    @app.post("/api/option/<int:index>")
    def api_option(index):
        return api(lambda: state["sim"].apply_option(index))

    @app.post("/api/action")
    def api_action():
        def action():
            data = body()
            amount = data.get("amount", 1)
            if not isinstance(amount, int) or isinstance(amount, bool):
                raise ValueError("Birim sayısı tam sayı olmalı.")
            state["sim"].apply(data)
        return api(action)

    @app.get("/api/compare/<name>")
    def api_compare(name):
        if name not in COMPARISONS:
            return jsonify({"error": f"Karşılaştırma bulunamadı: {name}"}), 404
        return jsonify(compare(name, SCENARIO_DIR))

    # ---------- eski dashboard (/pano) ----------

    def run(action):
        """Eylemi uygular; hata olursa durumu bozmadan mesajı bir sonraki sayfada gösterir."""
        try:
            action()
        except ERRORS as e:
            state["error"] = str(e)
        return redirect(PREFIX)

    @app.get(PREFIX)
    def dashboard():
        error, state["error"] = state["error"], None  # hata mesajı yalnızca bir kez gösterilir
        return render_dashboard(state["sim"], state["scenario"], list_scenarios(), error)

    @app.post(f"{PREFIX}/load")
    def load():
        return run(lambda: load_scenario(request.form.get("scenario", "")))

    @app.post(f"{PREFIX}/step")
    def step():
        return run(lambda: state["sim"].step())

    @app.post(f"{PREFIX}/undo")
    def undo():
        return run(lambda: state["sim"].undo())

    @app.post(f"{PREFIX}/reset")
    def reset_route():
        return run(reset)

    @app.post(f"{PREFIX}/option/<int:index>")
    def option(index):
        return run(lambda: state["sim"].apply_option(index))

    @app.post(f"{PREFIX}/action")
    def manual_action():
        def action():
            sim = state["sim"]
            process, resource = request.form["process"], request.form["resource"]
            if process not in sim.processes or resource not in sim.resources:
                raise ValueError("Geçersiz process ya da kaynak.")
            amount = int(request.form.get("amount", 1))
            if amount < 1:
                raise ValueError("Birim sayısı en az 1 olmalı.")
            sim.apply({"action": request.form["action"], "process": process, "resource": resource,
                       "amount": amount})
        return run(action)

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5050, debug=False)
```

- [ ] **Step 6: Geçici statik dosyalar** (Task 4-7'de doldurulacak; testin statik dosya kontrolü için şimdilik boş oluştur)

```bash
mkdir -p src/static/canli && touch src/static/canli/{api.js,graph.js,charts.js,compare.js,ui.js,canli.css}
```
ve `src/static/canli/index.html` için Task 4 Step 1'deki içeriği yaz.

- [ ] **Step 7: Run tests** → `python -m pytest -q` → Expected: hepsi geçer.

- [ ] **Step 8: Commit**

```bash
git add src/app.py src/dashboard_view.py src/static tests/
git commit -m "Canlı arayüz: JSON API; eski dashboard /pano adresine taşındı"
```

---

### Task 4: Sayfa iskeleti, temalar, API istemcisi

**Files:** Create `src/static/canli/index.html`, `canli.css`, `api.js`

- [ ] **Step 1: `index.html`**

```html
<!doctype html>
<html lang="tr" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Deadlock Guardian · Canlı</title>
<link rel="stylesheet" href="/static/canli/canli.css">
</head>
<body>
<header class="topbar">
  <div class="brand">🛡 Deadlock Guardian</div>
  <nav class="modes">
    <button class="mode active" data-mode="anlatim">Anlatım</button>
    <button class="mode" data-mode="serbest">Serbest</button>
    <button class="mode" data-mode="karsilastir">Karşılaştır</button>
  </nav>
  <select id="scenario" title="Senaryo"></select>
  <div class="spacer"></div>
  <span id="risk-badge" class="risk-badge">RİSK</span>
  <button id="theme" title="Koyu / açık tema">☀ Açık tema</button>
</header>

<main id="live" class="live">
  <section class="stage panel">
    <svg id="rag" class="rag" aria-label="Resource Allocation Graph"></svg>
    <div class="legend">
      <span><i class="swatch free"></i>SERBEST</span>
      <span><i class="swatch waiting"></i>BEKLİYOR</span>
      <span><i class="swatch deadlock"></i>DEADLOCK</span>
      <span>düz ok: atama (R → P)</span>
      <span>kesikli ok: istek (P → R)</span>
    </div>
  </section>
  <aside class="side">
    <section class="panel">
      <h2>Risk nabzı</h2>
      <svg id="pulse" class="pulse" aria-label="Risk seyri"></svg>
    </section>
    <section class="panel grow">
      <div class="tabs">
        <button class="tab active" data-tab="fill">Kaynak doluluğu</button>
        <button class="tab" data-tab="matrix">Bekleme matrisi</button>
      </div>
      <div id="fill" class="tabpane"></div>
      <div id="matrix" class="tabpane hidden"></div>
    </section>
  </aside>
  <footer class="bottombar panel">
    <div id="narration" class="narration"></div>
    <div id="controls" class="controls"></div>
  </footer>
</main>

<main id="compare" class="compare hidden">
  <div class="cmp-head">
    <h2 id="cmp-title"></h2>
    <div class="cmp-picker">
      <button class="cmp-pick" data-name="siralama">Sıralama</button>
      <button class="cmp-pick" data-name="ornek">Tek / çok örnekli</button>
    </div>
  </div>
  <div class="cmp-sides">
    <section class="panel cmp-side">
      <h3 id="cmp-left-label"></h3>
      <svg id="cmp-left" class="rag" aria-label="Sol sistem"></svg>
      <p id="cmp-left-status" class="cmp-status"></p>
      <p id="cmp-left-caption" class="muted"></p>
    </section>
    <section class="panel cmp-side">
      <h3 id="cmp-right-label"></h3>
      <svg id="cmp-right" class="rag" aria-label="Sağ sistem"></svg>
      <p id="cmp-right-status" class="cmp-status"></p>
      <p id="cmp-right-caption" class="muted"></p>
    </section>
  </div>
  <div class="cmp-controls">
    <button id="cmp-reset">⟲ Baştan</button>
    <button id="cmp-prev">◀ Geri</button>
    <button id="cmp-play" class="primary">▶ Oynat</button>
    <button id="cmp-next">İleri ▶</button>
    <span id="cmp-step" class="progress-inline"></span>
  </div>
</main>

<div id="menu" class="menu hidden"></div>
<div id="toasts" class="toasts"></div>

<script src="/static/canli/api.js"></script>
<script src="/static/canli/graph.js"></script>
<script src="/static/canli/charts.js"></script>
<script src="/static/canli/compare.js"></script>
<script src="/static/canli/ui.js"></script>
</body>
</html>
```

- [ ] **Step 2: `canli.css`**

```css
/* Deadlock Guardian · canlı arayüz. Renkler iki temada değişkenlerle tanımlı. */
:root, [data-theme="dark"] {
  --bg: #0a1322; --bg-glow: #16294a; --panel: #111f36; --panel-border: #1f3556;
  --text: #e6edf6; --muted: #8fa6c4; --accent: #e0762b; --on-accent: #0a1322;
  --red: #ff5c5c; --orange: #f0a64a; --yellow: #f2c14e; --green: #3ddc84; --grey: #6b7a90;
  --node-fill: #0f1c30; --res-fill: #1b2d4a; --res-stroke: #f0a64a; --edge: #9fb3cc;
  --button: #1a2e4d; --shadow: #000a;
}
[data-theme="light"] {
  --bg: #f5f4ef; --bg-glow: #ffffff; --panel: #ffffff; --panel-border: #d5dce4;
  --text: #13233a; --muted: #5b6b80; --accent: #b85a12; --on-accent: #ffffff;
  --red: #b83227; --orange: #c9731c; --yellow: #a67c00; --green: #2e7d4f; --grey: #8a97a8;
  --node-fill: #fbfbf8; --res-fill: #fbefd9; --res-stroke: #b9770e; --edge: #4a5a70;
  --button: #e8ecf1; --shadow: #0003;
}
.lv-LOW { --lv: var(--green); } .lv-MEDIUM { --lv: var(--yellow); }
.lv-HIGH { --lv: var(--orange); } .lv-CRITICAL { --lv: var(--red); }

* { box-sizing: border-box; }
html, body { margin: 0; height: 100%; }
body { background: radial-gradient(circle at 30% 15%, var(--bg-glow), var(--bg) 65%); color: var(--text);
  font-family: -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; overflow: hidden; }
.hidden { display: none !important; }
.muted { color: var(--muted); font-size: 13px; }
button, select, input { font: inherit; font-size: 15px; color: var(--text); background: var(--button);
  border: 1px solid var(--panel-border); border-radius: 8px; padding: 7px 12px; }
button { cursor: pointer; }
button:hover:not(:disabled) { border-color: var(--accent); }
button:disabled { opacity: .4; cursor: default; }
button.primary { background: var(--accent); border-color: var(--accent); color: var(--on-accent); font-weight: 600; }

/* üst çubuk */
.topbar { height: 60px; display: flex; align-items: center; gap: 16px; padding: 0 20px;
  border-bottom: 1px solid var(--panel-border); }
.brand { font-weight: 700; font-size: 20px; white-space: nowrap; }
.modes { display: flex; gap: 4px; padding: 4px; border-radius: 10px; background: var(--panel);
  border: 1px solid var(--panel-border); }
.mode { border: none; background: transparent; }
.mode.active { background: var(--accent); color: var(--on-accent); font-weight: 600; }
.spacer { flex: 1; }
.risk-badge { font-weight: 700; padding: 6px 14px; border-radius: 999px; letter-spacing: .5px;
  color: var(--on-accent); background: var(--lv, var(--grey)); }
.risk-badge.lv-CRITICAL { animation: alarm 1.2s ease-in-out infinite; }
@keyframes alarm { 50% { box-shadow: 0 0 0 6px color-mix(in srgb, var(--red) 35%, transparent); } }

/* canlı düzen: sahne + yan sütun + alt çubuk */
.live { height: calc(100vh - 60px); display: grid; gap: 14px; padding: 14px;
  grid-template-columns: minmax(0, 2fr) minmax(330px, 1fr); grid-template-rows: minmax(0, 1fr) auto; }
.panel { background: color-mix(in srgb, var(--panel) 92%, transparent); border: 1px solid var(--panel-border);
  border-radius: 14px; padding: 12px 14px; }
.stage { position: relative; padding: 0; overflow: hidden; }
.rag { width: 100%; height: 100%; display: block; touch-action: none; user-select: none; }
.legend { position: absolute; left: 14px; bottom: 10px; display: flex; gap: 14px; flex-wrap: wrap;
  font-size: 12px; color: var(--muted); pointer-events: none; }
.swatch { display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 5px; }
.swatch.free { background: var(--green); } .swatch.waiting { background: var(--orange); }
.swatch.deadlock { background: var(--red); }
.side { display: flex; flex-direction: column; gap: 14px; min-height: 0; }
.side h2, .narration h2 { margin: 0 0 6px; font-size: 13px; text-transform: uppercase; letter-spacing: 1px;
  color: var(--muted); }
.pulse { width: 100%; height: 190px; display: block; }
.grow { flex: 1; min-height: 0; overflow: auto; }
.tabs { display: flex; gap: 6px; margin-bottom: 10px; }
.tab { font-size: 14px; padding: 5px 10px; }
.tab.active { border-color: var(--accent); color: var(--accent); }
.bottombar { grid-column: 1 / -1; display: flex; gap: 20px; align-items: flex-start; }
.narration { flex: 1; min-width: 0; }
.narration p { margin: 3px 0; font-size: 17px; line-height: 1.45; }
.narration .n-title { font-weight: 600; font-size: 19px; }
.narration .n-result { color: var(--muted); }
.narration .n-note { color: var(--accent); }
.options { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; align-items: center; }
.narration .n-options-title { width: 100%; color: var(--muted); font-size: 13px; }
.option-card.best { border-color: var(--green); box-shadow: 0 0 0 1px var(--green); }
.controls { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; justify-content: flex-end; max-width: 52%; }
.progress { width: 100%; text-align: right; color: var(--muted); font-size: 14px; }

/* canlı RAG */
.node { cursor: grab; }
.node .shape { stroke-width: 3; transition: stroke .4s, fill .4s; }
.node.process .shape { fill: var(--node-fill); stroke: var(--green); }
.node.g-waiting .shape { stroke: var(--orange); }
.node.g-deadlock .shape { stroke: var(--red); animation: throb 1.4s ease-in-out infinite; }
.node.g-terminated { opacity: .45; }
.node.g-terminated .shape { stroke: var(--grey); stroke-dasharray: 5 4; }
.node.resource .shape { fill: var(--res-fill); stroke: var(--res-stroke); }
.node .label { fill: var(--text); font-weight: 700; font-size: 17px; pointer-events: none; }
.node .tag { font-size: 11px; font-weight: 700; letter-spacing: .8px; fill: var(--muted); pointer-events: none; }
.node.g-deadlock .tag { fill: var(--red); } .node.g-waiting .tag { fill: var(--orange); }
.node.g-free .tag { fill: var(--green); }
.dot.free { fill: none; stroke: var(--muted); stroke-width: 1.5; }
@keyframes throb { 50% { stroke-width: 6; } }
.edge { fill: none; stroke: var(--edge); stroke-width: 2.5; }
.edge.request { stroke-dasharray: 8 6; animation: march 1s linear infinite; }
.edge.assign.new { stroke-dasharray: 1; stroke-dashoffset: 1; animation: draw .7s ease forwards; }
.edge.request.new { animation: march 1s linear infinite, fadein .7s ease; }
.edge.cycle { stroke: var(--red); stroke-width: 4; filter: drop-shadow(0 0 5px var(--red)); }
.edge.cycle-warn { stroke: var(--orange); stroke-width: 4; }
@keyframes march { to { stroke-dashoffset: -14; } }
@keyframes draw { to { stroke-dashoffset: 0; } }
@keyframes fadein { from { opacity: 0; } }
.m-normal { fill: var(--edge); } .m-red { fill: var(--red); } .m-warn { fill: var(--orange); }
.edge-label { fill: var(--muted); font-size: 13px; font-weight: 700; }
.hull { fill: var(--red); fill-opacity: .10; stroke: var(--red); stroke-opacity: .14; stroke-width: 70;
  stroke-linejoin: round; }
.hull.warn { fill: var(--orange); stroke: var(--orange); }
.dragline { stroke: var(--accent); stroke-width: 3; stroke-dasharray: 6 5; }
.dragline.ok { stroke: var(--green); }
.drop-target { fill: none; stroke: var(--green); stroke-width: 3; }

/* risk nabzı */
.band { opacity: .12; } .band-LOW { fill: var(--green); } .band-MEDIUM { fill: var(--yellow); }
.band-HIGH { fill: var(--orange); } .band-CRITICAL { fill: var(--red); }
.band-label { fill: var(--muted); font-size: 11px; font-weight: 700; }
.risk-line { fill: none; stroke: var(--text); stroke-width: 2.5; }
.free-line { fill: none; stroke: var(--accent); stroke-width: 1.5; stroke-dasharray: 4 3; opacity: .8; }
.mark { cursor: pointer; fill: var(--lv, var(--muted)); stroke: var(--panel); stroke-width: 2; }
.mark.deadlock { fill: var(--red); } .mark.recovery { fill: var(--green); }
.mark.current { stroke: var(--text); stroke-width: 3; }
.axis-note { fill: var(--muted); font-size: 11px; }

/* doluluk şeritleri ve bekleme matrisi */
.fill-row { display: grid; grid-template-columns: 44px 1fr; gap: 6px 10px; align-items: center; margin-bottom: 10px; }
.fill-name { font-weight: 700; }
.fill-cells { display: flex; flex-wrap: wrap; gap: 4px; }
.cell { min-width: 44px; height: 30px; border-radius: 6px; border: 1px dashed var(--muted); font-size: 13px;
  font-weight: 700; display: flex; align-items: center; justify-content: center; color: #0a1322;
  transition: background .5s; }
.cell.used { border: none; }
.fill-queue { grid-column: 2; display: flex; gap: 4px; flex-wrap: wrap; }
.queue-badge { font-size: 12px; color: var(--orange); border: 1px solid var(--orange); border-radius: 999px; padding: 1px 8px; }
.matrix { border-collapse: separate; border-spacing: 4px; font-size: 13px; }
.matrix td { text-align: center; padding: 6px; min-width: 52px; }
.mcell { background: color-mix(in srgb, var(--muted) 12%, transparent); border-radius: 6px; }
.mcell.diag { opacity: .3; }
.mcell.cycle { background: var(--red); color: #0a1322; font-weight: 700; }
.mcell.wait { background: var(--orange); color: #0a1322; font-weight: 700; }

/* menü ve uyarı baloncukları */
.menu { position: fixed; z-index: 10; width: 260px; max-height: 70vh; overflow: auto; display: flex;
  flex-direction: column; gap: 6px; padding: 12px; background: var(--panel); border: 1px solid var(--accent);
  border-radius: 12px; box-shadow: 0 10px 30px var(--shadow); }
.menu h3 { margin: 0 0 4px; }
.menu p { margin: 0; font-size: 13px; color: var(--muted); }
.menu label { display: flex; justify-content: space-between; align-items: center; gap: 8px; font-size: 13px; }
.menu input { width: 90px; }
.toasts { position: fixed; right: 20px; bottom: 20px; z-index: 20; display: flex; flex-direction: column; gap: 8px; }
.toast { max-width: 420px; padding: 10px 14px; border-radius: 8px; background: var(--panel);
  border-left: 5px solid var(--accent); box-shadow: 0 6px 20px var(--shadow); animation: fadein .3s; }
.toast.error { border-left-color: var(--red); }

/* karşılaştırma */
.compare { height: calc(100vh - 60px); padding: 14px 20px; display: flex; flex-direction: column; gap: 10px; }
.cmp-head { display: flex; align-items: center; gap: 20px; }
.cmp-head h2 { margin: 0; font-size: 22px; }
.cmp-picker { display: flex; gap: 8px; }
.cmp-pick.active { border-color: var(--accent); color: var(--accent); }
.cmp-sides { flex: 1; min-height: 0; display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
.cmp-side { display: flex; flex-direction: column; min-height: 0; }
.cmp-side h3 { margin: 0; }
.cmp-side .rag { flex: 1; min-height: 0; }
.cmp-status { margin: 6px 0 0; font-weight: 600; font-size: 17px; color: var(--lv, var(--text)); }
.cmp-controls { display: flex; gap: 8px; align-items: center; justify-content: center; }
.progress-inline { color: var(--muted); }
```

- [ ] **Step 3: `api.js`**

```javascript
// Sunucuyla konuşma: her çağrı yeni durumu döner; hata olursa uyarı baloncuğu gösterip hatayı fırlatır.
(function () {
  window.DG = window.DG || {};

  DG.toast = function (text, kind = "info") {
    const box = document.getElementById("toasts");
    const t = document.createElement("div");
    t.className = "toast " + kind;
    t.textContent = text;
    box.append(t);
    setTimeout(() => t.remove(), 4000);
  };

  async function call(method, url, body) {
    let res;
    try {
      res = await fetch(url, {
        method,
        headers: {"Content-Type": "application/json"},
        body: body === undefined ? undefined : JSON.stringify(body),
      });
    } catch (e) {
      DG.toast("Sunucuya ulaşılamıyor. python -m src.app çalışıyor mu?", "error");
      throw e;
    }
    const data = await res.json();
    if (!res.ok) {
      DG.toast(data.error || "Beklenmeyen hata", "error");
      throw new Error(data.error);
    }
    return data;
  }

  DG.api = {
    state: () => call("GET", "/api/state"),
    scenarios: () => call("GET", "/api/scenarios"),
    load: name => call("POST", "/api/load", {scenario: name}),
    empty: () => call("POST", "/api/empty"),
    step: () => call("POST", "/api/step"),
    undo: () => call("POST", "/api/undo"),
    reset: () => call("POST", "/api/reset"),
    goto: n => call("POST", `/api/goto/${n}`),
    option: i => call("POST", `/api/option/${i}`),
    action: body => call("POST", "/api/action", body),
    compare: name => call("GET", `/api/compare/${name}`),
  };
})();
```

- [ ] **Step 4: Run tests** → `python -m pytest tests/test_canli_app.py -q` → Expected: geçer.

- [ ] **Step 5: Commit** → `git add src/static && git commit -m "Canlı arayüz: sayfa iskeleti, iki tema ve API istemcisi"`

---

### Task 5: Canlı RAG (`graph.js`)

**Files:** Create `src/static/canli/graph.js`

- [ ] **Step 1: Yaz**

```javascript
// Canlı Resource Allocation Graph: kuvvet yerleşimi, akan oklar, çakışma bölgesi, sürükle-bırak.
(function () {
  window.DG = window.DG || {};
  const NS = "http://www.w3.org/2000/svg";
  const PROCESS_R = 30, RES_W = 84, RES_H = 58;
  const PALETTE = ["#4C9AFF", "#A78BFA", "#2DD4BF", "#F472B6", "#60A5FA", "#C084FC", "#22D3EE", "#E879F9"];
  const TAGS = {deadlock: "DEADLOCK", waiting: "BEKLİYOR", free: "SERBEST", terminated: "SONLANDI"};
  let uid = 0;

  // Her process'e sırasına göre sabit bir kimlik rengi (graf ve doluluk şeritlerinde aynı renk).
  DG.processColors = processes =>
    Object.fromEntries(processes.map((p, i) => [p.name, PALETTE[i % PALETTE.length]]));

  function el(tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }

  // Noktaların dışbükey zarfı (monotone chain): çakışma bölgesinin sınırı.
  function convexHull(points) {
    const pts = points.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    if (pts.length < 3) return pts;
    const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
    const lower = [], upper = [];
    for (const p of pts) {
      while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], p) <= 0) lower.pop();
      lower.push(p);
    }
    for (const p of pts.reverse()) {
      while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], p) <= 0) upper.pop();
      upper.push(p);
    }
    return lower.slice(0, -1).concat(upper.slice(0, -1));
  }

  class RagView {
    constructor(svg, options = {}) {
      this.svg = svg;
      this.opts = options;  // {interactive, onRequest(process, resource), onNodeClick(kind, data, event)}
      this.uid = ++uid;
      this.nodes = new Map();  // ad → {name, kind, x, y, vx, vy, data, g}
      this.edges = [];
      this.edgeKeys = new Set();
      this.state = null;
      this.alpha = 1;  // "sıcaklık": 1'de düğümler hızlı yerleşir, 0'a yaklaşınca durulur
      this.drag = null;
      this.colors = {};

      const defs = el("defs", {}, svg);
      for (const kind of ["normal", "red", "warn"]) {
        const m = el("marker", {id: `arrow-${kind}-${this.uid}`, viewBox: "0 0 10 10", refX: 9, refY: 5,
                                markerWidth: 7, markerHeight: 7, orient: "auto-start-reverse"}, defs);
        el("path", {d: "M0,0 L10,5 L0,10 z", class: "m-" + kind}, m);
      }
      this.layers = {};
      for (const name of ["hulls", "edges", "nodes", "drag"]) this.layers[name] = el("g", {}, svg);

      this.resize();
      new ResizeObserver(() => this.resize()).observe(svg);
      svg.addEventListener("pointermove", e => this.onMove(e));
      svg.addEventListener("pointerup", e => this.onUp(e));
      svg.addEventListener("pointerleave", () => this.cancelDrag());
      this.tick = this.tick.bind(this);
      requestAnimationFrame(this.tick);
    }

    resize() {
      const r = this.svg.getBoundingClientRect();
      this.w = Math.max(r.width, 200);
      this.h = Math.max(r.height, 200);
      this.svg.setAttribute("viewBox", `0 0 ${this.w} ${this.h}`);
      this.alpha = Math.max(this.alpha, 0.3);
    }

    // Yeni durum geldi: düğümleri adına göre eşle (var olanlar yerinde kalır, süzülerek yeni yerine geçer).
    update(state) {
      this.state = state;
      this.colors = DG.processColors(state.processes);
      const seen = new Set();
      const place = (item, kind, i, total) => {
        seen.add(item.name);
        let n = this.nodes.get(item.name);
        if (!n) {
          const x = this.w * (i + 1) / (total + 1), y = kind === "process" ? this.h * 0.3 : this.h * 0.7;
          n = {name: item.name, kind, x: x + (Math.random() - 0.5) * 20, y: y + (Math.random() - 0.5) * 20,
               vx: 0, vy: 0, g: this.createNode(item.name, kind)};
          this.nodes.set(item.name, n);
        }
        n.data = item;
        this.styleNode(n);
      };
      state.processes.forEach((p, i) => place(p, "process", i, state.processes.length));
      state.resources.forEach((r, i) => place(r, "resource", i, state.resources.length));
      for (const [name, n] of this.nodes) {
        if (!seen.has(name)) { n.g.remove(); this.nodes.delete(name); }
      }
      this.edges = state.edges.map(e => ({...e, key: `${e.from}|${e.to}|${e.kind}`}));
      this.renderEdges();
      this.alpha = 1;
      this.draw();
    }

    createNode(name, kind) {
      const g = el("g", {class: "node " + kind}, this.layers.nodes);
      if (kind === "process") {
        el("circle", {r: PROCESS_R, class: "shape"}, g);
      } else {
        el("rect", {x: -RES_W / 2, y: -RES_H / 2, width: RES_W, height: RES_H, rx: 10, class: "shape"}, g);
        el("g", {class: "dots"}, g);
      }
      const label = el("text", {class: "label", "text-anchor": "middle", y: kind === "process" ? 6 : -6}, g);
      label.textContent = name;
      if (kind === "process") el("text", {class: "tag", "text-anchor": "middle", y: PROCESS_R + 20}, g);
      g.addEventListener("pointerdown", e => this.onDown(e, name));
      return g;
    }

    styleNode(n) {
      const d = n.data;
      if (n.kind === "process") {
        n.g.setAttribute("class", `node process g-${d.group}`);
        n.g.querySelector(".shape").style.fill = this.colors[d.name] + "33";  // kimlik rengi, %20 opak
        n.g.querySelector(".tag").textContent = TAGS[d.group];
        return;
      }
      // Kaynak: her birim bir nokta; verilmiş birim onu tutan process'in rengini alır.
      const dots = n.g.querySelector(".dots");
      dots.replaceChildren();
      const owners = [];
      for (const [p, k] of Object.entries(d.allocation)) for (let i = 0; i < k; i++) owners.push(p);
      const gap = Math.min(14, (RES_W - 16) / Math.max(d.total, 1));
      const start = -gap * (d.total - 1) / 2;
      for (let i = 0; i < d.total; i++) {
        const c = el("circle", {cx: start + i * gap, cy: 14, r: 5, class: owners[i] ? "dot used" : "dot free"}, dots);
        if (owners[i]) c.style.fill = this.colors[owners[i]];
      }
    }

    renderEdges() {
      const layer = this.layers.edges;
      layer.replaceChildren();
      const dead = new Set(this.state.deadlocked);
      const keys = new Set();
      for (const e of this.edges) {
        keys.add(e.key);
        const proc = e.kind === "assign" ? e.to : e.from;
        const tone = !e.cycle ? "normal" : dead.has(proc) ? "red" : "warn";
        const cls = ["edge", e.kind];
        if (tone === "red") cls.push("cycle");
        if (tone === "warn") cls.push("cycle-warn");
        if (!this.edgeKeys.has(e.key)) cls.push("new");  // yeni ok: çizilerek belirir
        const attrs = {class: cls.join(" "), "marker-end": `url(#arrow-${tone}-${this.uid})`};
        if (e.kind === "assign") attrs.pathLength = 1;
        e.path = el("path", attrs, layer);
        if (e.amount > 1) {
          e.label = el("text", {class: "edge-label", "text-anchor": "middle"}, layer);
          e.label.textContent = "×" + e.amount;
        }
      }
      this.edgeKeys = keys;
    }

    tick() {
      if (this.alpha > 0.01 || this.drag) {
        this.simulate();
        this.draw();
      }
      requestAnimationFrame(this.tick);
    }

    // Kuvvetler: düğümler birbirini iter, oklar yay gibi çeker, hafif merkeze ve katmana çekim.
    simulate() {
      const nodes = [...this.nodes.values()], a = this.alpha;
      for (let i = 0; i < nodes.length; i++) {
        for (let j = i + 1; j < nodes.length; j++) {
          const p = nodes[i], q = nodes[j];
          let dx = q.x - p.x, dy = q.y - p.y;
          const d2 = dx * dx + dy * dy || 0.01, d = Math.sqrt(d2), f = 9000 / d2 * a;
          dx /= d; dy /= d;
          p.vx -= dx * f; p.vy -= dy * f; q.vx += dx * f; q.vy += dy * f;
        }
      }
      for (const e of this.edges) {
        const s = this.nodes.get(e.from), t = this.nodes.get(e.to);
        if (!s || !t) continue;
        const dx = t.x - s.x, dy = t.y - s.y, d = Math.hypot(dx, dy) || 1, f = (d - 170) * 0.02 * a;
        s.vx += dx / d * f; s.vy += dy / d * f; t.vx -= dx / d * f; t.vy -= dy / d * f;
      }
      for (const n of nodes) {
        const held = this.drag && this.drag.name === n.name && this.drag.moved && !this.drag.linking;
        if (held) { n.vx = n.vy = 0; continue; }  // elle taşınan kaynak imleci izler
        n.vx += (this.w / 2 - n.x) * 0.004 * a;
        n.vy += (this.h / 2 - n.y) * 0.004 * a;
        n.vy += (n.kind === "process" ? -0.6 : 0.6) * a;  // processler üstte, kaynaklar altta
        n.vx *= 0.82; n.vy *= 0.82;
        n.x = Math.max(50, Math.min(this.w - 50, n.x + n.vx));
        n.y = Math.max(50, Math.min(this.h - 70, n.y + n.vy));
      }
      this.alpha *= 0.985;
    }

    // Okun başladığı/bittiği nokta düğümün kenarında olsun (ok şeklin içine girmesin).
    border(n, tx, ty) {
      const dx = tx - n.x, dy = ty - n.y, d = Math.hypot(dx, dy) || 1;
      if (n.kind === "process") return [n.x + dx / d * (PROCESS_R + 4), n.y + dy / d * (PROCESS_R + 4)];
      const s = Math.min((RES_W / 2 + 4) / Math.abs(dx || 1e-6), (RES_H / 2 + 4) / Math.abs(dy || 1e-6));
      return [n.x + dx * s, n.y + dy * s];
    }

    draw() {
      for (const n of this.nodes.values()) {
        n.g.setAttribute("transform", `translate(${n.x.toFixed(1)},${n.y.toFixed(1)})`);
      }
      for (const e of this.edges) {
        const s = this.nodes.get(e.from), t = this.nodes.get(e.to);
        if (!s || !t || !e.path) continue;
        const [x1, y1] = this.border(s, t.x, t.y), [x2, y2] = this.border(t, s.x, s.y);
        // Aynı çift arasında hem atama hem istek olabilir: ikisini ters yönlere hafifçe büküyoruz.
        const nx = -(y2 - y1), ny = x2 - x1, len = Math.hypot(nx, ny) || 1, bend = e.kind === "request" ? 18 : -18;
        const cx = (x1 + x2) / 2 + nx / len * bend, cy = (y1 + y2) / 2 + ny / len * bend;
        e.path.setAttribute("d", `M${x1},${y1} Q${cx},${cy} ${x2},${y2}`);
        if (e.label) { e.label.setAttribute("x", cx); e.label.setAttribute("y", cy - 6); }
      }
      this.drawHulls();
    }

    // Çakışma bölgesi: her döngünün (ve deadlock'ta ona takılan processlerin) etrafında yumuşak bir alan.
    drawHulls() {
      const layer = this.layers.hulls;
      layer.replaceChildren();
      if (!this.state) return;
      const dead = new Set(this.state.deadlocked);
      for (const cycle of this.state.cycles) {
        const members = new Set(cycle);
        const hot = cycle.some(name => dead.has(name));
        if (hot) {
          for (const e of this.edges) if (e.kind === "request" && dead.has(e.from) && members.has(e.to)) members.add(e.from);
        }
        const pts = [];
        for (const name of members) {
          const n = this.nodes.get(name);
          if (!n) continue;
          for (let k = 0; k < 8; k++) pts.push([n.x + Math.cos(k * Math.PI / 4) * 30, n.y + Math.sin(k * Math.PI / 4) * 30]);
        }
        el("polygon", {points: convexHull(pts).map(p => p.join(",")).join(" "), class: hot ? "hull" : "hull warn"}, layer);
      }
    }

    // --- sürükle-bırak ve tıklama ---
    point(e) {
      const r = this.svg.getBoundingClientRect();
      return {x: (e.clientX - r.left) * this.w / r.width, y: (e.clientY - r.top) * this.h / r.height};
    }

    hit(x, y, kind) {
      for (const n of this.nodes.values()) {
        if (kind && n.kind !== kind) continue;
        const inside = n.kind === "process"
          ? Math.hypot(n.x - x, n.y - y) < PROCESS_R + 6
          : Math.abs(n.x - x) < RES_W / 2 + 6 && Math.abs(n.y - y) < RES_H / 2 + 6;
        if (inside) return n;
      }
      return null;
    }

    onDown(e, name) {
      if (!this.opts.interactive) return;
      e.preventDefault();
      const p = this.point(e);
      this.drag = {name, startX: p.x, startY: p.y, moved: false, linking: false};
    }

    onMove(e) {
      const d = this.drag;
      if (!d) return;
      const p = this.point(e), n = this.nodes.get(d.name);
      if (!n) return;
      if (!d.moved && Math.hypot(p.x - d.startX, p.y - d.startY) < 5) return;  // titreme tıklamayı bozmasın
      d.moved = true;
      if (n.kind === "process") {
        // Process sürükleniyor: kendisi yerinde kalır, imlece bir ok uzanır (istek mi, taşıma mı bırakınca belli olur).
        d.linking = true;
        const target = this.hit(p.x, p.y, "resource");
        const layer = this.layers.drag;
        layer.replaceChildren();
        el("line", {x1: n.x, y1: n.y, x2: p.x, y2: p.y, class: "dragline" + (target ? " ok" : "")}, layer);
        if (target) {
          el("rect", {x: target.x - RES_W / 2 - 8, y: target.y - RES_H / 2 - 8, width: RES_W + 16,
                      height: RES_H + 16, rx: 14, class: "drop-target"}, layer);
        }
      } else {
        n.x = p.x; n.y = p.y;  // kaynak doğrudan taşınır
        this.alpha = Math.max(this.alpha, 0.3);
      }
    }

    onUp(e) {
      const d = this.drag;
      if (!d) return;
      this.cancelDrag();
      const n = this.nodes.get(d.name);
      if (!n) return;
      if (!d.moved) { this.opts.onNodeClick && this.opts.onNodeClick(n.kind, n.data, e); return; }
      if (d.linking) {
        const p = this.point(e), target = this.hit(p.x, p.y, "resource");
        if (target) {
          this.opts.onRequest && this.opts.onRequest(n.name, target.name);
        } else {
          n.x = p.x; n.y = p.y; n.vx = n.vy = 0;  // boş alana bırakıldı: yalnızca taşı
          this.alpha = Math.max(this.alpha, 0.3);
        }
      }
    }

    cancelDrag() {
      this.drag = null;
      this.layers.drag.replaceChildren();
    }
  }

  DG.RagView = RagView;
})();
```

- [ ] **Step 2: Commit** → `git add src/static/canli/graph.js && git commit -m "Canlı arayüz: kuvvet yerleşimli canlı RAG ve sürükle-bırak"`

(Görsel doğrulama Task 8'de, ui.js bağlandıktan sonra.)

---

### Task 6: Grafikler (`charts.js`)

**Files:** Create `src/static/canli/charts.js`

- [ ] **Step 1: Yaz**

```javascript
// Yan sütun grafikleri: risk nabzı (SVG), kaynak doluluk şeritleri ve bekleme matrisi (HTML).
(function () {
  window.DG = window.DG || {};
  const NS = "http://www.w3.org/2000/svg";
  const LEVELS = ["LOW", "MEDIUM", "HIGH", "CRITICAL"];

  function el(tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }

  function div(cls, text) {
    const d = document.createElement("div");
    d.className = cls;
    if (text !== undefined) d.textContent = text;
    return d;
  }

  // Risk nabzı: dört yatay bant üzerinde basamaklı risk çizgisi + boş birim eğrisi.
  function drawPulse(svg, timeline, current, onPick) {
    const r = svg.getBoundingClientRect(), W = Math.max(r.width, 200), H = Math.max(r.height, 120);
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.replaceChildren();
    const left = 78, right = 14, top = 8, bottom = 22, bandH = (H - top - bottom) / 4;
    LEVELS.forEach((lv, i) => {
      const y = top + (3 - i) * bandH;
      el("rect", {x: left, y, width: W - left - right, height: bandH, class: "band band-" + lv}, svg);
      el("text", {x: left - 8, y: y + bandH / 2 + 4, "text-anchor": "end", class: "band-label"}, svg).textContent = lv;
    });
    const n = timeline.length;
    const xs = i => left + (n <= 1 ? (W - left - right) / 2 : i * (W - left - right) / (n - 1));
    const yLevel = lv => top + (3 - LEVELS.indexOf(lv)) * bandH + bandH / 2;
    const maxFree = Math.max(1, ...timeline.map(t => t.free_units));
    const yFree = f => H - bottom - f / maxFree * (H - top - bottom);

    el("polyline", {points: timeline.map((t, i) => `${xs(i)},${yFree(t.free_units)}`).join(" "), class: "free-line"}, svg);
    let d = "";
    timeline.forEach((t, i) => { d += i === 0 ? `M${xs(i)},${yLevel(t.level)}` : ` H${xs(i)} V${yLevel(t.level)}`; });
    el("path", {d, class: "risk-line"}, svg);

    timeline.forEach((t, i) => {
      const x = xs(i), y = yLevel(t.level);
      const mark = t.recovery
        ? el("rect", {x: x - 6, y: y - 6, width: 12, height: 12, transform: `rotate(45 ${x} ${y})`, class: "mark recovery"}, svg)
        : el("circle", {cx: x, cy: y, r: i === current ? 7 : 5, class: "mark lv-" + t.level + (t.deadlock ? " deadlock" : "")}, svg);
      if (i === current) mark.classList.add("current");
      el("title", {}, mark).textContent = `${t.title} · ${t.level} · boş birim ${t.free_units} (tıkla: bu adıma dön)`;
      mark.addEventListener("click", () => onPick && onPick(t.step));
    });
    el("text", {x: W - right, y: H - 6, "text-anchor": "end", class: "axis-note"}, svg).textContent =
      "kesikli çizgi: boş birim · ◆ kurtarma";
  }

  // Doluluk şeritleri: her kaynak bir satır, her birim bir kutucuk (tutan process'in renginde).
  function drawFill(box, state) {
    box.replaceChildren();
    if (!state.resources.length) { box.append(div("muted", "Henüz kaynak yok.")); return; }
    const colors = DG.processColors(state.processes);
    for (const r of state.resources) {
      const row = div("fill-row");
      row.append(div("fill-name", r.name));
      const cells = div("fill-cells");
      const owners = [];
      for (const [p, k] of Object.entries(r.allocation)) for (let i = 0; i < k; i++) owners.push(p);
      for (let i = 0; i < r.total; i++) {
        const c = div("cell" + (owners[i] ? " used" : ""), owners[i] || "");
        if (owners[i]) c.style.background = colors[owners[i]];
        c.title = owners[i] ? `${r.name} birimi: ${owners[i]} elinde` : `${r.name} birimi: boş`;
        cells.append(c);
      }
      row.append(cells);
      const queue = div("fill-queue");
      for (const [p, k] of r.queue) queue.append(div("queue-badge", `${p} bekliyor (${k})`));
      row.append(queue);
      box.append(row);
    }
  }

  // Bekleme matrisi: satır bekleyen, sütun beklenen process (wait-for graph'ın tablo hâli).
  function drawMatrix(box, state) {
    box.replaceChildren();
    const names = state.processes.filter(p => p.group !== "terminated").map(p => p.name);
    if (names.length < 2) { box.append(div("muted", "Matris için en az iki process gerekir.")); return; }
    const reasons = {};
    for (const r of state.resources) {
      for (const [waiter] of r.queue) {
        for (const holder of Object.keys(r.allocation)) {
          if (holder !== waiter) (reasons[waiter + "|" + holder] = reasons[waiter + "|" + holder] || []).push(r.name);
        }
      }
    }
    const table = document.createElement("table");
    table.className = "matrix";
    const head = table.insertRow();
    head.insertCell().textContent = "bekleyen ↓  beklenen →";
    for (const n of names) head.insertCell().textContent = n;
    for (const a of names) {
      const row = table.insertRow();
      row.insertCell().textContent = a;
      for (const b of names) {
        const cell = row.insertCell();
        const kind = (state.wait_matrix[a] || {})[b];
        cell.className = "mcell" + (a === b ? " diag" : "") + (kind ? " " + kind : "");
        if (kind) {
          cell.textContent = kind === "cycle" ? "döngü" : "bekliyor";
          cell.title = `${a} bekliyor; ${b} elindeki kaynak: ${reasons[a + "|" + b].join(", ")}`;
        }
      }
    }
    box.append(table);
    box.append(div("muted", "Kırmızı: aynı döngüde karşılıklı bekleme. Turuncu: tek yönlü bekleme."));
  }

  DG.charts = {drawPulse, drawFill, drawMatrix};
})();
```

- [ ] **Step 2: Commit** → `git add src/static/canli/charts.js && git commit -m "Canlı arayüz: risk nabzı, doluluk şeritleri ve bekleme matrisi"`

---

### Task 7: Modlar, anlatı, kontroller, karşılaştırma (`ui.js`, `compare.js`)

**Files:** Create `src/static/canli/compare.js`, `src/static/canli/ui.js`

- [ ] **Step 1: `compare.js`**

```javascript
// Karşılaştırma sahnesi: iki senaryoyu yan yana, ortak kontrolle adım adım oynatır.
(function () {
  window.DG = window.DG || {};
  const $ = id => document.getElementById(id);
  const cmp = {data: null, i: 0, timer: null, views: null};

  const lastIndex = () => Math.max(cmp.data.left.frames.length, cmp.data.right.frames.length) - 1;

  async function open(name) {
    if (!cmp.views) cmp.views = {left: new DG.RagView($("cmp-left")), right: new DG.RagView($("cmp-right"))};
    stop();
    try {
      cmp.data = await DG.api.compare(name || (cmp.data ? cmp.data.name : "siralama"));
    } catch (e) {
      return;
    }
    cmp.i = 0;
    document.querySelectorAll(".cmp-pick").forEach(b => b.classList.toggle("active", b.dataset.name === cmp.data.name));
    $("cmp-title").textContent = cmp.data.title;
    for (const side of ["left", "right"]) {
      $(`cmp-${side}-label`).textContent = cmp.data[side].label;
      $(`cmp-${side}-caption`).textContent = cmp.data[side].caption;
    }
    show();
  }

  function show() {
    for (const side of ["left", "right"]) {
      const frames = cmp.data[side].frames;
      const f = frames[Math.min(cmp.i, frames.length - 1)];  // kısa taraf son durumunda bekler
      cmp.views[side].update(f);
      const status = $(`cmp-${side}-status`);
      status.className = "cmp-status lv-" + f.risk.level;
      status.textContent = `${f.last ? f.last.title : "Başlangıç"} · RİSK: ${f.risk.level}` +
        (f.deadlocked.length ? ` · deadlock: ${f.deadlocked.join(", ")}` : "");
    }
    $("cmp-step").textContent = `Adım ${cmp.i} / ${lastIndex()}`;
    $("cmp-play").textContent = cmp.timer ? "⏸ Duraklat" : "▶ Oynat";
  }

  function next() { if (cmp.i < lastIndex()) { cmp.i++; show(); } else stop(); }
  function prev() { if (cmp.i > 0) { cmp.i--; show(); } }
  function stop() {
    if (cmp.timer) { clearInterval(cmp.timer); cmp.timer = null; }
    if (cmp.data) show();
  }
  function play() {
    if (cmp.timer) return stop();
    if (cmp.i >= lastIndex()) cmp.i = 0;
    cmp.timer = setInterval(next, 1800);
    show();
  }

  $("cmp-next").addEventListener("click", () => { stop(); next(); });
  $("cmp-prev").addEventListener("click", () => { stop(); prev(); });
  $("cmp-reset").addEventListener("click", () => { stop(); cmp.i = 0; show(); });
  $("cmp-play").addEventListener("click", play);
  document.querySelectorAll(".cmp-pick").forEach(b => b.addEventListener("click", () => open(b.dataset.name)));

  DG.compare = {open, stop, next, prev};
})();
```

- [ ] **Step 2: `ui.js`**

```javascript
// Arayüzün beyni: modlar, "Şimdi ne oldu?" anlatısı, kontroller, menüler, klavye.
// Her eylem sunucuya gider; sunucunun döndürdüğü yeni durum bütün grafikleri yeniden çizer.
(function () {
  const $ = id => document.getElementById(id);
  const ui = {mode: "anlatim", state: null, tab: "fill", playTimer: null, lastLevel: null};

  const rag = new DG.RagView($("rag"), {
    interactive: true,
    onRequest: (process, resource) => {
      if (ui.mode !== "serbest") return DG.toast("Sürükle-bırak serbest modda çalışır.");
      act({action: "acquire", process, resource, amount: 1});
    },
    onNodeClick: (kind, data, event) => openNodeMenu(kind, data, event),
  });

  // --- durum güncelleme ---
  async function refresh(promise) {
    try {
      ui.state = await promise;
    } catch (e) {
      return;  // uyarı baloncuğu api.js'te gösterildi; durum değişmedi
    }
    render();
  }
  const act = body => refresh(DG.api.action(body));

  function render() {
    const s = ui.state;
    if (s.risk.level === "CRITICAL" && ui.lastLevel !== "CRITICAL") stopPlay();  // deadlock anında oynatma durur
    ui.lastLevel = s.risk.level;
    rag.update(s);
    DG.charts.drawPulse($("pulse"), s.timeline, s.timeline.length - 1, n => refresh(DG.api.goto(n)));
    if (ui.tab === "fill") DG.charts.drawFill($("fill"), s);
    else DG.charts.drawMatrix($("matrix"), s);
    const badge = $("risk-badge");
    badge.textContent = "RİSK: " + s.risk.level;
    badge.className = "risk-badge lv-" + s.risk.level;
    syncScenarioSelect();
    renderNarration();
    renderControls();
  }

  // --- "Şimdi ne oldu?" ---
  function renderNarration() {
    const s = ui.state, box = $("narration");
    box.replaceChildren();
    const h = document.createElement("h2");
    h.textContent = "Şimdi ne oldu?";
    box.append(h);
    const line = (cls, text) => { const p = document.createElement("p"); p.className = cls; p.textContent = text; box.append(p); };
    if (!s.last) {
      line("n-title", ui.mode === "anlatim"
        ? "Başlangıç. İlk olaya geçmek için İleri ▶ (ya da → tuşu)."
        : "Serbest mod: bir process'i bir kaynağın üstüne sürükle ya da bir düğüme tıkla.");
      line("n-result", s.description);
    } else {
      line("n-title", s.last.title);
      line("n-result", resultSentence(s));
      if (s.last.note) line("n-note", s.last.note);
    }
    if (s.options.length) box.append(optionButtons(s.options));
  }

  function resultSentence(s) {
    const parts = [];
    if (s.last.applied.length) parts.push("Kurtarma uygulandı, tespit yeniden çalıştı.");
    if (s.last.decision === "UNSAFE") parts.push("Banker's: UNSAFE, artık herkesin bitebileceği bir sıra yok.");
    else if (s.last.decision === "WAIT") parts.push("Boşta yeterli birim yok: process bekliyor.");
    else if (s.last.decision === "SAFE") parts.push("Banker's: SAFE, istek güvenle verilebilirdi.");
    if (s.safety && s.safety.safe && s.last.applied.length) parts.push("Güvenli sıra: " + s.safety.sequence.join(" → ") + ".");
    parts.push(`Risk ${s.risk.level}: ${s.risk.reasons[0]}`);
    return parts.join(" ");
  }

  function optionButtons(options) {
    const wrap = document.createElement("div");
    wrap.className = "options";
    const title = document.createElement("p");
    title.className = "n-options-title";
    title.textContent = "Kurtarma seçenekleri (maliyet = öncelik×10 − serbest bırakılan birim×2 + kurban sayısı×5):";
    wrap.append(title);
    for (const o of options) {
      const b = document.createElement("button");
      b.className = "option-card" + (o.index === 0 ? " best" : "");
      b.textContent = `${o.label} · maliyet ${o.cost}` + (o.index === 0 ? " · önerilen" : "");
      b.addEventListener("click", () => refresh(DG.api.option(o.index)));
      wrap.append(b);
    }
    return wrap;
  }

  // --- kontroller ---
  function renderControls() {
    const s = ui.state, box = $("controls");
    box.replaceChildren();
    const button = (label, onClick, opts = {}) => {
      const b = document.createElement("button");
      b.textContent = label;
      if (opts.primary) b.className = "primary";
      b.disabled = !!opts.disabled;
      b.addEventListener("click", onClick);
      box.append(b);
    };
    if (ui.mode === "anlatim") {
      button("⟲ Baştan", () => { stopPlay(); refresh(DG.api.reset()); });
      button("◀ Geri", () => { stopPlay(); refresh(DG.api.undo()); }, {disabled: s.history_length === 0});
      button(ui.playTimer ? "⏸ Duraklat" : "▶ Oynat", togglePlay, {disabled: !s.next_event && !ui.playTimer});
      button("İleri ▶", () => { stopPlay(); refresh(DG.api.step()); }, {primary: true, disabled: !s.next_event});
      const info = document.createElement("span");
      info.className = "progress";
      info.textContent = `Olay ${s.cursor} / ${s.total_events}` +
        (s.next_event ? ` · Sıradaki: ${s.next_event.text}` : " · Senaryo bitti");
      box.append(info);
    } else {
      button("+ Process", () => openAddForm("process"));
      button("+ Kaynak", () => openAddForm("resource"));
      button("🛠 Otomatik kurtar", () => act({action: "recover"}), {disabled: !s.deadlocked.length});
      button("◀ Geri al", () => refresh(DG.api.undo()), {disabled: s.history_length === 0});
      button("Boş sistem", () => refresh(DG.api.empty()));
    }
  }

  function togglePlay() { ui.playTimer ? stopPlay() : startPlay(); }
  function startPlay() {
    ui.playTimer = setInterval(() => {
      if (!ui.state.next_event) return stopPlay();
      refresh(DG.api.step());
    }, 2500);
    refresh(DG.api.step());
  }
  function stopPlay() {
    if (!ui.playTimer) return;
    clearInterval(ui.playTimer);
    ui.playTimer = null;
    if (ui.state) renderControls();
  }

  // --- düğüm menüsü ve ekleme formu (aynı açılır kutu) ---
  const menu = $("menu");
  function openMenuAt(x, y) {
    menu.style.left = Math.max(10, Math.min(x, innerWidth - 280)) + "px";
    menu.style.top = Math.max(10, Math.min(y, innerHeight - 360)) + "px";
    menu.classList.remove("hidden");
  }
  function closeMenu() { menu.classList.add("hidden"); }
  function menuTitle(text) { menu.replaceChildren(); const h = document.createElement("h3"); h.textContent = text; menu.append(h); }
  function menuLine(text) { const p = document.createElement("p"); p.textContent = text; menu.append(p); }
  function menuButton(label, onClick, opts = {}) {
    const b = document.createElement("button");
    b.textContent = label;
    b.disabled = !!opts.disabled;
    if (opts.primary) b.className = "primary";
    b.addEventListener("click", () => { closeMenu(); onClick(); });
    menu.append(b);
  }
  const pairs = obj => Object.entries(obj).map(([k, n]) => `${k}×${n}`).join(", ") || "—";

  function openNodeMenu(kind, data, event) {
    menuTitle(data.name);
    if (kind === "resource") {
      menuLine(`${data.available} / ${data.total} birim boşta`);
      menuLine("Tutanlar: " + pairs(data.allocation));
      menuLine("Kuyruk: " + (data.queue.map(([p, n]) => `${p} (${n})`).join(", ") || "—"));
    } else {
      menuLine("Durum: " + {deadlock: "deadlock'ta", waiting: "bekliyor", free: "serbest", terminated: "sonlandırıldı"}[data.group]);
      menuLine("Elindeki: " + pairs(data.held));
      if (data.max) menuLine("Max: " + pairs(data.max) + " · Need: " + pairs(data.need));
      if (ui.mode !== "serbest") {
        menuLine("Eylemler serbest modda.");
      } else if (data.group !== "terminated") {
        const blocked = data.state === "WAITING";
        const label = document.createElement("label");
        label.textContent = "Birim";
        const amount = document.createElement("input");
        amount.type = "number"; amount.min = 1; amount.value = 1;
        label.append(amount);
        menu.append(label);
        const units = () => Math.max(1, parseInt(amount.value, 10) || 1);
        for (const r of ui.state.resources) {
          menuButton(`İste: ${r.name}`, () => act({action: "acquire", process: data.name, resource: r.name, amount: units()}), {disabled: blocked});
        }
        for (const r of Object.keys(data.held)) {
          menuButton(`Bırak: ${r}`, () => act({action: "release", process: data.name, resource: r, amount: units()}), {disabled: blocked});
        }
        menuButton("Sonlandır", () => act({action: "terminate", process: data.name}));
        if (blocked) menuLine("Bekleyen process bloke durumda: istek ya da bırakma yapamaz.");
      }
    }
    openMenuAt(event.clientX + 12, event.clientY + 12);
  }

  function openAddForm(kind) {
    const s = ui.state;
    menuTitle(kind === "process" ? "Yeni process" : "Yeni kaynak");
    const field = (text, value, type = "text", min) => {
      const label = document.createElement("label");
      label.textContent = text;
      const input = document.createElement("input");
      input.type = type; input.value = value;
      if (min !== undefined) input.min = min;
      label.append(input);
      menu.append(label);
      return input;
    };
    const prefix = kind === "process" ? "P" : "R";
    const used = new Set([...s.processes.map(p => p.name), ...s.resources.map(r => r.name)]);
    let k = 1;
    while (used.has(prefix + k)) k++;
    const name = field("Ad", prefix + k);
    if (kind === "resource") {
      const total = field("Birim sayısı", 1, "number", 1);
      menuButton("Ekle", () => act({action: "add_resource", name: name.value.trim(), total_instances: parseInt(total.value, 10) || 1}), {primary: true});
    } else {
      const priority = field("Öncelik", 1, "number", 1);
      const bankers = s.processes.length === 0 || s.processes.every(p => p.max);
      menuLine(bankers
        ? "Max (Banker's için): her kaynaktan en fazla kaç birim isteyebilir?"
        : "Diğer processler Max bildirmediği için Banker's kapalı; Max boş bırakılabilir.");
      const maxInputs = {};
      for (const r of s.resources) maxInputs[r.name] = field(`Max ${r.name}`, bankers ? 1 : "", "number", 0);
      menuButton("Ekle", () => {
        const max = {};
        for (const [r, input] of Object.entries(maxInputs)) if (input.value !== "") max[r] = parseInt(input.value, 10) || 0;
        act({action: "add_process", name: name.value.trim(), priority: parseInt(priority.value, 10) || 1,
             max: Object.keys(max).length ? max : null});
      }, {primary: true});
    }
    const r = $("controls").getBoundingClientRect();
    openMenuAt(r.left, r.top - 360);
  }

  document.addEventListener("pointerdown", e => {
    if (!menu.contains(e.target) && !e.target.closest(".node")) closeMenu();
  });

  // --- modlar, sekmeler, tema, senaryo seçimi, klavye ---
  function setMode(mode) {
    ui.mode = mode;
    stopPlay();
    closeMenu();
    DG.compare.stop();
    document.querySelectorAll(".mode").forEach(b => b.classList.toggle("active", b.dataset.mode === mode));
    $("live").classList.toggle("hidden", mode === "karsilastir");
    $("compare").classList.toggle("hidden", mode !== "karsilastir");
    $("scenario").disabled = mode === "karsilastir";
    if (mode === "karsilastir") DG.compare.open();
    else if (ui.state) render();
  }
  document.querySelectorAll(".mode").forEach(b => b.addEventListener("click", () => setMode(b.dataset.mode)));

  document.querySelectorAll(".tab").forEach(b => b.addEventListener("click", () => {
    ui.tab = b.dataset.tab;
    document.querySelectorAll(".tab").forEach(t => t.classList.toggle("active", t === b));
    $("fill").classList.toggle("hidden", ui.tab !== "fill");
    $("matrix").classList.toggle("hidden", ui.tab !== "matrix");
    render();
  }));

  function setTheme(theme) {
    document.documentElement.dataset.theme = theme;
    $("theme").textContent = theme === "dark" ? "☀ Açık tema" : "☾ Koyu tema";
    try { localStorage.setItem("dg-theme", theme); } catch (e) { /* tarayıcı saklamaya izin vermiyor: sorun değil */ }
  }
  $("theme").addEventListener("click", () => {
    setTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark");
    if (ui.state && ui.mode !== "karsilastir") render();
  });

  function syncScenarioSelect() {
    const select = $("scenario");
    if (![...select.options].some(o => o.value === ui.state.scenario)) {
      const o = document.createElement("option");
      o.value = o.textContent = ui.state.scenario;
      select.append(o);
    }
    select.value = ui.state.scenario;
  }
  $("scenario").addEventListener("change", e => { stopPlay(); refresh(DG.api.load(e.target.value)); });

  document.addEventListener("keydown", e => {
    if (e.target.closest("input, select")) return;
    if (e.key === "Escape") return closeMenu();
    if (ui.mode === "karsilastir") {
      if (e.key === "ArrowRight") DG.compare.next();
      if (e.key === "ArrowLeft") DG.compare.prev();
      return;
    }
    if (e.key === "ArrowRight" && ui.mode === "anlatim" && ui.state.next_event) { stopPlay(); refresh(DG.api.step()); }
    if (e.key === "ArrowLeft") { stopPlay(); refresh(DG.api.undo()); }
    if (e.key === " " && ui.mode === "anlatim") { e.preventDefault(); togglePlay(); }
  });

  // --- başlangıç: adresin #kısmı modu ve temayı seçebilir (ör. #serbest veya #karsilastir,acik) ---
  async function init() {
    const hash = location.hash.slice(1).split(",");
    let theme = "dark";
    try { theme = localStorage.getItem("dg-theme") || "dark"; } catch (e) { /* varsayılan koyu */ }
    if (hash.includes("acik")) theme = "light";
    setTheme(theme);
    try {
      const [names, state] = await Promise.all([DG.api.scenarios(), DG.api.state()]);
      for (const name of names) {
        const o = document.createElement("option");
        o.value = o.textContent = name;
        $("scenario").append(o);
      }
      ui.state = state;
    } catch (e) {
      return;
    }
    const mode = ["anlatim", "serbest", "karsilastir"].find(m => hash.includes(m)) || "anlatim";
    setMode(mode);
  }
  init();
})();
```

- [ ] **Step 3: Tüm testler** → `python -m pytest -q` → Expected: hepsi geçer.

- [ ] **Step 4: Commit** → `git add src/static/canli && git commit -m "Canlı arayüz: modlar, anlatı paneli, menüler ve karşılaştırma sahnesi"`

---

### Task 8: Görsel doğrulama ve düzeltmeler

**Files:** gerektiği kadar `src/static/canli/*`

- [ ] **Step 1: Sunucuyu başlat** → `python -m src.app` (arka planda).

- [ ] **Step 2: Anlatım modu, deadlock anı** (durum sunucuda tutulduğu için API ile hazırlanır, sonra sayfa çekilir):

```bash
S=<scratchpad>
curl -s -X POST localhost:5050/api/load -H 'Content-Type: application/json' -d '{"scenario":"final_demo.json"}' >/dev/null
for i in 1 2 3 4 5 6; do curl -s -X POST localhost:5050/api/step >/dev/null; done
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu --hide-scrollbars \
  --virtual-time-budget=6000 --window-size=1600,1000 --screenshot=$S/canli-critical.png "http://127.0.0.1:5050/#anlatim"
```
Kontrol: RAG'de P1-P2 çevresinde kırmızı bölge ve kırmızı döngü okları; P3 turuncu ve "BEKLİYOR"; nabızda 6. nokta CRITICAL; anlatı panelinde not ve kurtarma seçenekleri; rozet "RİSK: CRITICAL".

- [ ] **Step 3: Serbest mod + açık tema** → aynı durumda `#serbest,acik` ile ekran görüntüsü. Kontrol: açık temada okunaklılık, serbest mod düğmeleri.

- [ ] **Step 4: Karşılaştırma** → `#karsilastir` ile ekran görüntüsü. Kontrol: iki graf, başlıklar, "Adım 0 / 7".

- [ ] **Step 5: Bekleme matrisi sekmesi**: gerekirse `ui.js`'te geçici olarak `ui.tab = "matrix"` ile görüntü al, sonra geri al (ya da elle tarayıcıda kontrol).

- [ ] **Step 6: Bulunan sorunları düzelt, testleri çalıştır, commit** → `git commit -m "Canlı arayüz: görsel düzeltmeler"`

---

### Task 9: Belgeler

**Files:** Modify `README.md`, `src/app.py` (docstring zaten güncel), Create `01-Notlar/Canlı Arayüz.md`

- [ ] **Step 1: README "Çalıştırma" bölümü**: `python -m src.app` → `http://127.0.0.1:5050` artık canlı arayüzü açar; üç mod; `#serbest`, `#karsilastir`, `,acik` adres kısayolları; eski dashboard `/pano`.

- [ ] **Step 2: `01-Notlar/Canlı Arayüz.md`**: kararlar (tasarım belgesine bağlantı), mimari özeti, API tablosu, dört grafik, nasıl sunulur (anlatım modunda final demo, serbest modda "hocanın sorusu", karşılaştırma sahneleri).

- [ ] **Step 3: Test + commit** → `python -m pytest -q` sonra `git add README.md "01-Notlar/Canlı Arayüz.md" && git commit -m "Canlı arayüz: belgeler"`

---

## Self-review notları
- **Tasarım kapsamı:** 3.2 (motor eklemeleri) → Task 1; 3.3/3.4 (API, JSON) → Task 2-3; 3.5 (dosyalar) → Task 4-7; 4 (modlar) → Task 7; 5 (grafikler) → Task 5-6; 6 (hatalar) → Task 3 (400) + api.js (baloncuk); 7 (testler) → Task 1-3 + Task 8; 8 (kapsam dışı) → uygulanmadı.
- **Tutarlılık:** `serialize` alan adları (`group`, `wait_matrix`, `timeline`, `last.applied`, `history_length`, `next_event.text`) Task 2 testleri, `graph.js`, `charts.js`, `ui.js` ve `compare.js`'te aynı. `DG.processColors` graph.js'te tanımlı, charts.js'te kullanılıyor (graph.js önce yükleniyor).
