// Karşılaştırma sahnesi: iki senaryoyu yan yana, ortak kontrolle adım adım oynatır.
(function () {
  window.DG = window.DG || {};
  const $ = id => document.getElementById(id);
  const cmp = {data: null, i: 0, timer: null, views: null};

  const lastIndex = () => Math.max(cmp.data.left.frames.length, cmp.data.right.frames.length) - 1;

  async function open(name) {
    if (!cmp.views) cmp.views = {left: new DG.RagView($("cmp-left")), right: new DG.RagView($("cmp-right"))};
    stop();
    try {
      cmp.data = await DG.api.compare(name || (cmp.data ? cmp.data.name : "siralama"));
    } catch (e) {
      return;
    }
    cmp.i = 0;
    document.querySelectorAll(".cmp-pick").forEach(b => b.classList.toggle("active", b.dataset.name === cmp.data.name));
    $("cmp-title").textContent = cmp.data.title;
    for (const side of ["left", "right"]) {
      $(`cmp-${side}-label`).textContent = cmp.data[side].label;
      $(`cmp-${side}-caption`).textContent = cmp.data[side].caption;
    }
    show();
  }

  function show() {
    for (const side of ["left", "right"]) {
      const frames = cmp.data[side].frames;
      const f = frames[Math.min(cmp.i, frames.length - 1)];  // kısa taraf son durumunda bekler
      cmp.views[side].update(f);
      const status = $(`cmp-${side}-status`);
      status.className = "cmp-status lv-" + f.risk.level;
      status.textContent = `${f.last ? f.last.title : "Başlangıç"} · RİSK: ${f.risk.level}` +
        (f.deadlocked.length ? ` · deadlock: ${f.deadlocked.join(", ")}` : "");
    }
    $("cmp-step").textContent = `Adım ${cmp.i} / ${lastIndex()}`;
    $("cmp-play").textContent = cmp.timer ? "⏸ Duraklat" : "▶ Oynat";
  }

  function next() { if (cmp.i < lastIndex()) { cmp.i++; show(); } else stop(); }
  function prev() { if (cmp.i > 0) { cmp.i--; show(); } }
  function stop() {
    if (cmp.timer) { clearInterval(cmp.timer); cmp.timer = null; }
    if (cmp.data) show();
  }
  function play() {
    if (cmp.timer) return stop();
    if (cmp.i >= lastIndex()) cmp.i = 0;
    cmp.timer = setInterval(next, 1800);
    show();
  }

  $("cmp-next").addEventListener("click", () => { stop(); next(); });
  $("cmp-prev").addEventListener("click", () => { stop(); prev(); });
  $("cmp-reset").addEventListener("click", () => { stop(); cmp.i = 0; show(); });
  $("cmp-play").addEventListener("click", play);
  document.querySelectorAll(".cmp-pick").forEach(b => b.addEventListener("click", () => open(b.dataset.name)));

  DG.compare = {open, stop, next, prev};
})();
