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
