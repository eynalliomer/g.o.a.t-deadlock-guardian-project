"""Anlatım kutucukları: son adımın "ne oldu, neden, nasıl önlenirdi?" açıklaması.

Motoru değiştirmez; yalnızca Simulation'ı ve son adımı okur. Anlatım ve Serbest mod aynı metni kullanır.
Dönen sözlük: kind, title, lines, hint, target (balonun bağlanacağı düğüm), note, pause.
"""
from src.bankers import compute_need, system_state
from src.detection import DeadlockReport, run_to_completion
from src.process import ProcessState


def _pairs(d) -> str:
    return ", ".join(f"{k}: {v}" for k, v in d.items()) or "—"


def _short(title: str) -> str:
    """ "4. P2, R2'den 1 birim istiyor" → "P2, R2'den 1 birim istiyor" """
    return title.split(". ", 1)[1] if ". " in title else title


def _unfinishable(available, maximum, allocation):
    """Banker's'a göre bitemeyecek processler ve boşta olmayan eksikleri: [(ad, {kaynak: eksik})]."""
    need = compute_need(maximum, allocation)
    _, stuck = run_to_completion(available, need, allocation, {p: False for p in maximum})
    return [(p, {r: n for r, n in need[p].items() if n > available.get(r, 0)}) for p in stuck]


def _stuck_lines(available, stuck) -> list:
    lines = [f"Boşta kalan: {_pairs(available)}."]
    for name, missing in stuck[:2]:
        lines.append(f"{name} bitmek için {_pairs(missing)} daha istiyor, boşta yok: bitemez.")
    return lines


def _make(kind, title, lines, target, hint=None, pause=False):
    return {"kind": kind, "title": title, "lines": lines, "hint": hint, "target": target,
            "note": None, "pause": pause}


def _refused(sim, action):
    name, res, amount = action["process"], action["resource"], action.get("amount", 1)
    available, maximum, allocation = system_state(sim.process_list, sim.resource_list)
    available = dict(available)
    available[res] -= amount  # isteği vermiş gibi yap
    allocation = {p: dict(held) for p, held in allocation.items()}
    allocation.setdefault(name, {})[res] = allocation.get(name, {}).get(res, 0) + amount
    lines = ["Verilseydi herkesin bitebileceği bir sıra kalmayacaktı."]
    lines += _stuck_lines(available, _unfinishable(available, maximum, allocation))[1:]
    return _make("refused", f"🛡 Reddedildi: {name}, {res} isteği güvensiz", lines, name,
                 f"{name} bekletildi; güvenli olduğunda yeniden isteyebilir. Deadlock'a giden yol baştan kapandı.",
                 pause=True)


def _recovery(sim, step, safety):
    lines = [f"{o.label()} · maliyet {o.cost} · {o.freed_units} birim serbest kaldı." for o in step.applied]
    if safety is not None and safety[0]:
        lines.append("Güvenli sıra: " + " → ".join(safety[1]) + ".")
    return _make("recovery", "Kurtarma uygulandı, deadlock çözüldü", lines, step.applied[-1].process.name,
                 "Maliyet = öncelik×10 − serbest kalan birim×2 + kurban sayısı×5; en ucuz seçenek önerilir.",
                 pause=True)


def _deadlock(report, action):
    target = action.get("process") if action.get("process") in report.deadlocked else report.deadlocked[0]
    cycle = next((c for c in report.cycles if target in c), report.cycles[0] if report.cycles else None)
    lines = []
    if cycle:
        lines.append("Döngü kapandı: " + DeadlockReport.format_cycle(cycle))
    lines.append("Her process, döngüdeki bir sonrakinin tuttuğu kaynağı bekliyor; döngüyü kıracak boş birim yok.")
    return _make("deadlock", "DEADLOCK: " + ", ".join(report.deadlocked) + " kilitlendi", lines, target,
                 "Önlemek için kaynakları hep aynı sırayla iste ya da Banker's uyarısını dinle. "
                 "Şimdi: bir kurtarma seçeneği uygula.", pause=True)


def _unsafe(sim, step):
    name = step.action["process"]
    available, maximum, allocation = system_state(sim.process_list, sim.resource_list)
    lines = ["İstek verildi ama artık herkesin bitebileceği bir sıra yok (UNSAFE)."]
    lines += _stuck_lines(available, _unfinishable(available, maximum, allocation))
    return _make("unsafe", f"⚠ Güvensiz durum: {_short(step.title)}", lines, name,
                 "Henüz deadlock yok ama yolu açıldı. Banker's korumasını aç: bu istek bekletilirdi.", pause=True)


def _wait(sim, step, report):
    name, res = step.action["process"], sim.resources[step.action["resource"]]
    amount = step.action.get("amount", 1)
    holders = ", ".join(f"{p.name} ({n})" for p, n in res.allocation.items()) or "kimse"
    lines = [f"{name} {amount} birim istiyor; {res.name}: toplam {res.total_instances}, "
             f"boşta {res.available_instances}.",
             f"Tutanlar: {holders}."]
    if report.cycles:
        lines.append(f"RAG'de döngü var ({report.cycle_path()}) ama deadlock yok: döngünün dışındaki biri "
                     f"birim bırakınca zincir çözülür.")
    return _make("wait", f"{name} bekliyor", lines, res.name,
                 f"Sahibi bıraktığında {name} kuyruktan otomatik devam eder.")


def _info(step, safety):
    action = step.action
    target = action.get("process") or action.get("name")
    lines = []
    if step.decision is not None and step.decision.status == "SAFE":
        lines.append("Banker's: SAFE. Güvenli sıra: " + " → ".join(step.decision.sequence) + ".")
    elif action.get("action") == "acquire":
        lines.append("Boşta yeterli birim vardı, istek hemen karşılandı.")
    elif action.get("action") == "release":
        lines.append("Birim kaynağa döndü; bekleyen varsa kuyruktan ona verilir.")
    if safety is not None and not safety[0]:
        lines.append("Sistem hâlâ güvensiz (UNSAFE).")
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
        e = _make("finish", "Senaryo bitti: herkes işini bitirdi", [a.risk.reasons[0]], None, pause=True)
    else:
        e = _info(step, a.safety)
    if finished and e["kind"] == "info":
        e["kind"], e["pause"] = "finish", True
    e["note"] = action.get("note")
    if action.get("pause"):
        e["pause"] = True
    return e


def explain_error(message: str, action: dict) -> dict:
    """Geçersiz işlemin açıklaması: motorun hata mesajı + ne yapılabileceği."""
    target = action.get("process") or action.get("resource") or action.get("name")
    hint = None
    if "WAITING" in message:
        hint = "Bekleyen process bloke durumda: önce beklediği kaynak serbest kalmalı ya da bir kurtarma uygulanmalı."
    elif "bırakamaz" in message:
        hint = "Process'in tuttuğu kaynaklar, kaynaktan ona giden düz oklarla gösterilir."
    elif "Max" in message:
        hint = "Banker's için process, en baştan bildirdiği Max'tan fazlasını isteyemez."
    elif "sonlandırıldı" in message:
        hint = "Sonlandırılan process sistemden çıktı; yeni bir process ekleyebilirsin."
    return _make("error", "Bu işlem yapılamadı", [message], target, hint)
