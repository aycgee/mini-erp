from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_ana_sayfa_acilir():
    cevap = client.get("/arayuz/")

    assert cevap.status_code == 200
    assert "text/html" in cevap.headers["content-type"]
    assert "Mini ERP" in cevap.text
    assert "Ürünler" in cevap.text
