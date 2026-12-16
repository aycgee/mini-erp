import sqlite3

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


def _musteri_olustur(eposta: str = "ayse@mail.com") -> int:
    cevap = client.post(
        "/musteriler/",
        json={
            "ad": "Ayşe Yılmaz",
            "telefon": "05551234567",
            "eposta": eposta,
            "adres": "İstanbul",
        },
    )
    assert cevap.status_code == 201
    return cevap.json()["id"]


def _urun_olustur(stok_adedi: int = 10) -> int:
    cevap = client.post(
        "/urunler/",
        json={"ad": "Kalem", "fiyat": 5, "stok_adedi": stok_adedi},
    )
    assert cevap.status_code == 201
    return cevap.json()["id"]


def test_siparis_olustur_ve_stok_duser():
    musteri_id = _musteri_olustur()
    urun_id = _urun_olustur(stok_adedi=10)

    cevap = client.post(
        "/siparisler/",
        json={"musteri_id": musteri_id, "urun_id": urun_id, "adet": 3},
    )
    assert cevap.status_code == 201
    veri = cevap.json()
    assert veri["id"] == 1
    assert veri["musteri_id"] == musteri_id
    assert veri["urun_id"] == urun_id
    assert veri["adet"] == 3
    assert veri["durum"] == "beklemede"
    assert "tarih" in veri

    urun = client.get(f"/urunler/{urun_id}").json()
    assert urun["stok_adedi"] == 7


def test_olmayan_musteri_ile_siparis_reddedilir():
    urun_id = _urun_olustur(stok_adedi=10)

    cevap = client.post(
        "/siparisler/",
        json={"musteri_id": 999, "urun_id": urun_id, "adet": 2},
    )
    assert cevap.status_code == 404
    assert client.get(f"/urunler/{urun_id}").json()["stok_adedi"] == 10
    assert client.get("/siparisler/").json() == []


def test_olmayan_urun_ile_siparis_reddedilir():
    musteri_id = _musteri_olustur()

    cevap = client.post(
        "/siparisler/",
        json={"musteri_id": musteri_id, "urun_id": 999, "adet": 2},
    )
    assert cevap.status_code == 404
    assert client.get("/siparisler/").json() == []


def test_yetersiz_stok_ile_siparis_reddedilir():
    musteri_id = _musteri_olustur()
    urun_id = _urun_olustur(stok_adedi=5)

    cevap = client.post(
        "/siparisler/",
        json={"musteri_id": musteri_id, "urun_id": urun_id, "adet": 6},
    )
    assert cevap.status_code == 400
    assert client.get(f"/urunler/{urun_id}").json()["stok_adedi"] == 5
    assert client.get("/siparisler/").json() == []


def test_gecersiz_adet_reddedilir():
    musteri_id = _musteri_olustur()
    urun_id = _urun_olustur(stok_adedi=10)

    cevap = client.post(
        "/siparisler/",
        json={"musteri_id": musteri_id, "urun_id": urun_id, "adet": 0},
    )
    assert cevap.status_code == 422


def test_siparisleri_listele():
    musteri_id = _musteri_olustur()
    urun_id = _urun_olustur(stok_adedi=10)

    client.post("/siparisler/", json={"musteri_id": musteri_id, "urun_id": urun_id, "adet": 2})
    client.post("/siparisler/", json={"musteri_id": musteri_id, "urun_id": urun_id, "adet": 3})

    cevap = client.get("/siparisler/")
    assert cevap.status_code == 200
    assert len(cevap.json()) == 2


def test_tek_siparis_getir():
    musteri_id = _musteri_olustur()
    urun_id = _urun_olustur(stok_adedi=10)

    client.post("/siparisler/", json={"musteri_id": musteri_id, "urun_id": urun_id, "adet": 4})

    cevap = client.get("/siparisler/1")
    assert cevap.status_code == 200
    veri = cevap.json()
    assert veri["id"] == 1
    assert veri["musteri_id"] == musteri_id
    assert veri["urun_id"] == urun_id
    assert veri["adet"] == 4


def test_olmayan_siparis_404():
    cevap = client.get("/siparisler/999")
    assert cevap.status_code == 404


def test_siparis_hatasinda_stok_geri_alinir():
    musteri_id = _musteri_olustur()
    urun_id = _urun_olustur(stok_adedi=10)

    with database.baglanti() as conn:
        conn.execute("DROP TABLE siparisler")

    with pytest.raises(sqlite3.OperationalError):
        client.post(
            "/siparisler/",
            json={"musteri_id": musteri_id, "urun_id": urun_id, "adet": 3},
        )

    assert client.get(f"/urunler/{urun_id}").json()["stok_adedi"] == 10


def _siparis_olustur() -> None:
    cevap = client.post(
        "/siparisler/",
        json={"musteri_id": _musteri_olustur(), "urun_id": _urun_olustur(), "adet": 3},
    )
    assert cevap.status_code == 201


def test_siparis_durum_guncelle():
    _siparis_olustur()
    cevap = client.put("/siparisler/1", json={"durum": "onaylandı"})
    assert cevap.status_code == 200
    assert cevap.json()["durum"] == "onaylandı"


def test_gecersiz_durum_reddedilir():
    _siparis_olustur()
    cevap = client.put("/siparisler/1", json={"durum": "kargoda"})
    assert cevap.status_code == 422


def test_olmayan_siparis_guncelle_404():
    cevap = client.put("/siparisler/999", json={"durum": "onaylandı"})
    assert cevap.status_code == 404


def test_siparis_iptal_et():
    _siparis_olustur()
    cevap = client.delete("/siparisler/1")
    assert cevap.status_code == 200
    assert cevap.json()["durum"] == "iptal"


def test_olmayan_siparis_iptal_404():
    cevap = client.delete("/siparisler/999")
    assert cevap.status_code == 404


@pytest.mark.parametrize("yontem", ["put", "delete"])
def test_iptal_stogu_bir_kez_iade_eder(yontem):
    _siparis_olustur()

    for _ in range(2):
        if yontem == "put":
            cevap = client.put("/siparisler/1", json={"durum": "iptal"})
        else:
            cevap = client.delete("/siparisler/1")
        assert cevap.status_code == 200

    assert client.get("/urunler/1").json()["stok_adedi"] == 10


def test_iptal_edilmis_siparis_yeniden_acilamaz():
    _siparis_olustur()
    client.delete("/siparisler/1")

    cevap = client.put("/siparisler/1", json={"durum": "onaylandı"})
    assert cevap.status_code == 400
    assert client.get("/siparisler/1").json()["durum"] == "iptal"


@pytest.mark.parametrize("yol", ["urunler", "musteriler"])
def test_siparisi_olan_kayit_silinemez(yol):
    musteri_id = _musteri_olustur()
    urun_id = _urun_olustur()
    cevap = client.post(
        "/siparisler/",
        json={"musteri_id": musteri_id, "urun_id": urun_id, "adet": 2},
    )
    assert cevap.status_code == 201

    kayit_id = urun_id if yol == "urunler" else musteri_id
    assert client.delete(f"/{yol}/{kayit_id}").status_code == 409
    assert client.get(f"/{yol}/{kayit_id}").status_code == 200
