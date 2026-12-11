import pytest
from fastapi.testclient import TestClient

from app import database
from app.main import app

client = TestClient(app)

ORNEK_MUSTERI = {
    "ad": "Ayşe Yılmaz",
    "telefon": "05551234567",
    "eposta": "ayse@mail.com",
    "adres": "Adana",
}

DIGER_MUSTERI = {
    "ad": "Ali Demir",
    "telefon": "05559876543",
    "eposta": "ali@mail.com",
}


@pytest.fixture(autouse=True)
def gecici_veritabani(tmp_path, monkeypatch):
    # Her test boş ve geçici bir veritabanı kullanır, gerçek veriye dokunmaz
    monkeypatch.setattr(database, "DB_YOLU", tmp_path / "test.db")
    database.tablolari_olustur()


def test_musteri_ekle():
    cevap = client.post("/musteriler/", json=ORNEK_MUSTERI)
    assert cevap.status_code == 201
    assert cevap.json()["id"] == 1
    assert cevap.json()["ad"] == "Ayşe Yılmaz"
    assert cevap.json()["adres"] == "Adana"


def test_musterileri_listele():
    client.post("/musteriler/", json=ORNEK_MUSTERI)
    cevap = client.get("/musteriler/")
    assert cevap.status_code == 200
    assert len(cevap.json()) == 1


def test_tek_musteri_getir():
    client.post("/musteriler/", json=ORNEK_MUSTERI)
    cevap = client.get("/musteriler/1")
    assert cevap.status_code == 200
    assert cevap.json()["eposta"] == "ayse@mail.com"


def test_olmayan_id_getirilirse_404():
    cevap = client.get("/musteriler/99")
    assert cevap.status_code == 404


def test_musteri_guncelle():
    client.post("/musteriler/", json=ORNEK_MUSTERI)
    yeni = {**ORNEK_MUSTERI, "ad": "Ayşe Kaya"}
    cevap = client.put("/musteriler/1", json=yeni)
    assert cevap.status_code == 200
    assert cevap.json()["id"] == 1
    assert cevap.json()["ad"] == "Ayşe Kaya"
    # Güncelleme veritabanına gerçekten yazılmış olmalı
    assert client.get("/musteriler/1").json()["ad"] == "Ayşe Kaya"


def test_olmayan_musteri_guncellenirse_404():
    cevap = client.put("/musteriler/99", json=ORNEK_MUSTERI)
    assert cevap.status_code == 404


def test_guncellemede_baska_musterinin_epostasi_reddedilir():
    client.post("/musteriler/", json=ORNEK_MUSTERI)
    client.post("/musteriler/", json=DIGER_MUSTERI)
    yeni = {**DIGER_MUSTERI, "eposta": "ayse@mail.com"}
    cevap = client.put("/musteriler/2", json=yeni)
    assert cevap.status_code == 409


def test_musteri_sil():
    client.post("/musteriler/", json=ORNEK_MUSTERI)
    cevap = client.delete("/musteriler/1")
    assert cevap.status_code == 204
    assert client.get("/musteriler/1").status_code == 404


def test_olmayan_musteri_silinirse_404():
    cevap = client.delete("/musteriler/99")
    assert cevap.status_code == 404


def test_ayni_eposta_ile_ikinci_musteri_reddedilir():
    client.post("/musteriler/", json=ORNEK_MUSTERI)
    cevap = client.post("/musteriler/", json={**DIGER_MUSTERI, "eposta": "ayse@mail.com"})
    assert cevap.status_code == 409


def test_eposta_buyuk_kucuk_harf_farki_yok_sayilir():
    client.post("/musteriler/", json=ORNEK_MUSTERI)
    cevap = client.post("/musteriler/", json={**DIGER_MUSTERI, "eposta": "AYSE@mail.com"})
    assert cevap.status_code == 409


def test_bos_ad_reddedilir():
    cevap = client.post("/musteriler/", json={**ORNEK_MUSTERI, "ad": ""})
    assert cevap.status_code == 422


def test_silinen_id_tekrar_verilmez():
    client.post("/musteriler/", json=ORNEK_MUSTERI)
    client.delete("/musteriler/1")
    cevap = client.post("/musteriler/", json=DIGER_MUSTERI)
    assert cevap.json()["id"] == 2


def test_adres_bos_birakilabilir():
    cevap = client.post("/musteriler/", json=DIGER_MUSTERI)
    assert cevap.status_code == 201
    assert cevap.json()["adres"] == ""