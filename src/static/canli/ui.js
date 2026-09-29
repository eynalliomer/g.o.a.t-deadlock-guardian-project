// Arayüzün beyni: Anlatım (üç hikâye, kutucuklar, oynatma temposu) ve Serbest mod (açıklamalı deneme).
// Her eylem sunucuya gider; sunucunun döndürdüğü yeni durum grafikleri ve kutucuğu yeniden çizer.
// Kutucuk metinleri sunucudan (src/explain.py) gelir; burada yalnızca ne zaman ve hangi düğmelerle gösterileceği seçilir.
(function () {
  const $ = id => document.getElementById(id);
  const STEP_MS = 4000;  // sıradan adımlar arasındaki bekleme (sunumda anlatmaya zaman kalsın)
  const ui = {mode: "anlatim", state: null, tab: "fill", playing: false, timer: null, stories: [],
              guard: false, dismissed: -1, error: null};

  let callouts = null;
  const rag = new DG.RagView($("rag"), {
    interactive: true,
    onRequest: (process, resource) => {
      if (ui.mode !== "serbest") return DG.toast("Sürükle-bırak serbest modda çalışır.");
      act({action: "acquire", process, resource, amount: 1});
    },
    onNodeClick: (kind, data, event) => openNodeMenu(kind, data, event),
    onDraw: () => callouts && callouts.position(),
  });
  callouts = new DG.Callouts($("callouts"), rag);

  // --- durum güncelleme ---
  async function refresh(promise) {
    clearTimeout(ui.timer);
    try {
      ui.state = await promise;
    } catch (e) {
      if (e.explain) { ui.error = e.explain; showCallout(); }  // geçersiz işlem: durum değişmedi, nedeni kutucukta
      return;
    }
    ui.error = null;
    ui.dismissed = -1;
    render();
  }
  function act(body) {
    if (ui.guard && body.action === "acquire") body = {...body, guard: true};  // Banker's koruması açık
    return refresh(DG.api.action(body));
  }

  function render() {
    const s = ui.state;
    rag.update(s);
    DG.charts.drawPulse($("pulse"), s.timeline, s.timeline.length - 1, n => { pause(); refresh(DG.api.goto(n)); });
    if (ui.tab === "fill") DG.charts.drawFill($("fill"), s);
    else DG.charts.drawMatrix($("matrix"), s);
    const badge = $("risk-badge");
    badge.textContent = "RİSK: " + s.risk.level;
    badge.className = "risk-badge lv-" + s.risk.level;
    renderStoryLabel();
    renderStrip();
    renderControls();
    showCallout();
    schedule();
  }

  // --- hikâyeler: her birinin iki perdesi var (Perde 1 dosyası "next" ile Perde 2'yi gösterir) ---
  const storyIndex = () => ui.stories.findIndex(st => st.parts.includes(ui.state.scenario));
  function renderStoryLabel() {
    const s = ui.state, box = $("story-label");
    box.replaceChildren();
    if (!s.story) { box.textContent = ui.mode === "serbest" ? "Serbest deneme" : s.scenario; return; }
    const b = document.createElement("b");
    b.textContent = s.story.title;
    box.append(`Hikâye ${storyIndex() + 1}/${ui.stories.length} · `, b, ` · Perde ${s.story.part}: ${s.story.part_title}`);
  }
  function loadStory(i) {
    const n = ui.stories.length;
    return refresh(DG.api.load(ui.stories[((i % n) + n) % n].file));
  }
  const nextStory = () => loadStory(storyIndex() + 1);  // hikâye dışı senaryoda (-1) ilk hikâye açılır

  // --- oynatma temposu: sıradan adımlar kendiliğinden geçer, "pause" diyen açıklamada kart "Devam ▶"ı bekler ---
  function waitingForCard() {
    const s = ui.state;
    return !s.last || !s.next_event || !!(s.explain && s.explain.pause);
  }
  function schedule() {
    clearTimeout(ui.timer);
    if (ui.mode !== "anlatim" || !ui.playing || waitingForCard()) return;
    ui.timer = setTimeout(() => refresh(DG.api.step()), STEP_MS);
  }
  // "Devam ▶": sıradaki olay; perde bitince sıradaki perde, hikâye bitince sıradaki hikâye.
  function next() {
    ui.playing = true;
    const s = ui.state;
    if (s.next_event) return refresh(DG.api.step());
    if (s.story && s.story.next) return refresh(DG.api.load(s.story.next));
    return nextStory();
  }
  function play() {
    if (waitingForCard()) return next();
    ui.playing = true;
    refresh(DG.api.step());
  }
  function pause() {
    ui.playing = false;
    clearTimeout(ui.timer);
    if (ui.state) renderControls();
  }
  const recover = i => { ui.playing = ui.mode === "anlatim"; refresh(DG.api.option(i)); };

  // --- kutucuklar ---
  function showCallout() {
    if (ui.error) return callouts.show(ui.error);
    if (ui.mode === "anlatim") showNarration(ui.state);
    else showFree(ui.state);
  }

  function showNarration(s) {
    const e = s.explain;
    const where = s.story ? `Hikâye ${storyIndex() + 1}/${ui.stories.length} · Perde ${s.story.part}: ${s.story.part_title}` : null;
    if (!s.last) {
      return callouts.show({kind: "intro", center: true, title: s.story ? s.story.title : s.scenario, kicker: where,
                            lines: [s.description]}, [{label: "▶ Oynat", primary: true, onClick: next}]);
    }
    if (!s.next_event && s.story && e.kind === "finish") {
      const last = !s.story.next;
      return callouts.show({kind: "finish", center: true, title: last ? "Hikâye bitti" : "Perde 1 bitti",
                            kicker: where, lines: [s.story.lesson]},
                           [{label: last ? "Sıradaki hikâye ▶" : "Perde 2: Nasıl önlerdik? ▶", primary: true, onClick: next}]);
    }
    if (e.kind === "deadlock" && s.options.length) {
      const [best, ...rest] = s.options;
      return callouts.show(e, [
        {label: `Devam ▶ ${best.label} · ${best.cost}`, primary: true, onClick: () => recover(0)},
        ...rest.slice(0, 3).map(o => ({label: `${o.label} · ${o.cost}`, onClick: () => recover(o.index)})),
      ]);
    }
    if (e.pause) return callouts.show(e, [{label: "Devam ▶", primary: true, onClick: next}]);
    callouts.show(e, [], ui.playing && s.next_event ? STEP_MS : 0);
  }

  function showFree(s) {
    const e = s.explain;
    if (!e) {
      return callouts.show({kind: "intro", title: "Serbest mod", lines: [
        "Process'i kaynağa sürükle ya da düğüme tıkla.",
        "Bir şey ters giderse nedeni burada."]});
    }
    if (ui.dismissed === s.history_length) return callouts.clear();
    const close = () => { ui.dismissed = s.history_length; callouts.clear(); };
    if (e.kind === "deadlock" && s.options.length) {
      return callouts.show(e, [
        ...s.options.slice(0, 4).map(o => ({label: `${o.label} · ${o.cost}` + (o.index === 0 ? " ★" : ""),
                                             best: o.index === 0, onClick: () => recover(o.index)})),
        {label: "Kapat", onClick: close},
      ]);
    }
    if (e.pause) return callouts.show(e, [{label: "Tamam", onClick: close}]);
    callouts.show(e);
  }

  // --- hikâye şeridi: her adım bir nokta (tıkla: o adıma dön), kalan olaylar boş nokta ---
  function renderStrip() {
    const s = ui.state, box = $("strip");
    box.replaceChildren();
    const label = document.createElement("span");
    label.className = "strip-label";
    label.textContent = s.story ? `Perde ${s.story.part}` : "Adımlar";
    box.append(label);
    for (const t of s.timeline) {
      const b = document.createElement("button");
      b.className = `strip-dot lv-${t.level}` + (t.step === s.history_length ? " current" : "");
      b.textContent = t.refused ? "🛡" : t.recovery ? "◆" : t.deadlock ? "!" : "";
      b.title = `${t.title} · ${t.level} (tıkla: bu adıma dön)`;
      b.addEventListener("click", () => { pause(); refresh(DG.api.goto(t.step)); });
      box.append(b);
    }
    if (ui.mode === "anlatim") {
      for (let i = s.cursor; i < s.total_events; i++) {
        const d = document.createElement("span");
        d.className = "strip-dot future";
        box.append(d);
      }
    }
    const caption = document.createElement("div");
    caption.className = "strip-caption";
    caption.textContent = (s.last ? s.last.title : "Başlangıç") +
      (ui.mode === "anlatim" && s.next_event ? ` · Sıradaki: ${s.next_event.text}` : "");
    box.append(caption);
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
      button("⟲ Baştan", () => { pause(); refresh(DG.api.reset()); });
      button("◀ Geri", () => { pause(); refresh(DG.api.undo()); }, {disabled: s.history_length === 0});
      button(ui.playing ? "⏸ Duraklat" : "▶ Oynat", () => (ui.playing ? pause() : play()), {primary: true});
      button("İleri ▶", () => { pause(); refresh(DG.api.step()); }, {disabled: !s.next_event});
      button("⏭ Sıradaki hikâye", () => { pause(); nextStory(); });
    } else {
      button("+ Process", () => openAddForm("process"));
      button("+ Kaynak", () => openAddForm("resource"));
      button("🛠 Otomatik kurtar", () => act({action: "recover"}), {disabled: !s.deadlocked.length});
      button("◀ Geri al", () => refresh(DG.api.undo()), {disabled: s.history_length === 0});
      button("Boş sistem", () => refresh(DG.api.empty()));
    }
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


  // --- modlar, sekmeler, tema, Banker's koruması, klavye ---
  function setMode(mode) {
    ui.mode = mode;
    pause();
    closeMenu();
    ui.error = null;
    document.querySelectorAll(".mode").forEach(b => b.classList.toggle("active", b.dataset.mode === mode));
    $("guard-wrap").classList.toggle("hidden", mode !== "serbest");
    if (ui.state) render();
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
    if (ui.state) render();
  });

  // Açıkken serbest moddaki her istek "guard: true" ile gider: Banker's güvensiz isteği reddeder (avoidance).
  function setGuard(on) {
    ui.guard = on;
    $("guard").checked = on;
    try { localStorage.setItem("dg-guard", on ? "1" : "0"); } catch (e) { /* yalnızca tercih: saklanamazsa sorun değil */ }
  }
  $("guard").addEventListener("change", e => setGuard(e.target.checked));

  document.addEventListener("keydown", e => {
    if (e.target.closest("input, select")) return;
    if (e.key === "Escape") return closeMenu();
    if (e.key === "ArrowLeft") { pause(); return refresh(DG.api.undo()); }
    if (ui.mode !== "anlatim") return;
    if (e.key === "ArrowRight") { pause(); refresh(DG.api.step()); }
    if (e.key === " " && !e.target.closest("button")) {  // odaktaki düğmede boşluk zaten o düğmeye tıklar
      e.preventDefault();
      if (waitingForCard()) next();
      else if (ui.playing) pause();
      else play();
    }
  });

  // --- başlangıç: adresin #kısmı modu, temayı ve sekmeyi seçebilir (ör. #serbest, #anlatim,acik, #anlatim,koyu, #serbest,matris) ---
  async function init() {
    const hash = location.hash.slice(1).split(",");
    let theme = "dark", guard = false;
    try {
      theme = localStorage.getItem("dg-theme") || "dark";
      guard = localStorage.getItem("dg-guard") === "1";
    } catch (e) { /* varsayılanlar */ }
    if (hash.includes("acik")) theme = "light";
    if (hash.includes("koyu")) theme = "dark";
    setTheme(theme);
    setGuard(guard || hash.includes("koruma"));
    try {
      const [stories, state] = await Promise.all([DG.api.stories(), DG.api.state()]);
      ui.stories = stories.stories;
      ui.state = state;
    } catch (e) {
      return;
    }
    setMode(hash.includes("serbest") ? "serbest" : "anlatim");
    if (hash.includes("matris")) document.querySelector('.tab[data-tab="matrix"]').click();
  }
  init();
})();
