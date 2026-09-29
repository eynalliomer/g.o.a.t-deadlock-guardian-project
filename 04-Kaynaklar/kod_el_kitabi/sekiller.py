"""Kod el kitabının şekilleri: hepsi gerçek motor (ya da git) çalıştırılarak üretilir, elle çizilmez.

Film şeritlerindeki her değer motorun kendi fonksiyonlarından gelir (find_cycle ve run_to_completion'ın
trace kancası, recovery_options): kod değişirse şekil de kendiliğinden değişir.
"""
import html
import subprocess
import sys
from pathlib import Path

from src.api import serialize
from src.bankers import check_request, compute_need, system_state
from src.detection import DeadlockReport, build_rag, find_cycle, run_to_completion
from src.engine import Simulation

KOK = Path(__file__).resolve().parents[2]
DEMO = KOK / "scenarios" / "final_demo.json"


def satir(kaynak: str, parca: str) -> int:
    """Kaynakta parçanın geçtiği ilk satırın numarası (şekillerde satır numarası elle yazılmasın)."""
    for i, s in enumerate((KOK / kaynak).read_text(encoding="utf-8").splitlines(), start=1):
        if parca in s:
            return i
    raise ValueError(f"{kaynak} içinde bulunamadı: {parca}")


def demo(adim: int) -> Simulation:
    sim = Simulation.from_file(str(DEMO))
    for _ in range(adim):
        sim.step()
    return sim


def e(s) -> str:
    return html.escape(str(s))


# ------------------------------------------------------------ küçük RAG çizimi

def rag_svg(state, renk=None, vurgu=None, w=250, h=150, baslik=None):
    """Sabit yerleşimli küçük RAG: processler üstte, kaynaklar altta.

    renk:  {düğüm: "beyaz" | "gri" | "siyah" | "kirmizi" | "yesil"} (dolgu), vurgu: {(kaynak_düğüm, hedef_düğüm)} kalın ok.
    """
    renk, vurgu = renk or {}, vurgu or set()
    procs = [p["name"] for p in state["processes"]]
    ress = [r["name"] for r in state["resources"]]
    pos = {}
    for i, n in enumerate(procs):
        pos[n] = (w * (i + 1) / (len(procs) + 1), 34)
    for i, n in enumerate(ress):
        pos[n] = (w * (i + 1) / (len(ress) + 1), h - 34)
    dead = set(state.get("deadlocked", []))
    out = [f'<svg class="mini-rag" viewBox="0 0 {w} {h}" width="{w}" height="{h}">',
           '<defs><marker id="u" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
           'orient="auto-start-reverse" markerUnits="userSpaceOnUse"><path d="M0,0L10,5L0,10z" fill="context-stroke"/>'
           '</marker></defs>']
    import math
    for ed in state["edges"]:
        (x1, y1), (x2, y2) = pos[ed["from"]], pos[ed["to"]]
        d = math.hypot(x2 - x1, y2 - y1) or 1
        r1 = 15 if ed["from"] in procs else 17
        r2 = 17 if ed["to"] in ress else 15
        ax, ay = x1 + (x2 - x1) / d * r1, y1 + (y2 - y1) / d * r1
        bx, by = x2 - (x2 - x1) / d * (r2 + 2), y2 - (y2 - y1) / d * (r2 + 2)
        # aynı çift arasında iki ok olabilir: hafif bük
        nx, ny = -(by - ay) / d, (bx - ax) / d
        bend = 10 if ed["kind"] == "request" else -10
        cx, cy = (ax + bx) / 2 + nx * bend, (ay + by) / 2 + ny * bend
        proc = ed["to"] if ed["kind"] == "assign" else ed["from"]
        cls = ["ok", ed["kind"]]
        if ed["cycle"] and proc in dead:
            cls.append("dongu")
        if (ed["from"], ed["to"]) in vurgu:
            cls.append("vurgu")
        out.append(f'<path class="{" ".join(cls)}" d="M{ax:.1f},{ay:.1f} Q{cx:.1f},{cy:.1f} {bx:.1f},{by:.1f}" '
                   f'marker-end="url(#u)"/>')
        if ed["amount"] > 1:
            out.append(f'<text class="okyazi" x="{cx:.1f}" y="{cy - 3:.1f}">×{ed["amount"]}</text>')
    for n in procs:
        x, y = pos[n]
        out.append(f'<circle class="dugum p {renk.get(n, "")}" cx="{x:.1f}" cy="{y:.1f}" r="14"/>'
                   f'<text class="ad {renk.get(n, "")}" x="{x:.1f}" y="{y + 4:.1f}">{e(n)}</text>')
    for r in state["resources"]:
        x, y = pos[r["name"]]
        out.append(f'<rect class="dugum r {renk.get(r["name"], "")}" x="{x - 17:.1f}" y="{y - 13:.1f}" width="34" '
                   f'height="26" rx="4"/><text class="ad {renk.get(r["name"], "")}" x="{x:.1f}" y="{y + 1:.1f}">'
                   f'{e(r["name"])}</text>')
        # birimler: dolu (tutulan) / boş nokta
        dolu = r["total"] - r["available"]
        for k in range(r["total"]):
            bx = x - (r["total"] - 1) * 4 + k * 8
            out.append(f'<circle class="birim{" dolu" if k < dolu else ""}" cx="{bx:.1f}" cy="{y + 8:.1f}" r="2.4"/>')
    out.append("</svg>")
    kap = f'<figcaption>{baslik}</figcaption>' if baslik else ""
    return f'<figure class="mini">{"".join(out)}{kap}</figure>'


