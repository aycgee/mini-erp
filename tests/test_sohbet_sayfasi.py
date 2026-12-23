from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_sohbet_sayfasi_acilir():
    cevap = client.get("/sohbet")

    assert cevap.status_code == 200
    assert "text/html" in cevap.headers["content-type"]
    assert 'id="soru"' in cevap.text
    assert "Gönder" in cevap.text
    assert 'id="cevap"' in cevap.text


def test_menude_chatbot_baglantisi_var():
    cevap = client.get("/arayuz/")

    assert cevap.status_code == 200
    assert 'href="/sohbet"' in cevap.text
