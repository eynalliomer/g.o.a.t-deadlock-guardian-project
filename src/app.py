"""Web arayüzü (MVC'deki Controller).

Çalıştırma:  python -m src.app   →  http://127.0.0.1:5050
(5000 değil: macOS'te AirPlay alıcısı 5000 portunu kullanıyor.)

  /           canlı arayüz (src/static/canli/): tarayıcı /api/... adreslerinden JSON alır
  /pano       eski dashboard (JavaScript'siz yedek): form → POST → yönlendir → GET
  /api/...    JSON API: her POST yeni durumu döndürür, hata olursa 400 + {"error": ..., "explain": ...}

İki arayüz aynı motoru (state["sim"]) paylaşır.
"""
import os

from flask import Flask, jsonify, redirect, request

from src.api import serialize, story_list
from src.dashboard_view import PREFIX, render_dashboard
from src.engine import Simulation
from src.explain import explain_error

SCENARIO_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scenarios")
DEFAULT_SCENARIO = "hikaye1_deadlock.json"
EMPTY = {"description": "Boş sistem: process ve kaynakları kendin ekle.", "resources": [], "events": []}
ERRORS = (ValueError, KeyError, IndexError, TypeError)


def list_scenarios() -> list:
    return sorted(f for f in os.listdir(SCENARIO_DIR) if f.endswith(".json"))


def create_app(scenario: str = DEFAULT_SCENARIO) -> Flask:
    app = Flask(__name__)
    # Tek kullanıcılı yerel demo: durum sunucunun belleğinde tutulur.
    state = {"scenario": scenario, "sim": Simulation.from_file(os.path.join(SCENARIO_DIR, scenario)), "error": None}

    def load_scenario(name):
        if name not in list_scenarios():  # yalnızca scenarios/ klasöründeki dosyalar
            raise ValueError(f"Senaryo bulunamadı: {name}")
        state["sim"] = Simulation.from_file(os.path.join(SCENARIO_DIR, name))
        state["scenario"] = name

    def reset():
        state["sim"] = Simulation(state["sim"].data)

    # ---------- canlı arayüz + JSON API ----------

    @app.get("/")
    def live():
        return app.send_static_file("canli/index.html")

    def api(action, attempted=None):
        """Eylemi uygular ve yeni durumu döner; hata olursa durum değişmeden 400 + açıklama kutucuğu."""
        try:
            action()
        except ERRORS as e:
            return jsonify({"error": str(e), "explain": explain_error(str(e), attempted or {})}), 400
        return jsonify(serialize(state["sim"], state["scenario"]))

    def body() -> dict:
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise ValueError("Geçersiz istek gövdesi: JSON nesnesi bekleniyor.")
        return data

    @app.get("/api/state")
    def api_state():
        return api(lambda: None)

    @app.get("/api/scenarios")
    def api_scenarios():
        return jsonify(list_scenarios())

    @app.post("/api/load")
    def api_load():
        return api(lambda: load_scenario(body().get("scenario", "")))

    @app.post("/api/empty")
    def api_empty():
        def action():
            state["sim"] = Simulation(dict(EMPTY))
            state["scenario"] = "(boş sistem)"
        return api(action)

    @app.post("/api/step")
    def api_step():
        return api(lambda: state["sim"].step())

    @app.post("/api/undo")
    def api_undo():
        return api(lambda: state["sim"].undo())

    @app.post("/api/reset")
    def api_reset():
        return api(reset)

    @app.post("/api/goto/<int:n>")
    def api_goto(n):
        return api(lambda: state["sim"].goto(n))

    @app.post("/api/option/<int:index>")
    def api_option(index):
        return api(lambda: state["sim"].apply_option(index))

    @app.post("/api/action")
    def api_action():
        data = request.get_json(silent=True)

        def action():
            if not isinstance(data, dict):
                raise ValueError("Geçersiz istek gövdesi: JSON nesnesi bekleniyor.")
            amount = data.get("amount", 1)
            if not isinstance(amount, int) or isinstance(amount, bool):
                raise ValueError("Birim sayısı tam sayı olmalı.")
            state["sim"].apply(data)  # "guard": true varsa Banker's koruması motorda uygulanır
        return api(action, data if isinstance(data, dict) else None)

    @app.get("/api/stories")
    def api_stories():
        return jsonify({"stories": story_list(SCENARIO_DIR)})

    # ---------- eski dashboard (/pano) ----------

    def run(action):
        """Eylemi uygular; hata olursa durumu bozmadan mesajı bir sonraki sayfada gösterir."""
        try:
            action()
        except ERRORS as e:
            state["error"] = str(e)
        return redirect(PREFIX)

    @app.get(PREFIX)
    def dashboard():
        error, state["error"] = state["error"], None  # hata mesajı yalnızca bir kez gösterilir
        return render_dashboard(state["sim"], state["scenario"], list_scenarios(), error)

    @app.post(f"{PREFIX}/load")
    def load():
        return run(lambda: load_scenario(request.form.get("scenario", "")))

    @app.post(f"{PREFIX}/step")
    def step():
        return run(lambda: state["sim"].step())

    @app.post(f"{PREFIX}/undo")
    def undo():
        return run(lambda: state["sim"].undo())

    @app.post(f"{PREFIX}/reset")
    def reset_route():
        return run(reset)

    @app.post(f"{PREFIX}/option/<int:index>")
    def option(index):
        return run(lambda: state["sim"].apply_option(index))

    @app.post(f"{PREFIX}/action")
    def manual_action():
        def action():
            sim = state["sim"]
            process, resource = request.form["process"], request.form["resource"]
            if process not in sim.processes or resource not in sim.resources:
                raise ValueError("Geçersiz process ya da kaynak.")
            amount = int(request.form.get("amount", 1))
            if amount < 1:
                raise ValueError("Birim sayısı en az 1 olmalı.")
            sim.apply({"action": request.form["action"], "process": process, "resource": resource,
                       "amount": amount})
        return run(action)

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5050, debug=False)