# ------------------------------------------------------------ film şeritleri

DFS_KOD = {
    "gri": ("color[node] = GRAY", "Düğüm yola girer: <b>gri</b>."),
    "geri": ("if color[neighbor] == GRAY:", "Komşu zaten gri: yoldaki bir düğüme geri dönüldü."),
    "dongu": ("cycle = path[path.index(neighbor):]", "Yolun o düğümden sonrası döngüdür."),
    "siyah": ("color[node] = BLACK", "Düğümün bütün komşuları bitti: <b>siyah</b>, yoldan çıkar."),
}


def film_dfs() -> str:
    sim = demo(6)
    state = serialize(sim, "final_demo.json")
    graph = build_rag(sim.resource_list)
    olaylar = []
    cycle = find_cycle(graph, trace=lambda *ev: olaylar.append(ev))
    renk, kareler = {n: "beyaz" for n in graph}, []
    for i, (olay, dugum, yol) in enumerate(olaylar, start=1):
        if olay == "gri":
            renk[dugum] = "gri"
        elif olay == "siyah":
            renk[dugum] = "siyah"
        vurgu = {(yol[k], yol[k + 1]) for k in range(len(yol) - 1)}
        goster = dict(renk)
        if olay in ("geri", "dongu"):
            vurgu.add((yol[-1], dugum))
        if olay == "dongu":
            goster.update({n: "kirmizi" for n in yol})
            vurgu = {(yol[k], yol[(k + 1) % len(yol)]) for k in range(len(yol))}
        parca, aciklama = DFS_KOD[olay]
        no = satir("src/detection.py", parca)
        kareler.append(
            f'<div class="kare"><div class="kare-no">{i}</div>{rag_svg(state, goster, vurgu, 230, 140)}'
            f'<p class="kare-metin">{aciklama}</p>'
            f'<p class="kare-yol">yol (yığın): <code>{" → ".join(yol) if olay != "dongu" else ""}'
            f'{" → ".join(yol + [yol[0]]) if olay == "dongu" else ""}</code></p>'
            f'<p class="kare-kod">detection.py:{no} <code>{e(parca)}</code></p></div>')
    sonuc = DeadlockReport.format_cycle(cycle)
    return (f'<div class="film"><div class="film-baslik">Film şeridi · DFS döngü arama · final demo, 6. adım</div>'
            f'<div class="kareler">{"".join(kareler)}</div>'
            f'<p class="film-sonuc">Sonuç: <code>find_cycle</code> → <b>{e(sonuc)}</b>. '
            f'Beyaz: ziyaret edilmedi · gri: şu anki yolda · siyah: bitti · kalın ok: yoldaki kenar.</p></div>')


def _tablo(basliklar, satirlar, sinif="veri"):
    bas = "".join(f"<th>{h}</th>" for h in basliklar)
    govde = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in s) + "</tr>" for s in satirlar)
    return f'<table class="{sinif}"><thead><tr>{bas}</tr></thead><tbody>{govde}</tbody></table>'


