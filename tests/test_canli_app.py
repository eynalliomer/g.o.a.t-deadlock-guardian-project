"""Canlı arayüzün Flask tarafı: sayfa, statik dosyalar ve JSON API."""
import pytest

from src.app import create_app


@pytest.fixture
def client():
    app = create_app("final_demo.json")
    app.config["TESTING"] = True
    return app.test_client()


def test_ana_sayfa_canli_arayuz(client):
    html = client.get("/").get_data(as_text=True)
    assert "/static/canli/ui.js" in html and 'id="rag"' in html


def test_statik_dosyalar_sunuluyor(client):
    for name in ["api.js", "graph.js", "charts.js", "compare.js", "ui.js", "canli.css"]:
        assert client.get(f"/static/canli/{name}").status_code == 200


def test_eski_dashboard_pano_adresinde(client):
    assert "Deadlock Guardian" in client.get("/pano").get_data(as_text=True)


def test_durum_ve_adim(client):
    assert client.get("/api/state").get_json()["cursor"] == 0
    s = client.post("/api/step").get_json()
    assert s["cursor"] == 1 and s["last"]["title"].startswith("1. P1")


def test_eylem_ve_hata(client):
    ok = client.post("/api/action", json={"action": "acquire", "process": "P2", "resource": "R2"})
    assert ok.status_code == 200 and ok.get_json()["processes"][1]["held"] == {"R2": 1}
    bad = client.post("/api/action", json={"action": "release", "process": "P1", "resource": "R1"})
    assert bad.status_code == 400 and "bırakamaz" in bad.get_json()["error"]
    assert client.get("/api/state").get_json()["history_length"] == 1


@pytest.mark.parametrize("body", [
    None,
    [],
    {"action": "acquire", "process": "P1", "resource": "R1", "amount": "2"},
    {"action": "acquire", "process": "P1", "resource": "R1", "amount": True},
])
def test_gecersiz_govde_400(client, body):
    assert client.post("/api/action", json=body).status_code == 400


def test_geri_al_sifirla_goto(client):
    for _ in range(3):
        client.post("/api/step")
    assert client.post("/api/undo").get_json()["cursor"] == 2
    assert client.post("/api/goto/1").get_json()["cursor"] == 1
    assert client.post("/api/goto/9").status_code == 400
    assert client.post("/api/reset").get_json()["cursor"] == 0


def test_kurtarma_secenegi(client):
    for _ in range(6):
        client.post("/api/step")
    s = client.post("/api/option/0").get_json()
    assert s["deadlocked"] == [] and s["last"]["applied"] == ["Sonlandır: P1"]
    assert client.post("/api/option/5").status_code == 400


def test_senaryo_yukleme_ve_bos_sistem(client):
    s = client.post("/api/load", json={"scenario": "hafta4_deadlock.json"}).get_json()
    assert s["scenario"] == "hafta4_deadlock.json"
    assert client.post("/api/load", json={"scenario": "../README.md"}).status_code == 400
    s = client.post("/api/empty").get_json()
    assert s["processes"] == [] and s["resources"] == []
    s = client.post("/api/action", json={"action": "add_resource", "name": "R1"}).get_json()
    assert s["resources"][0]["name"] == "R1"
    assert "final_demo.json" in client.get("/api/scenarios").get_json()


def test_hikayeler_ve_karsilastirma_kalkti(client):
    stories = client.get("/api/stories").get_json()["stories"]
    assert stories[1]["parts"][0] == "hikaye2_deadlock.json"
    assert client.get("/api/compare/siralama").status_code == 404


def test_koruma_govdeden_gecer(client):
    for _ in range(3):
        client.post("/api/step")
    s = client.post("/api/action", json={"action": "acquire", "process": "P2", "resource": "R2",
                                         "guard": True}).get_json()
    assert s["last"]["refused"] is True and s["explain"]["kind"] == "refused"


def test_hata_cevabinda_aciklama(client):
    bad = client.post("/api/action", json={"action": "release", "process": "P1", "resource": "R1"})
    assert bad.status_code == 400
    assert bad.get_json()["explain"]["target"] == "P1" and "düz ok" in bad.get_json()["explain"]["hint"]


def test_varsayilan_senaryo_ilk_hikaye():
    assert create_app().test_client().get("/api/state").get_json()["scenario"] == "hikaye1_deadlock.json"
