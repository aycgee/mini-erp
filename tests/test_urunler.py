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

def test_cok_buyuk_sayi_reddedilir():
    cok = 10**20
    assert client.post("/urunler/", json={"ad": "Kalem", "fiyat": 5, "stok_adedi": cok}).status_code == 422
    client.post("/urunler/", json={"ad": "Silgi", "fiyat": 5, "stok_adedi": 1})
    assert client.post("/urunler/1/stok", json={"miktar": cok}).status_code == 422


def test_ayni_isimli_urun_eklenemez():
    client.post("/urunler/", json={"ad": "İğne", "fiyat": 5})
    assert client.post("/urunler/", json={"ad": " iğne ", "fiyat": 5}).status_code == 409


def test_guncellemede_baska_urunun_adi_alinamaz():
    client.post("/urunler/", json={"ad": "Kalem", "fiyat": 5})
    client.post("/urunler/", json={"ad": "Silgi", "fiyat": 5})
    assert client.put("/urunler/2", json={"ad": "KALEM", "fiyat": 5}).status_code == 409
    assert client.put("/urunler/2", json={"ad": "Silgi", "fiyat": 6}).status_code == 200


def test_stok_gecmisi_tutulur():
    client.post("/urunler/", json={"ad": "Kalem", "fiyat": 5, "stok_adedi": 10})
    client.post("/urunler/1/stok", json={"miktar": -3})
    client.put("/urunler/1", json={"ad": "Kalem", "fiyat": 6, "stok_adedi": 7})  # stok aynı, kayıt yok
    client.post(
        "/musteriler/",
        json={"ad": "Ayşe", "telefon": "05551234567", "eposta": "ayse@mail.com"},
    )
    client.post("/siparisler/", json={"musteri_id": 1, "urun_id": 1, "adet": 2})
    client.delete("/siparisler/1")
    gecmis = client.get("/urunler/1/hareketler").json()
    assert [k["degisim"] for k in gecmis] == [10, -3, -2, 2]
    assert gecmis[-1]["yeni_stok"] == 7


def test_olmayan_urunun_gecmisi_404():
    assert client.get("/urunler/99/hareketler").status_code == 404