def _v(d, kaynaklar):
    return " ".join(f"{d.get(r, 0)}" for r in kaynaklar)


def _bankers_senaryo(sim, process, kaynak):
    available, maximum, allocation = system_state(sim.process_list, sim.resource_list)
    karar = check_request(process, {kaynak: 1}, available, maximum, allocation)
    # İsteği vermiş gibi yapılan durum (check_request'in 3. adımıyla aynı hesap)
    work = {r: n - (1 if r == kaynak else 0) for r, n in available.items()}
    alloc = {p: dict(h) for p, h in allocation.items()}
    alloc.setdefault(process, {})[kaynak] = alloc.get(process, {}).get(kaynak, 0) + 1
    need = compute_need(maximum, alloc)
    olaylar = []
    run_to_completion(work, need, alloc, {p: False for p in maximum}, trace=lambda *ev: olaylar.append(ev))
    kaynaklar = list(available)
    tablo = _tablo(["Process", "Max", "Allocation", "Need"],
                   [[f"<b>{p}</b>", _v(maximum[p], kaynaklar), _v(alloc.get(p, {}), kaynaklar), _v(need[p], kaynaklar)]
                    for p in maximum])
    adimlar = []
    for i, (ad, w, talep) in enumerate(olaylar, start=1):
        sonra = {r: w[r] + alloc.get(ad, {}).get(r, 0) for r in w}
        adimlar.append([str(i), f"<b>{ad}</b>", f"{_v(talep, kaynaklar)} ≤ {_v(w, kaynaklar)}",
                        _v(sonra, kaynaklar)])
    bitemeyen = [p for p in maximum if p not in {o[0] for o in olaylar}]
    if bitemeyen:
        adimlar.append(["—", "<b>" + ", ".join(bitemeyen) + "</b>", "hiçbiri sığmıyor", "—"])
    sinif = "safe" if karar.status == "SAFE" else "unsafe"
    return (f'<div class="bk {sinif}"><div class="bk-baslik">{process} → {kaynak} isteği · '
            f'<span class="karar">{karar.status}</span></div>'
            f'<p class="kare-metin">Varsayım sonrası Work (boşta): <code>{_v(work, kaynaklar)}</code> '
            f'<span class="sutun">({" ".join(kaynaklar)})</span></p>{tablo}'
            + _tablo(["#", "Biten", "Need ≤ Work", "Yeni Work"], adimlar, "veri adimlar") + "</div>")


def film_bankers() -> str:
    sim = demo(3)
    no = satir("src/detection.py", "if all(amount <= work.get(r, 0)")
    return (f'<div class="film"><div class="film-baslik">Film şeridi · Banker\'s güvenlik kontrolü · final demo, '
            f'3. adımdan sonra iki farklı istek</div>'
            f'<div class="bk-ikili">{_bankers_senaryo(sim, "P1", "R2")}{_bankers_senaryo(sim, "P2", "R2")}</div>'
            f'<p class="film-sonuc">Her satır <code>run_to_completion</code>\'ın bir turudur (detection.py:{no}): '
            f'Need\'i Work\'e sığan process "bitmiş sayılır" ve tuttuklarını Work\'e ekler. Soldaki istekte herkes '
            f'sırayla bitiyor (SAFE); sağdakinde ilk turda bile kimse bitemiyor (UNSAFE). Sütun sırası: R1 R2 R3.</p>'
            f'</div>')


def film_maliyet() -> str:
    sim = demo(6)
    once = serialize(sim, "final_demo.json")
    secenekler = sim.analysis().options
    satirlar = []
    for i, o in enumerate(secenekler):
        p = o.process
        satirlar.append([("★ " if i == 0 else "") + e(o.label()), f"{p.priority}×10 = {p.priority * 10}",
                         f"−{o.freed_units}×2 = −{o.freed_units * 2}", f"+{p.victim_count}×5 = {p.victim_count * 5}",
                         f"<b>{o.cost}</b>"])
    sim.apply_option(0)
    sonra = serialize(sim, "final_demo.json")
    guvenli = " → ".join(sonra["safety"]["sequence"]) if sonra["safety"] and sonra["safety"]["safe"] else "—"
    return (f'<div class="film"><div class="film-baslik">Film şeridi · Kurtarma maliyeti · final demo, 6. adım</div>'
            f'<div class="yanyana">{rag_svg(once, w=230, h=140, baslik="Önce: P1 ve P2 deadlock")}'
            f'<div class="ok-buyuk">→</div>{rag_svg(sonra, w=230, h=140, baslik="Sonra: " + e(secenekler[0].label()))}'
            f'</div>' + _tablo(["Seçenek", "öncelik", "serbest birim", "kurban sayısı", "maliyet"], satirlar) +
            f'<p class="film-sonuc">En ucuz seçenek (★) uygulanır, tespit yeniden çalışır: deadlock kalmadı, '
            f'güvenli sıra <b>{e(guvenli)}</b>. Eşit maliyette geri alma sonlandırmadan önce gelir.</p></div>')


