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


def test_urun_ekle_formu_acilir():
    cevap = client.get("/arayuz/urunler/ekle")

    assert cevap.status_code == 200
    assert "text/html" in cevap.headers["content-type"]
    assert "Yeni Ürün Ekle" in cevap.text


def test_urun_ekle_formu_kaydeder():
    cevap = client.post(
        "/arayuz/urunler/ekle",
        data={"ad": "Silgi", "fiyat": 15.0, "stok_adedi": 8},
    )

    assert cevap.status_code == 200
    assert "Silgi" in cevap.text
    assert "15.00" in cevap.text


def test_urun_ekle_gecersiz_veri_hata_verir():
    cevap = client.post(
        "/arayuz/urunler/ekle",
        data={"ad": "   ", "fiyat": 0, "stok_adedi": -1},
    )

    assert cevap.status_code == 400
    assert "Ürün adı boş olamaz" in cevap.text


def test_musteri_ekle_formu_acilir():
    cevap = client.get("/arayuz/musteriler/ekle")

    assert cevap.status_code == 200
    assert "text/html" in cevap.headers["content-type"]
    assert "Yeni Müşteri Ekle" in cevap.text


def test_musteri_ekle_formu_kaydeder():
    cevap = client.post(
        "/arayuz/musteriler/ekle",
        data={
            "ad": "Elif Yılmaz",
            "telefon": "05554443322",
            "eposta": "elif@mail.com",
            "adres": "İskenderun",
        },
    )

    assert cevap.status_code == 200
    assert "Elif Yılmaz" in cevap.text
    assert "elif@mail.com" in cevap.text


def test_musteri_ekle_gecersiz_telefon_hata_verir():
    cevap = client.post(
        "/arayuz/musteriler/ekle",
        data={
            "ad": "Elif Yılmaz",
            "telefon": "123",
            "eposta": "elif@mail.com",
            "adres": "",
        },
    )

    assert cevap.status_code == 400
    assert "Lütfen bilgileri kontrol edin" in cevap.text


def test_ana_sayfa_kpi_ve_kritik_stok_gosterir():
    client.post("/urunler/", json={"ad": "Toner", "fiyat": 250.0, "stok_adedi": 2})
    client.post(
        "/musteriler/",
        json={
            "ad": "Mert Demir",
            "telefon": "05559998877",
            "eposta": "mert@mail.com",
            "adres": "Adana",
        },
    )

    cevap = client.get("/arayuz/")

    assert cevap.status_code == 200
    assert "Mini ERP Kontrol Paneli" in cevap.text
    assert "500.00" in cevap.text
    assert "Toner" in cevap.text
    assert "Kritik Stok" in cevap.text


def test_urunler_durum_rozetleri_ve_bildirim_gosterir():
    client.post("/urunler/", json={"ad": "Biten Ürün", "fiyat": 40.0, "stok_adedi": 0})
    cevap = client.post(
        "/arayuz/urunler/ekle",
        data={"ad": "Yeni Kalem", "fiyat": 20.0, "stok_adedi": 15},
    )

    assert cevap.status_code == 200
    assert "Kayıt başarıyla sisteme eklendi." in cevap.text
    assert "Tükendi" in cevap.text
    assert "Stokta" in cevap.text


def test_rapor_tum_envanteri_listeler():
    client.post("/urunler/", json={"ad": "Klasör", "fiyat": 35.0, "stok_adedi": 10})
    cevap = client.get("/arayuz/rapor")

    assert cevap.status_code == 200
    assert "Tüm Envanter Değerleme Dökümü" in cevap.text
    assert "Raporu Yazdır / PDF" in cevap.text