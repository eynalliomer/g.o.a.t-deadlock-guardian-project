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
    $("risk-badge").classList.toggle("hidden", mode === "karsilastir");  // karşılaştırmada iki ayrı risk var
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

  // --- başlangıç: adresin #kısmı modu, temayı ve sekmeyi seçebilir (ör. #serbest, #karsilastir,acik, #anlatim,matris) ---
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
    if (hash.includes("matris")) document.querySelector('.tab[data-tab="matrix"]').click();
  }
  init();
})();