# ------------------------------------------------------------ git ve klasör

def _git(*args) -> str:
    return subprocess.run(["git", *args], cwd=KOK, capture_output=True, text=True, check=True).stdout


def git_zaman() -> str:
    commitler = [s.split("|", 2) for s in _git("log", "--reverse", "--format=%h|%ad|%s", "--date=short").splitlines()]
    etiketler = {}
    for s in _git("tag", "--format=%(refname:short) %(if)%(*objectname)%(then)%(*objectname:short)"
                         "%(else)%(objectname:short)%(end)").splitlines():
        ad, h = s.split()
        etiketler.setdefault(h, []).append(ad)
    kisa = lambda h: h[:7]
    etiketler = {kisa(h): v for h, v in etiketler.items()}
    # Haftalık çalışma = hafta-11 etiketine kadarki commit'ler; sonrası iki dalın işi (mesajından ayrılır,
    # çünkü dallar main'e ileri sarılarak birleştirildiği için geçmişte dal bilgisi kalmaz).
    haftalik = {h[:7] for h in _git("rev-list", "hafta-11").split()}
    satirlar = []
    for h, tarih, mesaj in commitler:
        if kisa(h) in haftalik:
            dal = "main"
        elif mesaj.startswith("Kod el kitabı"):
            dal = "kod-el-kitabi"
        else:
            dal = "canli-arayuz"
        etiket = "".join(f'<span class="tag">{e(t)}</span>' for t in etiketler.get(kisa(h), []))
        satirlar.append(f'<tr class="dal-{dal}"><td class="t">{tarih}</td><td><code>{h}</code></td>'
                        f'<td class="dal">{dal}</td><td>{e(mesaj.split(chr(10))[0])}{etiket}</td></tr>')
    ozet = (f'<p class="kare-metin">Toplam <b>{len(commitler)}</b> commit, <b>{sum(len(v) for v in etiketler.values())}'
            f'</b> etiket. Renkler: haftalık çalışma (main), canlı arayüz dalı, kod el kitabı dalı.</p>')
    return ozet + f'<table class="git-zaman"><tbody>{"".join(satirlar)}</tbody></table>'


KATMAN = {
    "cekirdek": ["process.py", "resource.py", "event_log.py", "turkish.py", "detection.py", "bankers.py",
                 "risk.py", "recovery.py"],
    "motor": ["engine.py", "explain.py"],
    "web": ["app.py", "api.py"],
    "eski": ["dashboard_view.py", "html_view.py", "graph_view.py", "run_scenario.py", "simulation.py",
             "state_table.py", "scenario_loader.py", "__init__.py"],
}


def _katman(ad):
    for k, dosyalar in KATMAN.items():
        if ad in dosyalar:
            return k
    return "tarayici" if ad.endswith((".js", ".css", ".html")) else "diger"


def _satir_sayisi(p: Path) -> int:
    return len(p.read_text(encoding="utf-8").splitlines())


