import pytest
from fastapi.testclient import TestClient

from app import database
from app.main import app
from app.routers import musteri

client = TestClient(app)


@pytest.fixture(autouse=True)
def gecici_ortam(tmp_path, monkeypatch):
    # Her testte geçici SQLite veritabanı kullanır ve müşteri listesini sıfırlar
    monkeypatch.setattr(database, "DB_YOLU", tmp_path / "test_arayuz.db")
    database.tablolari_olustur()
    musteri.sifirla()


def test_ana_sayfa_acilir():
    cevap = client.get("/arayuz/")

    assert cevap.status_code == 200
    assert "text/html" in cevap.headers["content-type"]
    assert "Mini ERP" in cevap.text
    assert "Ürünler" in cevap.text
    assert "Müşteriler" in cevap.text
    assert "Hazırlanıyor" in cevap.text


def test_urunler_sayfasi_listeler():
    client.post("/urunler/", json={"ad": "Defter", "fiyat": 25.0, "stok_adedi": 12})
    cevap = client.get("/arayuz/urunler")

    assert cevap.status_code == 200
    assert "text/html" in cevap.headers["content-type"]
    assert "Defter" in cevap.text
    assert "25.00" in cevap.text


def test_musteriler_sayfasi_listeler():
    client.post(
        "/musteriler/",
        json={
            "ad": "Zeynep Kaya",
            "telefon": "05551112233",
            "eposta": "zeynep@mail.com",
            "adres": "Hatay",
        },
    )
    cevap = client.get("/arayuz/musteriler")

    assert cevap.status_code == 200
    assert "text/html" in cevap.headers["content-type"]
    assert "Zeynep Kaya" in cevap.text
    assert "zeynep@mail.com" in cevap.text


def test_rapor_sayfasi_hesaplar():
    client.post("/urunler/", json={"ad": "Kalem", "fiyat": 10.0, "stok_adedi": 3})
    client.post("/urunler/", json={"ad": "Çanta", "fiyat": 100.0, "stok_adedi": 10})

    cevap = client.get("/arayuz/rapor")

    assert cevap.status_code == 200
    assert "text/html" in cevap.headers["content-type"]
    assert "1030.00" in cevap.text
    assert "Kalem" in cevap.text


def test_bos_rapor_sayfasi_acilir():
    cevap = client.get("/arayuz/rapor")

    assert cevap.status_code == 200
    assert "0.00" in cevap.text