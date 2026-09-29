// Anlatım kutucukları: sunucunun açıklamasını (explain) grafikteki düğüme bağlı bir balon ya da kart olarak gösterir.
//   küçük balon: sıradan adım, bir sonraki adımda kaybolur
//   büyük kart: kritik an (pause) ya da düğmeli karar; "Devam ▶" beklenir
//   ikisi de sahnenin sol sütununda durur (graf sağa kayar, kutucuk grafiği örtmez) ve düğüme çizgiyle bağlanır
//   ortalanmış kart (center): hikâye girişi ve perde sonu
(function () {
  window.DG = window.DG || {};
  const ICONS = {info: "ℹ", wait: "⏳", unsafe: "⚠", deadlock: "⛔", recovery: "🛠", refused: "🛡",
                 finish: "✓", error: "✕", intro: "▶"};
  const PAD = 12, COLUMN = 400;  // sahne kenarı payı, sol kutucuk sütununun genişliği

  function node(tag, cls, text, parent) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined) e.textContent = text;
    if (parent) parent.append(e);
    return e;
  }

  class Callouts {
    constructor(layer, rag) {
      this.layer = layer;
      this.rag = rag;
      this.box = null;
      this.target = null;
    }

    clear() {
      if (this.box) this.box.remove();
      if (this.docked) this.rag.setInset(0);
      this.docked = false;
      this.box = null;
      this.target = null;
      this.rag.drawLink(null);
    }

    // explain: {kind, title, lines, hint, note, target, pause, center}; actions: [{label, onClick, primary, best}]
    show(explain, actions = []) {
      this.clear();
      const cls = ["callout", "k-" + explain.kind];
      if (explain.pause || actions.length) cls.push("big");
      if (explain.center) cls.push("center");
      const box = node("div", cls.join(" "), undefined, this.layer);
      const head = node("div", "c-head", undefined, box);
      node("span", "c-icon", ICONS[explain.kind] || "ℹ", head);
      node("span", "c-title", explain.title, head);
      if (explain.kicker) node("p", "c-kicker", explain.kicker, box);
      for (const line of explain.lines || []) node("p", "c-line", line, box);
      if (explain.note) node("p", "c-note", "🎙 " + explain.note, box);
      if (explain.hint) node("p", "c-hint", "💡 " + explain.hint, box);
      if (actions.length) {
        const row = node("div", "c-actions", undefined, box);
        for (const a of actions) {
          const b = node("button", [a.primary ? "primary" : "", a.best ? "best" : ""].join(" ").trim(), a.label, row);
          b.addEventListener("click", a.onClick);
        }
      }
      this.box = box;
      this.target = explain.center ? null : explain.target;
      this.docked = !explain.center;
      this.rag.setInset(this.docked ? COLUMN + 2 * PAD : 0);
      this.position();
    }

    // Kutucuğu sol sütunda düğümün hizasına koyar, sahneden taşırmaz ve düğüme ince bir çizgiyle bağlar.
    // RagView her karede çağırır: düğüm kaydıkça kutucuk ve çizgi de kayar.
    position() {
      if (!this.box) return;
      const W = this.layer.clientWidth, H = this.layer.clientHeight;
      const bw = this.box.offsetWidth, bh = this.box.offsetHeight;
      if (this.box.classList.contains("center")) {
        this.box.style.left = Math.max(PAD, (W - bw) / 2) + "px";
        this.box.style.top = Math.max(PAD, (H - bh) / 2) + "px";
        return this.rag.drawLink(null);
      }
      const a = this.target ? this.rag.anchor(this.target) : null;
      const x = PAD;
      let y = a ? a.y - bh / 2 : PAD;  // düğümün hizasında, sahneden taşmadan
      y = Math.max(PAD, Math.min(y, H - bh - PAD));
      this.box.style.left = x + "px";
      this.box.style.top = y + "px";
      if (!a) return this.rag.drawLink(null);
      // Çizgi, düğümün sol kenarından kutucuğun düğüme en yakın noktasına.
      this.rag.drawLink(a.x - a.r - 4, a.y, x + bw, Math.max(y + 14, Math.min(a.y, y + bh - 14)));
    }
  }

  DG.Callouts = Callouts;
})();