def klasor_agaci() -> str:
    satirlar = []

    def ekle(derinlik, ad, sinif="", ek=""):
        satirlar.append(f'<tr class="{sinif}"><td style="padding-left:{derinlik * 14 + 4}px">{ad}</td>'
                        f'<td class="ek">{ek}</td></tr>')

    ekle(0, "<b>isletim-sistemleri-proje/</b>", "klasor", "depo kökü (aynı zamanda Obsidian kasası)")
    ekle(1, "<b>src/</b>", "klasor", "bütün kaynak kod")
    for p in sorted((KOK / "src").glob("*.py")):
        k = _katman(p.name)
        ekle(2, f'<span class="nokta k-{k}"></span>{p.name}', k, f"{_satir_sayisi(p)} satır")
    ekle(2, "<b>static/canli/</b>", "klasor", "tarayıcıda çalışan canlı arayüz")
    for p in sorted((KOK / "src/static/canli").iterdir()):
        ekle(3, f'<span class="nokta k-tarayici"></span>{p.name}', "tarayici", f"{_satir_sayisi(p)} satır")
    senaryolar = sorted((KOK / "scenarios").glob("*.json"))
    ekle(1, "<b>scenarios/</b>", "klasor", f"{len(senaryolar)} JSON senaryo: hafta*, final_demo, hikaye*")
    testler = sorted((KOK / "tests").glob("test_*.py"))
    ekle(1, "<b>tests/</b>", "klasor", f"{len(testler)} test dosyası (pytest)")
    ekle(1, "<b>docs/superpowers/</b>", "klasor", "tasarım belgeleri (specs) ve uygulama planları (plans)")
    ekle(1, "<b>00-Genel/ … 04-Kaynaklar/</b>", "klasor", "Obsidian notları, haftalık kayıtlar, raporlar, PDF'ler")
    ekle(1, "README.md · requirements.txt · .gitignore", "", "proje tanıtımı · bağımlılıklar · git'in yok saydıkları")
    lejant = "".join(f'<span class="lejant"><span class="nokta k-{k}"></span>{ad}</span>' for k, ad in [
        ("cekirdek", "çekirdek algoritmalar"), ("motor", "motor"), ("web", "web sunucusu"),
        ("tarayici", "tarayıcı"), ("eski", "yardımcı / eski")])
    return f'<div class="agac-lejant">{lejant}</div><table class="agac"><tbody>{"".join(satirlar)}</tbody></table>'


# ------------------------------------------------------------ isteğin yolculuğu ve testler

# (dosya, satırı bulmak için parça, katman, başlık, açıklama)
DURAKLAR = [
    ("src/static/canli/graph.js", "this.opts.onRequest && this.opts.onRequest(n.name, target.name)", "tarayici",
     "Sürükle-bırak algılanır",
     "Fare bir kaynağın üstünde bırakılınca <code>onUp</code> hangi process'in hangi kaynağa sürüklendiğini bulur."),
    ("src/static/canli/ui.js", "function act(body)", "tarayici", "Eylem hazırlanır",
     "<code>act</code> isteği <code>{action: \"acquire\", process: \"P2\", resource: \"R2\"}</code> gövdesine çevirir; "
     "Banker's koruması açıksa <code>guard: true</code> ekler."),
    ("src/static/canli/api.js", "async function call(method, url, body)", "tarayici", "Sunucuya gönderilir",
     "<code>fetch</code> ile <code>POST /api/action</code>; gövde JSON."),
    ("src/app.py", "def api_action():", "web", "Flask isteği alır",
     "Gövde doğrulanır (JSON nesnesi mi, birim tam sayı mı) ve motora iletilir."),
    ("src/engine.py", "def _apply(self, action: dict, from_scenario: bool) -> Step:", "motor", "Motor eylemi doğrular",
     "Bilinmeyen eylem, sonlandırılmış ya da bekleyen process, olmayan kaynak: durum değişmeden hata."),
    ("src/bankers.py", "def evaluate_acquire(process, resource, amount, processes, resources):", "cekirdek",
     "Banker's önceden bakar", "İstek verilirse güvenli sıra kalır mı? SAFE / UNSAFE / WAIT. Koruma açıksa UNSAFE reddedilir."),
    ("src/resource.py", "def acquire(self, process, amount: int = 1) -> bool:", "cekirdek", "Kaynak isteği karşılar",
     "Boşta varsa verilir (atama oku R → P), yoksa process kuyruğa girer (istek oku P → R)."),
    ("src/risk.py", "def assess_risk(processes, resources) -> RiskAssessment:", "cekirdek", "Risk yeniden hesaplanır",
     "Tespit (döngü + Work/Finish) ve Banker's sonucu dört seviyeye özetlenir; adım geçmişe yazılır."),
    ("src/explain.py", "def explain_step(sim):", "motor", "Kutucuk metni üretilir",
     "Son adıma bakıp tür, neden, ipucu ve bağlanacak düğüm seçilir."),
    ("src/api.py", "def serialize(sim, scenario) -> dict:", "web", "Durum JSON'a çevrilir",
     "Düğümler, oklar, döngüler, bekleme matrisi, risk seyri, kurtarma seçenekleri ve açıklama tek sözlükte."),
    ("src/static/canli/ui.js", "function render()", "tarayici", "Ekran yeniden çizilir",
     "Graf, risk nabzı, doluluk/matris, şerit, kontroller ve kutucuk yeni duruma göre güncellenir."),
]


