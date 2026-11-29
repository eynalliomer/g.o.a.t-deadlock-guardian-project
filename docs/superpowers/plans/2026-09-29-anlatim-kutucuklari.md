# Anlatım Kutucukları ve Hikâyeler: Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Canlı arayüzü sadeleştirmek. Anlatım 3 hikâyeyi (Perde 1: ne oldu, Perde 2: nasıl önlerdik) düğümlere bağlı açıklama kutucuklarıyla oynatır. Serbest mod her olumsuz sonucu "neden + nasıl önlenirdi" kutucuğuyla anlatır ve Banker's koruması anahtarı sunar. Karşılaştır modu kalkar.

**Architecture:** Açıklama metinleri Python'da `src/explain.py` ile son adımdan üretilir ve `serialize()` ile JSON'a girer. Motor `guard` bayrağı taşıyan acquire'larda UNSAFE isteği reddeder ve reddi `refused` adım olarak kaydeder (event sourcing deterministik kalır). Hikâyeler iki senaryo dosyasıdır; Perde 1 `next` ile Perde 2'yi gösterir. Tarayıcıda yeni `callout.js`, balonu `RagView.anchor()` ile düğüme bağlar. `ui.js`'teki oynatma temposu, açıklamadaki `pause` bayrağına göre durur.

**Tech Stack:** Python 3.14, Flask 3.1, pytest; kütüphanesiz JavaScript/SVG/CSS; doğrulama için Chrome başsız modu.

**Spec:** `docs/superpowers/specs/2026-09-29-anlatim-kutucuklari-design.md`

---

## Dosya haritası

| Dosya | İş |
|---|---|
| `src/engine.py` (değişir) | `Step.refused`, acquire'da Banker's koruması |
| `src/explain.py` (yeni) | `explain_step(sim)`, `explain_error(message, action)` |
| `scenarios/hikaye{1,2,3}_{deadlock,onleme}.json` (yeni, 6) | Üç hikâye, ikişer perde |
| `scenarios/karsilastirma_*.json` (silinir) | Dersleri hikâyelere taşındı |
| `src/api.py` (değişir) | `explain`, `story`, timeline `refused`, `STORIES`, `story_list()`; `COMPARISONS`/`compare` silinir |
| `src/app.py` (değişir) | `/api/stories`, 400'de `explain`, varsayılan `hikaye1_deadlock.json`, `/api/compare` silinir |
| `src/static/canli/graph.js` (değişir) | `anchor(name)`, `onDraw` geri çağrısı |
| `src/static/canli/callout.js` (yeni) | Düğüme bağlı balon / büyük kart / ortalanmış perde kartı |
| `src/static/canli/api.js` (değişir) | `stories()`, hata cevabındaki `explain`, `compare` silinir |
| `src/static/canli/ui.js` (yeniden yazılır) | Hikâye oynatma, tempo, kutucuklar, şerit, koruma anahtarı |
| `src/static/canli/index.html`, `canli.css` (değişir) | Yeni üst çubuk, kutucuk katmanı, şerit; karşılaştırma ve anlatı paneli kalkar |
| `src/static/canli/compare.js` (silinir) | |
| `tests/test_guard.py`, `tests/test_explain.py`, `tests/test_stories.py` (yeni) | |
| `tests/test_canli_api.py`, `tests/test_canli_app.py` (değişir) | Karşılaştırma testleri yerine yenileri |
| `01-Notlar/Canlı Arayüz.md`, `README.md` (değişir) | Belgeler |

---

### Task 1: Banker's koruması (motor)

**Files:** Modify `src/engine.py` · Test `tests/test_guard.py`

- [ ] **Step 1: Failing test**

```python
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
```

- [ ] **Step 2:** `pytest tests/test_guard.py -q` → FAIL (`Step` has no `refused`).
- [ ] **Step 3: Implement** in `src/engine.py`:
  - add `refused: bool = False  # Banker's koruması isteği reddetti (durum değişmedi)` after `free_units` in `Step`
  - `refused = False` next to `applied = []` in `_apply`
  - replace the acquire branch with:

```python
            elif kind == "acquire":
                # Banker's: isteği gerçekleştirmeden ÖNCE değerlendir.
                decision = evaluate_acquire(process, resource, amount, self.process_list, self.resource_list)
                guarded = action.get("guard") or (from_scenario and self.data.get("banker_guard"))
                if guarded and decision is not None and decision.status == "UNSAFE":
                    # Koruma (avoidance): güvensiz istek verilmez, durum değişmez; red geçmişe yazılır.
                    # Koruma bilgisi eylemin içinde olduğu için yeniden oynatmada aynı sonuç çıkar.
                    refused = True
                    title = (f"{n}. Reddedildi: {process.name}, {ablative(resource.name)} {amount} birim istiyor "
                             f"(Banker's koruması)")
                else:
                    resource.acquire(process, amount)
                    title = f"{n}. {process.name}, {ablative(resource.name)} {amount} birim istiyor"
```

  - `Step(...)` call gets `refused=refused`.
- [ ] **Step 4:** `pytest -q` → all pass.
- [ ] **Step 5:** `git commit -m "Banker's koruması: güvensiz istek reddedilir ve geçmişe yazılır"`

### Task 2: Açıklama motoru

**Files:** Create `src/explain.py` · Test `tests/test_explain.py`

- [ ] **Step 1: Failing test**

```python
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
    assert any("P3" in line and "2 birim" in line for line in e["lines"])


def test_guvensiz_istek_durur_ve_korumayi_onerir():
    e = explain_step(_demo(4))
    assert e["kind"] == "unsafe" and e["target"] == "P2" and e["pause"] is True
    assert any("bitemez" in line for line in e["lines"])
    assert "Banker's korumasını aç" in e["hint"]


def test_deadlock_dongu_zincirini_yazar():
    e = explain_step(_demo(6))
    assert e["kind"] == "deadlock" and e["target"] == "P2" and e["pause"] is True
    assert "P1 → R2 → P2 → R1 → P1" in e["lines"][0]


def test_kurtarma_maliyeti_ve_kurbani():
    e = explain_step(_demo(7))
    assert e["kind"] == "recovery" and e["target"] == "P1" and e["pause"] is True
    assert any("Sonlandır: P1" in line and "maliyet 6" in line for line in e["lines"])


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


def test_olaydaki_pause_her_zaman_durdurur():
    sim = Simulation({"resources": [{"name": "R1"}],
                      "events": [{"action": "acquire", "process": "P1", "resource": "R1", "pause": True},
                                 {"action": "release", "process": "P1", "resource": "R1"}]})
    sim.step()
    assert explain_step(sim)["pause"] is True


@pytest.mark.parametrize("message, action, target, hint_part", [
    ("P1, elinde olandan (0) fazla R1 bırakamaz (istenen: 1).",
     {"action": "release", "process": "P1", "resource": "R1"}, "P1", "düz ok"),
    ("P2 şu an bir kaynağı bekliyor (WAITING); yeni acquire yapamaz.",
     {"action": "acquire", "process": "P2", "resource": "R1"}, "P2", "kurtarma"),
    ("Bilinmeyen kaynak: R9", {"action": "acquire", "process": "P1", "resource": "R9"}, "P1", None),
])
def test_gecersiz_islem_aciklamasi(message, action, target, hint_part):
    e = explain_error(message, action)
    assert e["kind"] == "error" and e["target"] == target and e["lines"] == [message]
    assert (e["hint"] is None) if hint_part is None else (hint_part in e["hint"])
```

- [ ] **Step 2:** `pytest tests/test_explain.py -q` → FAIL (no module).
- [ ] **Step 3: Implement** `src/explain.py`:

```python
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
```

  Not: `finish` dalı; son olay bilgi adımıysa (ör. son `release`) başlığı korunur, türü `finish` olur.
