from fastapi import HTTPException
from app.routers.urunler import stok_dus

import pytest
from fastapi.testclient import TestClient

from app import database
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def gecici_veritabani(tmp_path, monkeypatch):
    # Her test boş ve geçici bir veritabanı kullanır, gerçek veriye dokunmaz
    monkeypatch.setattr(database, "DB_YOLU", tmp_path / "test.db")
    database.tablolari_olustur()


def test_urun_ekle():
    cevap = client.post("/urunler/", json={"ad": "Kalem", "fiyat": 5, "stok_adedi": 10})
    assert cevap.status_code == 201
    assert cevap.json()["id"] == 1
    assert cevap.json()["ad"] == "Kalem"


def test_urunleri_listele():
    client.post("/urunler/", json={"ad": "Kalem", "fiyat": 5, "stok_adedi": 10})
    cevap = client.get("/urunler/")
    assert cevap.status_code == 200
    assert len(cevap.json()) == 1


def test_gecersiz_fiyat_reddedilir():
    cevap = client.post("/urunler/", json={"ad": "Kalem", "fiyat": 0, "stok_adedi": 10})
    assert cevap.status_code == 422


def test_tek_urun_getir():
    client.post("/urunler/", json={"ad": "Kalem", "fiyat": 5, "stok_adedi": 10})
    cevap = client.get("/urunler/1")
    assert cevap.status_code == 200
    assert cevap.json()["ad"] == "Kalem"


def test_olmayan_urun_404_doner():
    cevap = client.get("/urunler/999")
    assert cevap.status_code == 404


def test_urun_guncelle():
    client.post("/urunler/", json={"ad": "Kalem", "fiyat": 5, "stok_adedi": 10})
    cevap = client.put("/urunler/1", json={"ad": "Tükenmez Kalem", "fiyat": 8, "stok_adedi": 20})
    assert cevap.status_code == 200
    assert cevap.json()["id"] == 1
    assert cevap.json()["ad"] == "Tükenmez Kalem"
    assert client.get("/urunler/1").json()["stok_adedi"] == 20


def test_urun_sil():
    client.post("/urunler/", json={"ad": "Kalem", "fiyat": 5, "stok_adedi": 10})
    cevap = client.delete("/urunler/1")
    assert cevap.status_code == 204
    assert client.get("/urunler/1").status_code == 404


def test_silince_id_cakismaz():
    client.post("/urunler/", json={"ad": "A", "fiyat": 1, "stok_adedi": 1})
    client.post("/urunler/", json={"ad": "B", "fiyat": 1, "stok_adedi": 1})
    client.delete("/urunler/1")
    yeni = client.post("/urunler/", json={"ad": "C", "fiyat": 1, "stok_adedi": 1})
    assert yeni.json()["id"] == 3



def test_stok_dus():
    client.post("/urunler/", json={"ad": "Kalem", "fiyat": 5, "stok_adedi": 10})
    with database.baglanti() as conn:
        stok_dus(conn, 1, 3)
    assert client.get("/urunler/1").json()["stok_adedi"] == 7


def test_yetersiz_stok_reddedilir():
    client.post("/urunler/", json={"ad": "Kalem", "fiyat": 5, "stok_adedi": 10})
    with pytest.raises(HTTPException):
        with database.baglanti() as conn:
            stok_dus(conn, 1, 11)
    assert client.get("/urunler/1").json()["stok_adedi"] == 10



def test_stok_girisi_ve_cikisi():
    client.post("/urunler/", json={"ad": "Kalem", "fiyat": 5, "stok_adedi": 10})
    assert client.post("/urunler/1/stok", json={"miktar": 5}).json()["stok_adedi"] == 15
    assert client.post("/urunler/1/stok", json={"miktar": -3}).json()["stok_adedi"] == 12


def test_olmayan_urune_stok_girilemez():
    assert client.post("/urunler/999/stok", json={"miktar": 5}).status_code == 404


def test_dusuk_stok_listesi():
    client.post("/urunler/", json={"ad": "A", "fiyat": 1, "stok_adedi": 2})
    client.post("/urunler/", json={"ad": "B", "fiyat": 1, "stok_adedi": 50})
    cevap = client.get("/urunler/dusuk-stok")
    assert [u["ad"] for u in cevap.json()] == ["A"]


def test_bos_urun_adi_reddedilir():
    cevap = client.post("/urunler/", json={"ad": "   ", "fiyat": 5})
    assert cevap.status_code == 422