def yolculuk() -> str:
    duraklar = []
    for kaynak, parca, katman, baslik, aciklama in DURAKLAR:
        duraklar.append(f'<div class="durak k-{katman}"><div><b>{baslik}</b> '
                        f'<span class="yer">{kaynak.replace("src/static/canli/", "")}:{satir(kaynak, parca)}</span>'
                        f'<br>{aciklama}</div></div>')
    return f'<div class="yolculuk">{"".join(duraklar)}</div>'


def _test_sayilari() -> dict:
    cikti = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "tests"], cwd=KOK,
                           capture_output=True, text=True).stdout
    sayilar = {}
    for s in cikti.splitlines():
        if "::" in s:
            dosya = s.split("::")[0].removeprefix("tests/")
            sayilar[dosya] = sayilar.get(dosya, 0) + 1
    return sayilar


TEST_ACIKLAMA = {
    "test_week2_simulation.py": "Process/Resource temelleri: iste, bekle, bırak, sahibi olmayan bırakamaz",
    "test_week3_event_log.py": "Olay günlüğü: kayıt sırası, WAITING olayı, günlüksüz kullanım",
    "test_week3_multi_instance.py": "Çok birimli kaynak, yetersiz istek, kuyruk hizmeti, fazla bırakma",
    "test_week3_scenario_loader.py": "JSON senaryo yükleme",
    "test_week4_rag.py": "RAG kurma ve DFS döngü arama (iki ve üç processli döngü)",
    "test_week4_detection.py": "Tespit algoritması (Work/Finish), döngü var ama deadlock yok",
    "test_week4_report.py": "Deadlock raporu ve döngü metni",
    "test_week5_graph_view.py": "Eski SVG graf çizimi: düğümler, oklar, döngü vurgusu",
    "test_week5_stepper.py": "Eski adım adım HTML önizlemesi",
    "test_week6_bankers.py": "Need, güvenlik algoritması, istek algoritması (SAFE / UNSAFE / WAIT, Max aşımı)",
    "test_week6_integration.py": "Banker's'ın senaryolarla birlikte çalışması, Max bildirmeyen eski senaryolar",
    "test_week7_risk.py": "Dört risk seviyesi, nedenleri, %20 eşiği",
    "test_week8_recovery.py": "Maliyet formülü, seçenek sırası, sonlandırma, geri alma, birer birer kurtarma",
    "test_week9_engine.py": "Motor: adım, elle eylem, kurtarma seçeneği, geri al",
    "test_week9_app.py": "Eski dashboard (/pano): düğmeler, formlar, hatalı eylem, senaryo güvenliği",
    "test_week10_system.py": "Sistem testleri: her senaryo baştan sona oynatılır",
    "test_week10_edge_cases.py": "Uç durumlar: her test gerçek bir hatayı ya da bilinçli bir davranışı sabitler",
    "test_week10_cli.py": "Komut satırı araçları için duman testleri",
    "test_week11_suffix.py": "Türkçe ayrılma eki (R3'ten, R6'dan)",
    "test_canli_engine.py": "Canlı arayüz için motor: düğüm ekleme, goto, kurtarmanın senaryo olayının yerine geçmesi",
    "test_canli_api.py": "JSON görünümü: gruplar, oklar, döngü işaretleri, matris, zaman çizelgesi, açıklama, hikâye",
    "test_canli_app.py": "Flask uç noktaları, 400 hataları ve açıklama kutusu, statik dosyalar",
    "test_guard.py": "Banker's koruması: red, durumun değişmemesi, yeniden oynatmada aynı sonuç",
    "test_explain.py": "Her kutucuk türünün metni, hedef düğümü ve durma bayrağı",
    "test_stories.py": "Üç hikâye: Perde 1'de deadlock + kurtarma, Perde 2'de deadlock yok",
    "test_kod_el_kitabi.py": "Bu kitabın açıklamaları kodla uyumlu mu; trace kancaları; şekiller",
}


