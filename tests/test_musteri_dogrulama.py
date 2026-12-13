import pytest
from fastapi.testclient import TestClient

from app import database
from app.main import app

client = TestClient(app)

GECERLI_MUSTERI = {
    "ad": "Ayşe Yılmaz",
    "telefon": "05551234567",
    "eposta": "ayse@mail.com",
}


@pytest.fixture(autouse=True)
def gecici_veritabani(tmp_path, monkeypatch):
    # Her test boş ve geçici bir veritabanı kullanır, gerçek veriye dokunmaz
    monkeypatch.setattr(database, "DB_YOLU", tmp_path / "test.db")
    database.tablolari_olustur()


def test_gecersiz_eposta_reddedilir():
    cevap = client.post("/musteriler/", json={**GECERLI_MUSTERI, "eposta": "bu-bir-eposta-degil"})
    assert cevap.status_code == 422
    # Reddedilen müşteri listeye eklenmemeli
    assert client.get("/musteriler/").json() == []


def test_alan_adsiz_eposta_reddedilir():
    cevap = client.post("/musteriler/", json={**GECERLI_MUSTERI, "eposta": "ayse@"})
    assert cevap.status_code == 422


def test_harfli_telefon_reddedilir():
    cevap = client.post("/musteriler/", json={**GECERLI_MUSTERI, "telefon": "abc"})
    assert cevap.status_code == 422


def test_kisa_telefon_reddedilir():
    cevap = client.post("/musteriler/", json={**GECERLI_MUSTERI, "telefon": "12345"})
    assert cevap.status_code == 422


def test_bosluklu_telefon_reddedilir():
    cevap = client.post("/musteriler/", json={**GECERLI_MUSTERI, "telefon": "0555 123 45 67"})
    assert cevap.status_code == 422


def test_guncellemede_gecersiz_eposta_reddedilir():
    client.post("/musteriler/", json=GECERLI_MUSTERI)
    cevap = client.put("/musteriler/1", json={**GECERLI_MUSTERI, "eposta": "gecersiz"})
    assert cevap.status_code == 422


def test_gecerli_10_haneli_telefon_kabul_edilir():
    cevap = client.post("/musteriler/", json={**GECERLI_MUSTERI, "telefon": "5551234567"})
    assert cevap.status_code == 201


def test_sadece_bosluktan_olusan_ad_reddedilir():
    cevap = client.post("/musteriler/", json={**GECERLI_MUSTERI, "ad": "   "})
    assert cevap.status_code == 422
    assert client.get("/musteriler/").json() == []


def test_ad_basindaki_ve_sonundaki_bosluklar_silinir():
    cevap = client.post("/musteriler/", json={**GECERLI_MUSTERI, "ad": "  Ayşe Yılmaz  "})
    assert cevap.status_code == 201
    assert cevap.json()["ad"] == "Ayşe Yılmaz"