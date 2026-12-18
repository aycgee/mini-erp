import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app import database
from app.main import app
from app.models.urun import EN_BUYUK_SAYI
from app.routers import musteri, urunler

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
    assert "Tedarikçiler" in cevap.text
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


def test_urun_ekle_ayni_isim_hata_verir():
    client.post("/urunler/", json={"ad": "İğne", "fiyat": 10.0, "stok_adedi": 5})

    cevap = client.post(
        "/arayuz/urunler/ekle",
        data={"ad": "iğne ", "fiyat": 12.0, "stok_adedi": 3},
    )

    assert cevap.status_code == 409
    assert "Bu isimde bir ürün zaten var" in cevap.text


def test_urun_ekle_ust_sinir_asimi_hata_verir():
    cevap_fiyat = client.post(
        "/arayuz/urunler/ekle",
        data={"ad": "Pahalı Ürün", "fiyat": EN_BUYUK_SAYI + 1, "stok_adedi": 5},
    )
    cevap_stok = client.post(
        "/arayuz/urunler/ekle",
        data={"ad": "Fazla Stok", "fiyat": 10.0, "stok_adedi": EN_BUYUK_SAYI + 1},
    )

    assert cevap_fiyat.status_code == 400
    assert "1.000.000.000" in cevap_fiyat.text
    assert cevap_stok.status_code == 400
    assert "1.000.000.000" in cevap_stok.text


def test_stok_hareket_gecmisi_sayfasi_gosterir():
    eklenen = client.post(
        "/urunler/", json={"ad": "Dosya", "fiyat": 30.0, "stok_adedi": 10}
    ).json()
    client.post(f"/urunler/{eklenen['id']}/stok", json={"miktar": 5})
    client.post(f"/urunler/{eklenen['id']}/stok", json={"miktar": -2})

    cevap = client.get(f"/arayuz/urunler/{eklenen['id']}/hareketler")

    assert cevap.status_code == 200
    assert "Dosya" in cevap.text
    assert "Giriş" in cevap.text
    assert "+5" in cevap.text
    assert "Çıkış" in cevap.text
    assert "-2" in cevap.text
    assert "13" in cevap.text


def test_olmayan_urun_hareketleri_404_verir():
    cevap = client.get("/arayuz/urunler/9999/hareketler")

    assert cevap.status_code == 404
    assert "Ürün bulunamadı" in cevap.text


def test_urun_sil_basarili():
    eklenen = client.post(
        "/urunler/", json={"ad": "Silinecek Ürün", "fiyat": 20.0, "stok_adedi": 4}
    ).json()

    cevap = client.post(f"/arayuz/urunler/{eklenen['id']}/sil")

    assert cevap.status_code == 200
    assert "Kayıt başarıyla silindi." in cevap.text
    assert "Silinecek Ürün" not in cevap.text


def test_siparisi_olan_urun_silinemez_uyarisi(monkeypatch):
    eklenen = client.post(
        "/urunler/", json={"ad": "Siparişli Ürün", "fiyat": 50.0, "stok_adedi": 10}
    ).json()

    def _engelli_sil(_urun_id):
        raise HTTPException(status_code=409, detail="Siparişi olan ürün silinemez")

    monkeypatch.setattr(urunler, "urun_sil", _engelli_sil)
    cevap = client.post(f"/arayuz/urunler/{eklenen['id']}/sil")

    assert cevap.status_code == 409
    assert "Siparişi olan ürün silinemez" in cevap.text
    assert "Siparişli Ürün" in cevap.text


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


def test_musteri_sil_basarili():
    eklenen = client.post(
        "/musteriler/",
        json={
            "ad": "Silinecek Müşteri",
            "telefon": "05551234567",
            "eposta": "silinecek@mail.com",
            "adres": "Hatay",
        },
    ).json()

    cevap = client.post(f"/arayuz/musteriler/{eklenen['id']}/sil")

    assert cevap.status_code == 200
    assert "Kayıt başarıyla silindi." in cevap.text
    assert "Silinecek Müşteri" not in cevap.text


