// Sunucuyla konuşma: her çağrı yeni durumu döner; hata olursa hatayı (varsa açıklamasıyla) fırlatır.
(function () {
  window.DG = window.DG || {};

  DG.toast = function (text, kind = "info") {
    const box = document.getElementById("toasts");
    const t = document.createElement("div");
    t.className = "toast " + kind;
    t.textContent = text;
    box.append(t);
    setTimeout(() => t.remove(), 4000);
  };

  async function call(method, url, body) {
    let res;
    try {
      res = await fetch(url, {
        method,
        headers: {"Content-Type": "application/json"},
        body: body === undefined ? undefined : JSON.stringify(body),
      });
    } catch (e) {
      DG.toast("Sunucuya ulaşılamıyor. python -m src.app çalışıyor mu?", "error");
      throw e;
    }
    const data = await res.json();
    if (!res.ok) {
      const err = new Error(data.error);
      err.explain = data.explain;  // geçersiz işlem: arayüz bunu düğümün yanında kutucukla gösterir
      if (!data.explain) DG.toast(data.error || "Beklenmeyen hata", "error");
      throw err;
    }
    return data;
  }

  DG.api = {
    state: () => call("GET", "/api/state"),
    scenarios: () => call("GET", "/api/scenarios"),
    load: name => call("POST", "/api/load", {scenario: name}),
    empty: () => call("POST", "/api/empty"),
    step: () => call("POST", "/api/step"),
    undo: () => call("POST", "/api/undo"),
    reset: () => call("POST", "/api/reset"),
    goto: n => call("POST", `/api/goto/${n}`),
    option: i => call("POST", `/api/option/${i}`),
    action: body => call("POST", "/api/action", body),
    stories: () => call("GET", "/api/stories"),
  };
})();