- [ ] **Step 4:** `pytest -q` → all pass. Metinler testlerle uyuşmuyorsa testteki beklentiyi değil, metni düzelt (spec'teki anlamı koruyarak).
- [ ] **Step 5:** `git commit -m "Açıklama motoru: her adım için neden ve nasıl önlenirdi"`

### Task 3: Üç hikâye (6 senaryo)

**Files:** Create `scenarios/hikaye1_deadlock.json`, `hikaye1_onleme.json`, `hikaye2_deadlock.json`, `hikaye2_onleme.json`, `hikaye3_deadlock.json`, `hikaye3_onleme.json` · Test `tests/test_stories.py`

- [ ] **Step 1: Failing test**

```python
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
```

- [ ] **Step 2:** `pytest tests/test_stories.py -q` → FAIL (files missing).
- [ ] **Step 3: Write the 6 files.** Olay listeleri (spec bölüm 3):

`hikaye1_deadlock.json`: R1, R2 tek birim; events: P1←R1, P2←R2, P1→R2, P2→R1 (note: döngü), recover (note: eşit maliyet, geri alma önce), P2 bırakır R1, R2; P1 R1'i yeniden ister; P1 bırakır R1, R2. Alanlar: `story: "Ters sıra"`, `part: 1`, `part_title: "Ne oldu?"`, `next: "hikaye1_onleme.json"`, `lesson`.

`hikaye1_onleme.json`: aynı kaynaklar; `karsilastirma_ayni_sira.json` olayları + notlar; `part: 2`, `part_title: "Nasıl önlerdik? Kaynak sıralaması"`.

`hikaye2_deadlock.json`: `final_demo.json`'ın kopyası + hikâye alanları (`story: "Banker's uyarısı"`).

`hikaye2_onleme.json`: `final_demo.json` kaynakları ve processleri, `banker_guard: true`; events: P1←R1, P1←R3, P3→R3×2 (bekler), P2→R2 (reddedilir), P1←R2, P1 bırakır R1, R2, R3 (P3 R3×2'yi alır), P2←R2, P2←R1, P2 bırakır R1, R2, P3 bırakır R3×2.

`hikaye3_deadlock.json`: R1, R2, R3 tek birim; processes P1, P2 (öncelik 3), P3 (öncelik 1); events: P1←R1, P2←R2, P3←R3, P1→R2, P2→R3, P3→R1, recover, sonra zinciri çözen bırakma/istek adımları.

`hikaye3_onleme.json`: R1 iki birim; events: P1←R1, P4←R1, P2←R2, P3←R3, P1→R2, P2→R3, P3→R1 (`pause: true`, note: döngü var deadlock yok), P4 bırakır R1 (P3 alır), sonra zinciri çözen bırakmalar.

Kesin kuyruk (bırakma) sıralarını motorla çalıştırarak sabitle: her dosyayı `python -c` ile adım adım oynat, her adımda başlık + risk + bekleyenleri yazdır; hata veren ya da WAITING bırakan adımı düzelt.
- [ ] **Step 4:** `pytest -q` → all pass.
- [ ] **Step 5:** `git commit -m "Anlatım hikâyeleri: üç hikâye, ikişer perde"`

### Task 4: API ve Flask

**Files:** Modify `src/api.py`, `src/app.py`, `tests/test_canli_api.py`, `tests/test_canli_app.py` · Delete `scenarios/karsilastirma_ayni_sira.json`, `scenarios/karsilastirma_tek_ornek.json`

- [ ] **Step 1: Tests.** `tests/test_canli_api.py`: iki karşılaştırma testini sil, `compare`/`COMPARISONS` import'unu kaldır, ekle:

```python
def test_aciklama_ve_hikaye_bilgisi():
    s = _demo(6)
    assert s["explain"]["kind"] == "deadlock" and s["story"] is None
    sim = Simulation.from_file(f"{SCEN}/hikaye1_deadlock.json")
    s = serialize(sim, "hikaye1_deadlock.json")
    assert s["explain"] is None
    assert s["story"]["title"] == "Ters sıra" and s["story"]["part"] == 1
    assert s["story"]["next"] == "hikaye1_onleme.json"


def test_zaman_cizelgesinde_red():
    sim = Simulation.from_file(f"{SCEN}/final_demo.json")
    for _ in range(3):
        sim.step()
    sim.apply({"action": "acquire", "process": "P2", "resource": "R2", "guard": True})
    s = serialize(sim, "final_demo.json")
    assert s["timeline"][-1]["refused"] is True and s["last"]["refused"] is True


def test_hikaye_listesi():
    stories = story_list(SCEN)
    assert [s["title"] for s in stories] == ["Ters sıra", "Banker's uyarısı", "Üçlü zincir"]
    assert stories[0]["parts"] == ["hikaye1_deadlock.json", "hikaye1_onleme.json"]
```

  `test_baslangic_durumu`'ndaki timeline beklentisine `"refused": False` ekle. Import: `from src.api import serialize, story_list`.

  `tests/test_canli_app.py`: statik dosya listesinde `compare.js` → `callout.js`; `test_karsilastirma` yerine:

```python
def test_hikayeler_ve_karsilastirma_kalkti(client):
    stories = client.get("/api/stories").get_json()["stories"]
    assert stories[1]["parts"][0] == "hikaye2_deadlock.json"
    assert client.get("/api/compare/siralama").status_code == 404


def test_koruma_govdeden_gecer(client):
    for _ in range(3):
        client.post("/api/step")
    s = client.post("/api/action", json={"action": "acquire", "process": "P2", "resource": "R2",
                                         "guard": True}).get_json()
    assert s["last"]["refused"] is True and s["explain"]["kind"] == "refused"


def test_hata_cevabinda_aciklama(client):
    bad = client.post("/api/action", json={"action": "release", "process": "P1", "resource": "R1"})
    assert bad.status_code == 400
    assert bad.get_json()["explain"]["target"] == "P1" and "düz ok" in bad.get_json()["explain"]["hint"]


def test_varsayilan_senaryo_ilk_hikaye():
    assert create_app().test_client().get("/api/state").get_json()["scenario"] == "hikaye1_deadlock.json"
```

- [ ] **Step 2:** `pytest -q` → new tests FAIL.
- [ ] **Step 3: Implement.** `src/api.py`:
  - `COMPARISONS` ve `compare()` sil
  - `from src.explain import explain_step` ekle
  - `STORIES = ["hikaye1_deadlock.json", "hikaye2_deadlock.json", "hikaye3_deadlock.json"]` ekle
  - `_timeline` öğelerine `"refused": False` (başlangıç) / `"refused": s.refused` ekle
  - `last` sözlüğüne `"refused": s.refused` ekle
  - dönüşe `"explain": explain_step(sim)` ve `"story": _story(sim)` ekle

```python
def _story(sim):
    """Hikâye bilgisi (anlatım modu perde kartları için); hikâye olmayan senaryoda None."""
    d = sim.data
    if "story" not in d:
        return None
    return {"title": d["story"], "part": d.get("part"), "part_title": d.get("part_title"),
            "next": d.get("next"), "lesson": d.get("lesson"), "banker_guard": bool(d.get("banker_guard"))}


def story_list(scenario_dir) -> list:
    """Anlatımın döndürdüğü üç hikâye: başlık ve perde dosyaları."""
    stories = []
    for file in STORIES:
        with open(os.path.join(scenario_dir, file), encoding="utf-8") as f:
            data = json.load(f)
        stories.append({"file": file, "title": data["story"], "parts": [file, data["next"]]})
    return stories
```

  `src/app.py`:
  - import `story_list`, `serialize`, `explain_error`
  - `DEFAULT_SCENARIO = "hikaye1_deadlock.json"`
  - `/api/compare` sil
  - ekle `@app.get("/api/stories")` → `jsonify({"stories": story_list(SCENARIO_DIR)})`
  - `api(action, attempted=None)`; hata: `{"error": str(e), "explain": explain_error(str(e), attempted or {})}`
  - `api_action`:

```python
    @app.post("/api/action")
    def api_action():
        data = request.get_json(silent=True)

        def action():
            if not isinstance(data, dict):
                raise ValueError("Geçersiz istek gövdesi: JSON nesnesi bekleniyor.")
            amount = data.get("amount", 1)
            if not isinstance(amount, int) or isinstance(amount, bool):
                raise ValueError("Birim sayısı tam sayı olmalı.")
            state["sim"].apply(data)
        return api(action, data if isinstance(data, dict) else None)
```

  Modül docstring'indeki satırları güncelle. `git rm scenarios/karsilastirma_*.json`.
- [ ] **Step 4:** `pytest -q` → all pass.
- [ ] **Step 5:** `git commit -m "API: açıklama, hikâye bilgisi ve Banker's koruması; karşılaştırma kalktı"`

### Task 5: Tarayıcı: kutucuklar, hikâye oynatma, serbest mod

**Files:** Modify `graph.js`, `api.js`, `index.html`, `canli.css` · Rewrite `ui.js` · Create `callout.js` · Delete `compare.js`

- [ ] **Step 1: `graph.js`:** `draw()` sonuna `if (this.opts.onDraw) this.opts.onDraw();` ekle. `RagView`'a şu yöntemi ekle:

```js
    // Düğümün sahnedeki konumu (SVG'nin sol üst köşesine göre piksel): kutucuklar buna bağlanır.
    anchor(name) {
      const n = this.nodes.get(name);
      if (!n) return null;
      const r = this.svg.getBoundingClientRect();
      return {x: n.x * r.width / this.w, y: n.y * r.height / this.h,
              r: n.kind === "process" ? PROCESS_R : RES_W / 2};
    }
```

- [ ] **Step 2: `api.js`:**
  - `compare` sil, `stories: () => call("GET", "/api/stories")` ekle
  - Hata cevabında `data.explain` varsa uyarı baloncuğu gösterme; `const err = new Error(data.error); err.explain = data.explain; throw err;` (explain yoksa eskisi gibi toast)
- [ ] **Step 3: `callout.js`:** `DG.Callouts` sınıfı.
  - `show(explain, actions)` ve `clear()`
  - `position()`: düğüm yanına yerleştirir, sahne içine sıkıştırır, düğümle balon arasına SVG çizgi çeker
  - `explain.center` ise ortalanmış perde kartı çizer
  - Tür ikonları: info ℹ, wait ⏳, unsafe ⚠, deadlock ⛔, recovery 🛠, refused 🛡, finish ✓, error ✕, intro ▶
  - `pause` ya da eylem düğmesi varsa `big` sınıfı alır
- [ ] **Step 4: `index.html`:**
  - Karşılaştır düğmesi, `#compare`, senaryo `select` ve `#narration` kalkar
  - Üst çubukta `#story-label` ve `<label id="guard-wrap"><input type="checkbox" id="guard"> 🛡 Banker's koruması</label>` yer alır
  - `.stage` içine `<div id="callouts" class="callouts"></div>` eklenir
  - Alt çubukta `#strip` ve `#controls` yer alır
  - Script'ler: `api.js`, `graph.js`, `charts.js`, `callout.js`, `ui.js`
- [ ] **Step 5: `canli.css`:**
  - Anlatı ve karşılaştırma kuralları silinir
  - Yeni kurallar: `.callouts` (absolute, inset 0, pointer-events none), `.callout` (pointer-events auto, max-width 330px, sol kenarda tür rengi), `.callout.big` (max-width 400px, gölge), `.callout.center`, `.c-head`/`.c-line`/`.c-note`/`.c-hint`/`.c-actions`, `.callout-link`, `.k-*` renk token'ları (`--k`), `.strip`/`.strip-dot`/`.strip-label`/`.strip-caption`, `#guard-wrap`
  - `prefers-reduced-motion` kuralı zaten tüm animasyonları kapatıyor
- [ ] **Step 6: `ui.js` yeniden yaz.** Korunanlar: `openNodeMenu`, `openAddForm`, menü yardımcıları, sekmeler, tema.
  - **Durum:** `{mode, state, tab, playing, timer, stories, guard, dismissed, error}`
  - **`render()`:**
    - graf, nabız, doluluk/matris ve risk rozeti çizilir
    - `renderStoryLabel()`, `renderStrip()`, `renderControls()`, `showCallout()` çağrılır
    - anlatımda `playing` ise `schedule()` çağrılır
  - **`schedule()`:** Açıklama yoksa, `pause` ise ya da sıradaki olay yoksa bekler. Aksi halde 2500 ms sonra `step()` çalışır.
  - **`next()`:** Kartın "Devam ▶" düğmesidir, `playing = true` yapar.
    - sıradaki olay varsa `step()`
    - perde sonunda `load(story.next)`
    - hikâye sonunda `nextStory()`
  - **`nextStory()`:** Geçerli senaryoyu `parts` içinde arar, sıradaki hikâyenin ilk perdesini yükler. Bulamazsa ilk hikâyeyi yükler.
  - **Anlatımda `showCallout()`:**
    - **Geçmiş boş:** `center` giriş kartı çıkar. İçinde hikâye adı, perde ve açıklama, bir de `▶ Oynat` düğmesi (`next`) bulunur.
    - **`finish` + hikâye:** `center` perde kartı çıkar, `lesson` gösterilir.
      - Perde 1'de düğme "Perde 2: Nasıl önlerdik? ▶" olur.
      - Perde 2'de düğme "Sıradaki hikâye ▶" olur.
    - **`deadlock`:** Kartta her seçenek bir düğme olur (`option(i)`), önerilen `best` olarak işaretlenir. Bunlara ek olarak "Devam ▶ (önerilen kurtarma)" düğmesi `option(0)` çağırır.
    - **`pause`:** Kartta "Devam ▶" düğmesi bulunur.
    - **Diğer adımlar:** Küçük balon gösterilir.
  - **Serbest modda `showCallout()`:**
    - **Geçmiş boş:** İpucu balonu gösterilir.
    - **`dismissed === history_length`:** Kutucuk temizlenir.
    - **`deadlock`:** Kurtarma seçenekleri ve "Kapat" düğmesi gösterilir.
    - **`pause`:** "Tamam" düğmesi gösterilir.
    - **Diğer adımlar:** Küçük balon gösterilir.
    - **Hata:** `ui.error` balonu gösterilir.
  - **`act(body)`:** Koruma açıksa acquire gövdesine `guard: true` eklenir.
  - **`refresh()`:** Hata `explain` taşıyorsa `ui.error` olarak saklanır ve gösterilir.
  - **Kontroller:**
    - Anlatım: ⟲ Baştan · ◀ Geri · ▶ Oynat/⏸ Duraklat · İleri ▶ · ⏭ Sıradaki hikâye
    - Serbest: + Process · + Kaynak · 🛠 Otomatik kurtar · ◀ Geri al · Boş sistem
  - **Şerit:** "Perde N" etiketi, her timeline adımı için tıklanabilir bir nokta (`goto`) ve kalan olaylar için boş noktalar bulunur. Yanında geçerli adımın başlığı yazar.
  - **Koruma anahtarı:** Yalnızca serbest modda görünür. Değeri localStorage'da `dg-guard` anahtarıyla saklanır (try/catch içinde).
  - **Klavye:**
    - Boşluk: kart bekliyorsa `next()`, değilse Oynat/Duraklat
    - →: İleri
    - ←: Geri
    - Esc: menüyü kapatır
  - **Adres kısayolları:** `#serbest`, `,acik`, `,matris`
- [ ] **Step 7:** `git rm src/static/canli/compare.js`. `pytest -q` → all pass.
- [ ] **Step 8:** `git commit -m "Canlı arayüz: kutucuklar, hikâye oynatma ve Banker's koruması anahtarı"`

### Task 6: Tarayıcıda doğrulama

- [ ] Flask sunucusunu yeniden başlat (eski süreç eski kodu çalıştırıyor).
- [ ] Her durum için API'yi `curl` ile ilgili adıma getir, sonra `Google Chrome --headless --force-prefers-reduced-motion --window-size=1440,900 --screenshot` ile görüntü al ve incele:
  - hikâye 1 giriş kartı
  - hikâye 1 deadlock kartı
  - kurtarma kartı
  - Perde 1 sonu kartı
  - hikâye 2 UNSAFE kartı
  - hikâye 2 Perde 2 red kartı
  - hikâye 3 Perde 2 döngü-var-deadlock-yok kartı
  - serbest mod hata balonu
  - açık tema
- [ ] Taşan, çakışan ya da okunmayan kutucukları düzelt ve tekrar görüntü al. Oynatma temposu, düğme tıklamaları ve sürükle-bırak başsız modda test edilemediği için kullanıcıya elle deneme listesi olarak bildir.

### Task 7: Belgeler

- [ ] `01-Notlar/Canlı Arayüz.md`: Kararlar tablosuna 2026-09-29 güncellemesi eklenir (iki mod, hikâyeler, kutucuklar, koruma). Mimari bölümüne `explain.py` ve `callout.js` girer. "Sunumda nasıl kullanılır?" 3 hikâyeye göre yeniden yazılır. Test sayısı güncellenir.
- [ ] `README.md`: canlı arayüz bölümündeki modlar, Karşılaştır ve adres kısayolları güncellenir.
- [ ] `pytest -q` → all pass. `git commit -m "Canlı arayüz: kutucuklar ve hikâyeler belgeleri"`