def testler_tablosu() -> str:
    sayilar = _test_sayilari()
    sira = list(TEST_ACIKLAMA)  # haftalara göre, sonra canlı arayüz ve kitap
    satirlar = [[f"<code>{e(d)}</code>", str(n), TEST_ACIKLAMA.get(d, "")]
                for d, n in sorted(sayilar.items(), key=lambda x: sira.index(x[0]) if x[0] in sira else 99)]
    satirlar.append(["<b>Toplam</b>", f"<b>{sum(sayilar.values())}</b>", f"{len(sayilar)} dosya"])
    return _tablo(["Dosya", "Test", "Neyi doğruluyor?"], satirlar)


def ornek_deadlock() -> str:
    """Giriş bölümü için: Hikâye 1'in deadlock anı ve bir adım öncesi."""
    sim = Simulation.from_file(str(KOK / "scenarios" / "hikaye1_deadlock.json"))
    for _ in range(3):
        sim.step()
    once = serialize(sim, "hikaye1_deadlock.json")
    sim.step()
    sonra = serialize(sim, "hikaye1_deadlock.json")
    return (f'<div class="yanyana">{rag_svg(once, w=230, h=140, baslik="3. adım: P1 bekliyor (henüz sorun yok)")}'
            f'<div class="ok-buyuk">→</div>{rag_svg(sonra, w=230, h=140, baslik="4. adım: P2 de bekliyor, döngü kapandı")}'
            f'</div>')


# ------------------------------------------------------------ kitap ↔ kod

def _kod_satiri(kaynak: str, parca: str) -> str:
    no = satir(kaynak, parca)
    metin = (KOK / kaynak).read_text(encoding="utf-8").splitlines()[no - 1].strip()
    return f'{e(metin)}  <span class="sutun"># {kaynak.removeprefix("src/")}:{no}</span>'


def _eslesme(baslik_kitap, baslik_kod, satirlar) -> str:
    hucreler = [f'<div class="bas">{baslik_kitap}</div><div class="bas">{baslik_kod}</div>']
    for i, (kitap, kodlar) in enumerate(satirlar, start=1):
        kod = "\n".join(_kod_satiri(k, p) for k, p in kodlar)
        hucreler.append(f'<div class="kitap"><span class="n">{i}</span>{kitap}</div><div class="bizim">{kod}</div>')
    return f'<div class="eslesme">{"".join(hucreler)}</div>'


def kitap_kod_tespit() -> str:
    d = "src/detection.py"
    return _eslesme("Silberschatz 8.7.2 · tespit algoritması", "Bizim kod", [
        ("Work = Available. Allocation<sub>i</sub> ≠ 0 ise Finish[i] = false, değilse true.",
         [(d, "work = {r.name: r.available_instances for r in resources}"),
          (d, "finished = {name: not held for name, held in allocation.items()}")]),
        ("Finish[i] == false ve Request<sub>i</sub> ≤ Work olan bir i bul. Yoksa 4. adıma git.",
         [(d, "if finished[name]:"), (d, "if all(amount <= work.get(r, 0) for r, amount in demand")]),
        ("Work = Work + Allocation<sub>i</sub>; Finish[i] = true; 2. adıma dön.",
         [(d, "work[r] = work.get(r, 0) + amount"), (d, "finished[name] = True"), (d, "progress = True")]),
        ("Bir i için Finish[i] == false ise sistem deadlock'tadır ve P<sub>i</sub> deadlock'taki process'tir.",
         [(d, "stuck = [name for name, done in finished.items() if not done]"), (d, "return sorted(stuck)")]),
    ])


