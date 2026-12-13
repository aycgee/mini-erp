from fastapi.testclient import TestClient

from app.main import app
from app.routers import siparis

client = TestClient(app)


def setup_function():
    # Her testten önce sipariş listesini boşalt, testler birbirini etkilemesin
    siparis.siparisler.clear()


def test_siparis_olustur():
    cevap = client.post("/siparisler/", json={"musteri_id": 1, "urun_id": 2, "adet": 3})
    assert cevap.status_code == 201
    veri = cevap.json()
    assert veri["id"] == 1
    assert veri["musteri_id"] == 1
    assert veri["urun_id"] == 2
    assert veri["adet"] == 3
    assert veri["durum"] == "beklemede"
    assert "tarih" in veri


def test_gecersiz_adet_reddedilir():
    cevap = client.post("/siparisler/", json={"musteri_id": 1, "urun_id": 2, "adet": 0})
    assert cevap.status_code == 422


def test_siparisleri_listele():
    client.post("/siparisler/", json={"musteri_id": 1, "urun_id": 2, "adet": 3})
    cevap = client.get("/siparisler/")
    assert cevap.status_code == 200
    assert len(cevap.json()) == 1


def test_siparis_getir():
    client.post("/siparisler/", json={"musteri_id": 1, "urun_id": 2, "adet": 3})
    cevap = client.get("/siparisler/1")
    assert cevap.status_code == 200
    assert cevap.json()["id"] == 1


def test_olmayan_siparis_404():
    cevap = client.get("/siparisler/999")
    assert cevap.status_code == 404


def test_siparis_durum_guncelle():
    client.post("/siparisler/", json={"musteri_id": 1, "urun_id": 2, "adet": 3})
    cevap = client.put("/siparisler/1", json={"durum": "onaylandı"})
    assert cevap.status_code == 200
    assert cevap.json()["durum"] == "onaylandı"


def test_gecersiz_durum_reddedilir():
    client.post("/siparisler/", json={"musteri_id": 1, "urun_id": 2, "adet": 3})
    cevap = client.put("/siparisler/1", json={"durum": "kargoda"})
    assert cevap.status_code == 422


def test_olmayan_siparis_guncelle_404():
    cevap = client.put("/siparisler/999", json={"durum": "onaylandı"})
    assert cevap.status_code == 404


def test_siparis_iptal_et():
    client.post("/siparisler/", json={"musteri_id": 1, "urun_id": 2, "adet": 3})
    cevap = client.delete("/siparisler/1")
    assert cevap.status_code == 200
    assert cevap.json()["durum"] == "iptal"


def test_olmayan_siparis_iptal_404():
    cevap = client.delete("/siparisler/999")
    assert cevap.status_code == 404
