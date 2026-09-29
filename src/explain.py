"""Anlatım kutucukları: son adımın "ne oldu, neden, nasıl önlenirdi?" açıklaması.

Motoru değiştirmez; yalnızca Simulation'ı ve son adımı okur. Anlatım ve Serbest mod aynı metni kullanır.
Dönen sözlük: kind, title, lines, hint, target (balonun bağlanacağı düğüm), note, pause.
"""
from src.bankers import compute_need, system_state
from src.detection import DeadlockReport, run_to_completion
from src.process import ProcessState


def _pairs(d) -> str:
    return ", ".join(f"{k}×{v}" for k, v in d.items()) or "—"


def _short(title: str) -> str:
    """ "4. P2, R2'den 1 birim istiyor" → "P2, R2'den 1 birim istiyor" """
    return title.split(". ", 1)[1] if ". " in title else title


def _unfinishable(available, maximum, allocation):
    """Banker's'a göre bitemeyecek processler ve boşta olmayan eksikleri: [(ad, {kaynak: eksik})]."""
    need = compute_need(maximum, allocation)
    _, stuck = run_to_completion(available, need, allocation, {p: False for p in maximum})
    return [(p, {r: n for r, n in need[p].items() if n > available.get(r, 0)}) for p in stuck]


def _stuck_lines(stuck) -> list:
    return [f"{name} bitemez: {_pairs(missing)} eksik." for name, missing in stuck[:2]]


def _make(kind, title, lines, target, hint=None, pause=False):
    return {"kind": kind, "title": title, "lines": lines, "hint": hint, "target": target,
            "note": None, "pause": pause}


# Metinler bilerek kısa: sunumda göz grafikte, kutucuk yalnızca can alıcı cümleyi söyler.

def _refused(sim, action):
    name, res, amount = action["process"], action["resource"], action.get("amount", 1)
    available, maximum, allocation = system_state(sim.process_list, sim.resource_list)
    available = dict(available)
    available[res] -= amount  # isteği vermiş gibi yap
    allocation = {p: dict(held) for p, held in allocation.items()}
    allocation.setdefault(name, {})[res] = allocation.get(name, {}).get(res, 0) + amount
    lines = ["Verilseydi güvenli sıra kalmazdı:"] + _stuck_lines(_unfinishable(available, maximum, allocation))
    return _make("refused", f"Reddedildi: {name} → {res}", lines, name,
                 f"{name} bekler; deadlock yolu baştan kapandı.", pause=True)


def _recovery(sim, step, safety):
    lines = [f"{o.label()} · maliyet {o.cost}" for o in step.applied]
    if safety is not None and safety[0]:
        lines.append("Güvenli sıra: " + " → ".join(safety[1]))
    return _make("recovery", "Kurtarıldı", lines, step.applied[-1].process.name,
                 "maliyet = öncelik×10 − serbest birim×2 + kurban×5", pause=True)


def _deadlock(report, action):
    target = action.get("process") if action.get("process") in report.deadlocked else report.deadlocked[0]
    cycle = next((c for c in report.cycles if target in c), report.cycles[0] if report.cycles else None)
    lines = [DeadlockReport.format_cycle(cycle)] if cycle else []
    lines.append("Herkes bir sonrakini bekliyor; boş birim yok.")
    return _make("deadlock", "DEADLOCK", lines, target,
                 "Çıkış: kurtarma. Önlemek: sıralama ya da Banker's.", pause=True)


def _unsafe(sim, step):
    name = step.action["process"]
    available, maximum, allocation = system_state(sim.process_list, sim.resource_list)
    lines = ["Deadlock yok ama güvenli sıra da kalmadı:"]
    lines += _stuck_lines(_unfinishable(available, maximum, allocation))
    return _make("unsafe", "UNSAFE", lines, name,
                 "Banker's korumasını aç: bu istek bekletilirdi.", pause=True)


def _wait(sim, step, report):
    name, res = step.action["process"], sim.resources[step.action["resource"]]
    amount = step.action.get("amount", 1)
    holders = ", ".join(p.name for p in res.allocation) or "kimse"
    lines = [f"{name} {amount} birim istiyor; {res.name} dolu ({holders})."]
    if report.cycles:
        lines.append("Döngü var ama deadlock yok: döngü dışındaki birim zinciri çözecek.")
    return _make("wait", f"{name} bekliyor", lines, res.name)


def _info(step, safety):
    action = step.action
    target = action.get("process") or action.get("name")
    lines = []
    if step.decision is not None and step.decision.status == "SAFE":
        lines.append("SAFE: herkes hâlâ bitebilir.")
    if safety is not None and not safety[0]:
        lines.append("Sistem hâlâ UNSAFE.")
    return _make("info", _short(step.title), lines, target)


def explain_step(sim):
    """Son adımın açıklaması; geçmiş boşsa None."""
    if not sim.history:
        return None
    step = sim.history[-1]
    a = sim.analysis()
    action = step.action
    process = sim.processes.get(action.get("process"))
    finished = (step.from_scenario and sim.next_event() is None and a.risk.level.name == "LOW")

    if step.refused:
        e = _refused(sim, action)
    elif step.applied:
        e = _recovery(sim, step, a.safety)
    elif a.report.has_deadlock:
        e = _deadlock(a.report, action)
    elif step.decision is not None and step.decision.status == "UNSAFE":
        e = _unsafe(sim, step)
    elif action.get("action") == "acquire" and process is not None and process.state == ProcessState.WAITING:
        e = _wait(sim, step, a.report)
    elif finished:
        e = _make("finish", "Herkes işini bitirdi", [], None, pause=True)
    else:
        e = _info(step, a.safety)
    e["note"] = action.get("note")
    if action.get("pause"):
        e["pause"] = True
    return e


def explain_error(message: str, action: dict) -> dict:
    """Geçersiz işlemin açıklaması: motorun hata mesajı + ne yapılabileceği."""
    target = action.get("process") or action.get("resource") or action.get("name")
    hint = None
    if "WAITING" in message:
        hint = "Bekleyen process bloke: önce kaynak boşalmalı ya da kurtarma uygulanmalı."
    elif "bırakamaz" in message:
        hint = "Tuttuğu kaynaklar: ona gelen düz oklar."
    elif "Max" in message:
        hint = "Baştan bildirdiği Max'tan fazlasını isteyemez."
    elif "sonlandırıldı" in message:
        hint = "Sonlandırılan process sistemden çıktı."
    return _make("error", "Olmaz", [message], target, hint)
