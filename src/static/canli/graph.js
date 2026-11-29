// Canlı Resource Allocation Graph: kuvvet yerleşimi, akan oklar, çakışma bölgesi, sürükle-bırak.
(function () {
  window.DG = window.DG || {};
  const NS = "http://www.w3.org/2000/svg";
  const PROCESS_R = 30, RES_W = 84, RES_H = 58, MIN_GAP = 110;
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
      this.opts = options;  // {interactive, onRequest(process, resource), onNodeClick(kind, data, event), onDraw()}
      this.uid = ++uid;
      this.nodes = new Map();  // ad → {name, kind, x, y, vx, vy, data, g}
      this.edges = [];
      this.edgeKeys = new Set();
      this.state = null;
      this.inset = 0;  // soldan kutucuğa ayrılan genişlik
      this.alpha = 1;  // "sıcaklık": 1'de düğümler hızlı yerleşir, 0'a yaklaşınca durulur
      this.drag = null;
      this.colors = {};

      const defs = el("defs", {}, svg);
      for (const kind of ["normal", "red", "warn"]) {
        // userSpaceOnUse: ok başı çizgi kalınlığıyla büyümesin (kalın döngü oklarında dev üçgenler olmasın)
        const m = el("marker", {id: `arrow-${kind}-${this.uid}`, viewBox: "0 0 10 10", refX: 9, refY: 5,
                                markerWidth: 13, markerHeight: 13, markerUnits: "userSpaceOnUse",
                                orient: "auto-start-reverse"}, defs);
        el("path", {d: "M0,0 L10,5 L0,10 z", class: "m-" + kind}, m);
      }
      this.layers = {};
      for (const name of ["hulls", "link", "edges", "nodes", "drag"]) this.layers[name] = el("g", {}, svg);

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
      if (kind === "process") el("text", {class: "tag", "text-anchor": "middle", y: -PROCESS_R - 10}, g);  // üstte: oklar kaynaklardan alttan gelir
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
        if (!this.edgeKeys.has(e.key)) cls.push("new");  // yeni ok: yumuşakça belirir
        e.path = el("path", {class: cls.join(" "), "marker-end": `url(#arrow-${tone}-${this.uid})`}, layer);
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
          const d2 = dx * dx + dy * dy || 0.01, d = Math.sqrt(d2), f = 16000 / d2 * a;
          dx /= d; dy /= d;
          p.vx -= dx * f; p.vy -= dy * f; q.vx += dx * f; q.vy += dy * f;
        }
      }
      for (const e of this.edges) {
        const s = this.nodes.get(e.from), t = this.nodes.get(e.to);
        if (!s || !t) continue;
        const dx = t.x - s.x, dy = t.y - s.y, d = Math.hypot(dx, dy) || 1, f = (d - 210) * 0.02 * a;
        s.vx += dx / d * f; s.vy += dy / d * f; t.vx -= dx / d * f; t.vy -= dy / d * f;
      }
      for (const n of nodes) {
        const held = this.drag && this.drag.name === n.name && this.drag.moved && !this.drag.linking;
        if (held) { n.vx = n.vy = 0; continue; }  // elle taşınan kaynak imleci izler
        n.vx += (this.inset + (this.w - this.inset) / 2 - n.x) * 0.003 * a;
        n.vy += (this.h / 2 - n.y) * 0.003 * a;
        n.vy += (n.kind === "process" ? -0.6 : 0.6) * a;  // processler üstte, kaynaklar altta
        n.vx *= 0.82; n.vy *= 0.82;
        n.x += n.vx; n.y += n.vy;
        this.clamp(n);
      }
      this.separate(nodes);
      this.alpha *= 0.985;
    }

    // Çarpışma: iki düğüm MIN_GAP'ten fazla yaklaşamaz. Sıcaklıktan bağımsız ve sınırlardan sonra uygulanır:
    // bağlantısız düğümler ya da sahne kenarına itilen düğümler üst üste binmesin.
    separate(nodes) {
      for (let i = 0; i < nodes.length; i++) {
        for (let j = i + 1; j < nodes.length; j++) {
          const p = nodes[i], q = nodes[j];
          let dx = q.x - p.x, dy = q.y - p.y, d = Math.hypot(dx, dy);
          if (d >= MIN_GAP) continue;
          if (d < 0.01) { dx = 1; dy = 0.5; d = Math.hypot(dx, dy); }  // tam çakışma: sabit bir yöne ayır
          const push = (MIN_GAP - d) / 2;
          p.x -= dx / d * push; p.y -= dy / d * push; q.x += dx / d * push; q.y += dy / d * push;
        }
      }
      for (const n of nodes) this.clamp(n);
    }

    clamp(n) {
      n.x = Math.max(this.inset + 50, Math.min(this.w - 50, n.x));
      n.y = Math.max(50, Math.min(this.h - 70, n.y));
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
      if (this.opts.onDraw) this.opts.onDraw();  // düğüme bağlı kutucuklar düğümle birlikte kaysın
    }

    // Sahnenin solundan bu kadar pikseli kutucuğa bırak: graf kalan alanda yeniden yerleşir.
    setInset(px) {
      const r = this.svg.getBoundingClientRect();
      const inset = Math.min(px * this.w / Math.max(r.width, 1), this.w * 0.55);
      if (Math.abs(inset - this.inset) < 1) return;
      // Grafiği sınıra yığmak yerine orantılı olarak yeni alana taşı: yerleşim bozulmaz, yalnızca sıkışır/genişler.
      const scale = (this.w - inset) / Math.max(this.w - this.inset, 1);
      for (const n of this.nodes.values()) n.x = inset + (n.x - this.inset) * scale;
      this.inset = inset;
      this.alpha = Math.max(this.alpha, 0.6);
    }

    // Kutucukla düğüm arasındaki çizgi (piksel; null: gizle). Düğümlerin arkasında çizilir, üstlerinden geçmez.
    drawLink(x1, y1, x2, y2) {
      const layer = this.layers.link;
      layer.replaceChildren();
      if (x1 === null) return;
      const r = this.svg.getBoundingClientRect(), sx = this.w / Math.max(r.width, 1), sy = this.h / Math.max(r.height, 1);
      el("line", {x1: x1 * sx, y1: y1 * sy, x2: x2 * sx, y2: y2 * sy, class: "callout-link"}, layer);
    }

    // Düğümün sahnedeki konumu (SVG'nin sol üst köşesine göre piksel): kutucuklar buna bağlanır.
    anchor(name) {
      const n = this.nodes.get(name);
      if (!n) return null;
      const r = this.svg.getBoundingClientRect();
      return {x: n.x * r.width / this.w, y: n.y * r.height / this.h,
              r: n.kind === "process" ? PROCESS_R : RES_W / 2};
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
