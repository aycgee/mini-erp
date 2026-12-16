import pytest
from fastapi.testclient import TestClient

from app import database
from app.main import app

client = TestClient(app)

ORNEK_TEDARIKCI = {
    "ad": "ABC Kırtasiye",
    "telefon": "03221234567",
    "eposta": "satis@abc.com",
    "adres": "Adana",
}

DIGER_TEDARIKCI = {
    "ad": "XYZ Gıda",
    "telefon": "05559876543",
    "eposta": "info@xyz.com",
}


@pytest.fixture(autouse=True)
def gecici_veritabani(tmp_path, monkeypatch):
    # Her test boş ve geçici bir veritabanı kullanır, gerçek veriye dokunmaz
    monkeypatch.setattr(database, "DB_YOLU", tmp_path / "test.db")
    database.tablolari_olustur()


def test_tedarikci_ekle():
    cevap = client.post("/tedarikciler/", json=ORNEK_TEDARIKCI)
    assert cevap.status_code == 201
    assert cevap.json()["id"] == 1
    assert cevap.json()["ad"] == "ABC Kırtasiye"
    assert cevap.json()["adres"] == "Adana"


def test_tedarikcileri_listele():
    client.post("/tedarikciler/", json=ORNEK_TEDARIKCI)
    client.post("/tedarikciler/", json=DIGER_TEDARIKCI)
    cevap = client.get("/tedarikciler/")
    assert cevap.status_code == 200
    assert len(cevap.json()) == 2


def test_tek_tedarikci_getir():
    client.post("/tedarikciler/", json=ORNEK_TEDARIKCI)
    cevap = client.get("/tedarikciler/1")
    assert cevap.status_code == 200
    assert cevap.json()["eposta"] == "satis@abc.com"


def test_olmayan_tedarikci_getirilirse_404():
    cevap = client.get("/tedarikciler/99")
    assert cevap.status_code == 404


def test_tedarikci_guncelle():
    client.post("/tedarikciler/", json=ORNEK_TEDARIKCI)
    yeni = {**ORNEK_TEDARIKCI, "ad": "ABC Kırtasiye Ltd"}
    cevap = client.put("/tedarikciler/1", json=yeni)
    assert cevap.status_code == 200
    assert cevap.json()["id"] == 1
    # Güncelleme veritabanına gerçekten yazılmış olmalı
    assert client.get("/tedarikciler/1").json()["ad"] == "ABC Kırtasiye Ltd"


def test_olmayan_tedarikci_guncellenirse_404():
    cevap = client.put("/tedarikciler/99", json=ORNEK_TEDARIKCI)
    assert cevap.status_code == 404


def test_guncellemede_baska_tedarikcinin_epostasi_reddedilir():
    client.post("/tedarikciler/", json=ORNEK_TEDARIKCI)
    client.post("/tedarikciler/", json=DIGER_TEDARIKCI)
    yeni = {**DIGER_TEDARIKCI, "eposta": "satis@abc.com"}
    cevap = client.put("/tedarikciler/2", json=yeni)
    assert cevap.status_code == 409


def test_tedarikci_sil():
    client.post("/tedarikciler/", json=ORNEK_TEDARIKCI)
    cevap = client.delete("/tedarikciler/1")
    assert cevap.status_code == 204
    assert client.get("/tedarikciler/1").status_code == 404


def test_olmayan_tedarikci_silinirse_404():
    cevap = client.delete("/tedarikciler/99")
    assert cevap.status_code == 404


def test_ayni_eposta_ile_ikinci_tedarikci_reddedilir():
    client.post("/tedarikciler/", json=ORNEK_TEDARIKCI)
    cevap = client.post("/tedarikciler/", json={**DIGER_TEDARIKCI, "eposta": "SATIS@abc.com"})
    assert cevap.status_code == 409


def test_silinen_id_tekrar_verilmez():
    client.post("/tedarikciler/", json=ORNEK_TEDARIKCI)
    client.delete("/tedarikciler/1")
    cevap = client.post("/tedarikciler/", json=DIGER_TEDARIKCI)
    assert cevap.json()["id"] == 2


def test_bos_ad_reddedilir():
    cevap = client.post("/tedarikciler/", json={**ORNEK_TEDARIKCI, "ad": "   "})
    assert cevap.status_code == 422


def test_gecersiz_telefon_reddedilir():
    cevap = client.post("/tedarikciler/", json={**ORNEK_TEDARIKCI, "telefon": "0322-123"})
    assert cevap.status_code == 422


def test_gecersiz_eposta_reddedilir():
    cevap = client.post("/tedarikciler/", json={**ORNEK_TEDARIKCI, "eposta": "abc.com"})
    assert cevap.status_code == 422


def test_adres_bos_birakilabilir():
    cevap = client.post("/tedarikciler/", json=DIGER_TEDARIKCI)
    assert cevap.status_code == 201
    assert cevap.json()["adres"] == ""