def test_siparisi_olan_musteri_silinemez_uyarisi(monkeypatch):
    eklenen = client.post(
        "/musteriler/",
        json={
            "ad": "Siparişli Müşteri",
            "telefon": "05551112233",
            "eposta": "siparisli@mail.com",
            "adres": "İskenderun",
        },
    ).json()

    monkeypatch.setattr(musteri, "siparisi_var_mi", lambda _id: True)
    cevap = client.post(f"/arayuz/musteriler/{eklenen['id']}/sil")

    assert cevap.status_code == 409
    assert "Siparişi olan müşteri silinemez" in cevap.text
    assert "Siparişli Müşteri" in cevap.text


def test_tedarikciler_sayfasi_listeler():
    client.post(
        "/tedarikciler/",
        json={
            "ad": "Anadolu Tedarik",
            "telefon": "03221234567",
            "eposta": "satis@anadolu.com",
            "adres": "İskenderun",
        },
    )

    cevap = client.get("/arayuz/tedarikciler")

    assert cevap.status_code == 200
    assert "text/html" in cevap.headers["content-type"]
    assert "Anadolu Tedarik" in cevap.text
    assert "satis@anadolu.com" in cevap.text


def test_tedarikci_ekle_formu_acilir():
    cevap = client.get("/arayuz/tedarikciler/ekle")

    assert cevap.status_code == 200
    assert "text/html" in cevap.headers["content-type"]
    assert "Yeni Tedarikçi Ekle" in cevap.text


def test_tedarikci_ekle_formu_kaydeder():
    cevap = client.post(
        "/arayuz/tedarikciler/ekle",
        data={
            "ad": "Akdeniz Lojistik",
            "telefon": "03261234567",
            "eposta": "info@akdeniz.com",
            "adres": "Hatay",
        },
    )

    assert cevap.status_code == 200
    assert "Kayıt başarıyla sisteme eklendi." in cevap.text
    assert "Akdeniz Lojistik" in cevap.text
    assert "info@akdeniz.com" in cevap.text


def test_tedarikci_ekle_ayni_eposta_409_verir():
    client.post(
        "/tedarikciler/",
        json={
            "ad": "İlk Firma",
            "telefon": "03221112233",
            "eposta": "satis@ayni.com",
            "adres": "Adana",
        },
    )

    cevap = client.post(
        "/arayuz/tedarikciler/ekle",
        data={
            "ad": "İkinci Firma",
            "telefon": "03229998877",
            "eposta": "satis@ayni.com",
            "adres": "İskenderun",
        },
    )

    assert cevap.status_code == 409
    assert "Bu e-posta ile kayıtlı bir tedarikçi zaten var" in cevap.text


def test_tedarikci_ekle_gecersiz_veri_hata_verir():
    cevap = client.post(
        "/arayuz/tedarikciler/ekle",
        data={
            "ad": "Hatalı Firma",
            "telefon": "123",
            "eposta": "gecersiz",
            "adres": "",
        },
    )

    assert cevap.status_code == 400
    assert "Lütfen bilgileri kontrol edin" in cevap.text


def test_tedarikci_sil_basarili():
    eklenen = client.post(
        "/tedarikciler/",
        json={
            "ad": "Silinecek Tedarikçi",
            "telefon": "03225554433",
            "eposta": "silinecek@tedarik.com",
            "adres": "İskenderun",
        },
    ).json()

    cevap = client.post(f"/arayuz/tedarikciler/{eklenen['id']}/sil")

    assert cevap.status_code == 200
    assert "Kayıt başarıyla silindi." in cevap.text
    assert "Silinecek Tedarikçi" not in cevap.text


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


def test_ana_sayfa_tedarikci_kpi_gosterir():
    client.post(
        "/tedarikciler/",
        json={
            "ad": "Toros Ofis",
            "telefon": "03223334455",
            "eposta": "iletisim@toros.com",
            "adres": "Hatay",
        },
    )

    cevap = client.get("/arayuz/")

    assert cevap.status_code == 200
    assert "Kayıtlı Tedarikçi" in cevap.text
    assert "Tedarikçi Yönetimi" in cevap.text
    assert "/arayuz/tedarikciler" in cevap.text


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
