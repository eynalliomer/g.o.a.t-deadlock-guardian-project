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

  // Metindeki P1, R2 gibi adlar grafikteki renkleriyle "çip" olur: göz okumadan grafikle eşleştirir.
  // Yalnızca textContent kullanılır (HTML'e metin sızmaz).
  const TOKEN = /(\b[PR]\d+\b|→)/;
  function rich(tag, cls, text, parent, colors) {
    const e = node(tag, cls, undefined, parent);
    for (const part of text.split(TOKEN)) {
      if (!part) continue;
      if (part === "→") { node("span", "c-arrow", "→", e); continue; }
      if (/^[PR]\d+$/.test(part)) {
        const chip = node("span", "chip " + (part[0] === "P" ? "proc" : "res"), part, e);
        if (colors && colors[part]) chip.style.setProperty("--chip", colors[part]);
        continue;
      }
      e.append(part);
    }
    return e;
  }

  class Callouts {
    constructor(layer, rag) {
      this.layer = layer;
      this.rag = rag;
      this.box = null;  // şu an gösterilen kutucuk
      this.target = null;  // bağlı olduğu düğümün adı
      this.docked = false;  // sol sütunda mı (graf sağa kaydırıldı mı)
    }

    clear() {
      if (this.box) this.box.remove();
      if (this.docked) this.rag.setInset(0);
      this.docked = false;
      this.box = null;
      this.target = null;
      this.rag.drawLink(null);
    }

    // explain: {kind, title, lines, hint, note, target, pause, center, kicker}
    // actions: [{label, onClick, primary, best}] · countdown: otomatik ilerlemeye kalan süre (ms), 0 = yok
    show(explain, actions = [], countdown = 0) {
      this.clear();
      const cls = ["callout", "k-" + explain.kind];
      if (explain.pause || actions.length) cls.push("big");
      if (explain.center) cls.push("center");
      const colors = this.rag.colors || {};
      const box = node("div", cls.join(" "), undefined, this.layer);
      const head = node("div", "c-head", undefined, box);
      node("span", "c-icon", ICONS[explain.kind] || "ℹ", head);
      rich("span", "c-title", explain.title, head, colors);
      if (explain.kicker) node("p", "c-kicker", explain.kicker, box);
      for (const line of explain.lines || []) rich("p", "c-line", line, box, colors);
      if (explain.note) rich("p", "c-note", explain.note, box, colors);
      if (explain.hint) rich("p", "c-hint", explain.hint, box, colors);
      if (actions.length) {
        const row = node("div", "c-actions", undefined, box);
        for (const a of actions) {
          const b = node("button", [a.primary ? "primary" : "", a.best ? "best" : ""].join(" ").trim(), a.label, row);
          b.addEventListener("click", a.onClick);
        }
      }
      if (countdown) {
        // Sıradaki adıma kalan süre: kutucuğun altında incelen çizgi.
        const bar = node("div", "c-timer", undefined, box);
        node("span", "", undefined, bar).style.animationDuration = countdown + "ms";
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