def kitap_kod_bankers() -> str:
    b, d = "src/bankers.py", "src/detection.py"
    guvenlik = _eslesme("Silberschatz 8.6.3.1 · güvenlik algoritması", "Bizim kod", [
        ("Need = Max − Allocation.", [(b, "p: {r: max_amount - allocation.get(p, {}).get(r, 0)")]),
        ("Work = Available; her i için Finish[i] = false.",
         [(b, "finished = {p: False for p in maximum}"), (b, "order, stuck = run_to_completion(available, need")]),
        ("Finish[i] == false ve Need<sub>i</sub> ≤ Work olan bir i bul; yoksa 4. adıma git.",
         [(d, "if all(amount <= work.get(r, 0) for r, amount in demand")]),
        ("Work = Work + Allocation<sub>i</sub>; Finish[i] = true; 2. adıma dön.",
         [(d, "work[r] = work.get(r, 0) + amount"), (d, "order.append(name)")]),
        ("Her i için Finish[i] == true ise sistem güvenli durumdadır.",
         [(b, "if stuck:"), (b, "return True, order")]),
    ])
    istek = _eslesme("Silberschatz 8.6.3.2 · kaynak isteği algoritması", "Bizim kod", [
        ("Request<sub>i</sub> ≤ Need<sub>i</sub> ise 2. adıma geç; değilse hata (Max aşıldı).",
         [(b, "if amount > need.get(r, 0):"), (b, "raise ValueError(")]),
        ("Request<sub>i</sub> ≤ Available ise 3. adıma geç; değilse P<sub>i</sub> beklemelidir.",
         [(b, "if any(amount > available.get(r, 0) for r, amount in request.items()):"),
          (b, 'return RequestDecision("WAIT", [])')]),
        ("İsteği vermiş gibi yap: Available −= Request; Allocation<sub>i</sub> += Request; "
         "Need<sub>i</sub> −= Request. Güvenliyse ver, değilse P<sub>i</sub> beklesin ve eski durum geri gelsin.",
         [(b, "new_available = {r: n - request.get(r, 0) for r, n in available.items()}"),
          (b, "held[r] = held.get(r, 0) + amount"), (b, "safe, sequence = is_safe(new_available, maximum, new_allocation)"),
          (b, 'return RequestDecision("SAFE" if safe else "UNSAFE", sequence)')]),
    ])
    return guvenlik + istek


# ------------------------------------------------------------ örnek JSON'lar

def _json_blok(metin: str) -> str:
    from pygments import highlight
    from pygments.formatters import HtmlFormatter
    from pygments.lexers import JsonLexer
    satirlar = highlight(metin, JsonLexer(), HtmlFormatter(nowrap=True)).rstrip("\n").split("\n")
    return '<div class="kod">' + "".join(
        f'<div class="sl"><span class="no">{i}</span><span class="sk">{s or " "}</span></div>'
        for i, s in enumerate(satirlar, start=1)) + "</div>"


def senaryo_json() -> str:
    """hikaye2_onleme.json'un başı, dosyadaki biçimiyle (ilk beş olay)."""
    satirlar = (KOK / "scenarios" / "hikaye2_onleme.json").read_text(encoding="utf-8").splitlines()
    son = [i for i, s in enumerate(satirlar) if s.strip().startswith('{"action"')][4]
    return _json_blok("\n".join(satirlar[:son + 1] + ["        …", "    ]", "}"]))


def _kisa_json(obj, girinti=0) -> str:
    """JSON; içinde yalnızca basit değer olan liste/sözlükler tek satırda (kitapta yer kaplamasın)."""
    import json
    duz = json.dumps(obj, ensure_ascii=False)
    if not isinstance(obj, (dict, list)) or len(duz) + girinti <= 96:
        return duz
    ic = " " * (girinti + 2)
    if isinstance(obj, dict):
        parcalar = [f"{ic}{json.dumps(k, ensure_ascii=False)}: {_kisa_json(v, girinti + 2)}" for k, v in obj.items()]
        return "{\n" + ",\n".join(parcalar) + "\n" + " " * girinti + "}"
    return "[\n" + ",\n".join(ic + _kisa_json(v, girinti + 2) for v in obj) + "\n" + " " * girinti + "]"


def ornek_json() -> str:
    """Hikâye 1, 4. adım (deadlock) için /api/state cevabı; uzun listeler kısaltılmış."""
    import json
    sim = Simulation.from_file(str(KOK / "scenarios" / "hikaye1_deadlock.json"))
    for _ in range(4):
        sim.step()
    s = serialize(sim, "hikaye1_deadlock.json")
    s["processes"] = s["processes"][:1]
    s["resources"] = s["resources"][:1]
    s["edges"] = s["edges"][:2]
    s["options"] = s["options"][:2]
    s["timeline"] = s["timeline"][-1:]
    s["risk"]["reasons"] = s["risk"]["reasons"][:1]
    for k in ("description", "story"):
        s.pop(k)
    return _json_blok(_kisa_json(s))
