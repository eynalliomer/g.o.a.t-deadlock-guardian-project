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
