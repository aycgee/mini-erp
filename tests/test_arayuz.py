import pytest
from fastapi.testclient import TestClient

from app import database
from app.main import app
from app.models.urun import EN_BUYUK_SAYI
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
    assert "Siparişler" in cevap.text
    assert "Tedarikçiler" in cevap.text
    assert "Hazırlanıyor" not in cevap.text


def test_urunler_sayfasi_listeler():
    client.post("/urunler/", json={"ad": "Defter", "fiyat": 25.0, "stok_adedi": 12})
    cevap = client.get("/arayuz/urunler")

    assert cevap.status_code == 200
    assert "text/html" in cevap.headers["content-type"]
    assert "Defter" in cevap.text
    assert "25,00" in cevap.text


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
    assert "1.030,00" in cevap.text
    assert "Kalem" in cevap.text


def test_bos_rapor_sayfasi_acilir():
    cevap = client.get("/arayuz/rapor")

    assert cevap.status_code == 200
    assert "0,00" in cevap.text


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
    assert "15,00" in cevap.text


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


def test_urun_duzenle_formu_acilir():
    eklenen = client.post(
        "/urunler/", json={"ad": "Defter", "fiyat": 25.0, "stok_adedi": 12}
    ).json()

    liste = client.get("/arayuz/urunler")
    assert f"/arayuz/urunler/{eklenen['id']}/duzenle" in liste.text

    cevap = client.get(f"/arayuz/urunler/{eklenen['id']}/duzenle")
    assert cevap.status_code == 200
    assert "Ürünü Düzenle" in cevap.text
    assert "Defter" in cevap.text
    assert "25.0" in cevap.text
    assert "12" in cevap.text


def test_olmayan_urun_duzenle_404_verir():
    cevap_get = client.get("/arayuz/urunler/9999/duzenle")
    cevap_post = client.post(
        "/arayuz/urunler/9999/duzenle",
        data={"ad": "Yok", "fiyat": 10.0, "stok_adedi": 1},
    )

    assert cevap_get.status_code == 404
    assert "Ürün bulunamadı" in cevap_get.text
    assert cevap_post.status_code == 404
    assert "Ürün bulunamadı" in cevap_post.text


def test_urun_duzenle_kaydeder_ve_kendi_adini_korur():
    eklenen = client.post(
        "/urunler/", json={"ad": "Tükenmez Kalem", "fiyat": 12.5, "stok_adedi": 10}
    ).json()

    cevap = client.post(
        f"/arayuz/urunler/{eklenen['id']}/duzenle",
        data={"ad": "tükenmez kalem ", "fiyat": 20.0, "stok_adedi": 25},
    )

    assert cevap.status_code == 200
    assert "Kayıt başarıyla güncellendi." in cevap.text
    assert "20,00" in cevap.text
    guncel = client.get(f"/urunler/{eklenen['id']}").json()
    assert guncel["ad"] == "tükenmez kalem"
    assert guncel["fiyat"] == 20.0
    assert guncel["stok_adedi"] == 25


def test_urun_duzenle_baska_urun_adi_409_verir():
    client.post("/urunler/", json={"ad": "İğne", "fiyat": 10.0, "stok_adedi": 5})
    ikinci = client.post(
        "/urunler/", json={"ad": "İplik", "fiyat": 15.0, "stok_adedi": 8}
    ).json()

    cevap = client.post(
        f"/arayuz/urunler/{ikinci['id']}/duzenle",
        data={"ad": "iğne ", "fiyat": 18.0, "stok_adedi": 9},
    )

    assert cevap.status_code == 409
    assert 'role="alert"' in cevap.text
    assert "Bu isimde bir ürün zaten var" in cevap.text


def test_urun_duzenle_gecersiz_veri_400_verir():
    eklenen = client.post(
        "/urunler/", json={"ad": "Silgi", "fiyat": 10.0, "stok_adedi": 5}
    ).json()

    cevap_bos = client.post(
        f"/arayuz/urunler/{eklenen['id']}/duzenle",
        data={"ad": "   ", "fiyat": 0, "stok_adedi": -1},
    )
    cevap_ust = client.post(
        f"/arayuz/urunler/{eklenen['id']}/duzenle",
        data={"ad": "Silgi", "fiyat": EN_BUYUK_SAYI + 1, "stok_adedi": 5},
    )

    assert cevap_bos.status_code == 400
    assert "Ürün adı boş olamaz" in cevap_bos.text
    assert cevap_ust.status_code == 400
    assert "1.000.000.000" in cevap_ust.text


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


def test_urun_stok_giris_ve_cikis_kaydeder():
    eklenen = client.post(
        "/urunler/", json={"ad": "A4 Kağıt", "fiyat": 80.0, "stok_adedi": 10}
    ).json()

    cevap_giris = client.post(
        f"/arayuz/urunler/{eklenen['id']}/stok",
        data={"islem": "giris", "miktar": 5},
    )
    assert cevap_giris.status_code == 200
    assert "Stok hareketi başarıyla kaydedildi." in cevap_giris.text
    assert "+5" in cevap_giris.text
    assert client.get(f"/urunler/{eklenen['id']}").json()["stok_adedi"] == 15

    cevap_cikis = client.post(
        f"/arayuz/urunler/{eklenen['id']}/stok",
        data={"islem": "cikis", "miktar": 4},
    )
    assert cevap_cikis.status_code == 200
    assert "Stok hareketi başarıyla kaydedildi." in cevap_cikis.text
    assert "-4" in cevap_cikis.text
    assert client.get(f"/urunler/{eklenen['id']}").json()["stok_adedi"] == 11


def test_urun_stok_yetersiz_cikis_400_verir():
    eklenen = client.post(
        "/urunler/", json={"ad": "Kısıtlı Ürün", "fiyat": 50.0, "stok_adedi": 2}
    ).json()

    cevap = client.post(
        f"/arayuz/urunler/{eklenen['id']}/stok",
        data={"islem": "cikis", "miktar": 5},
    )

    assert cevap.status_code == 400
    assert 'role="alert"' in cevap.text
    assert "Yetersiz stok" in cevap.text
    assert client.get(f"/urunler/{eklenen['id']}").json()["stok_adedi"] == 2


def test_urun_stok_gecersiz_miktar_ve_islem_400_verir():
    eklenen = client.post(
        "/urunler/", json={"ad": "Bant", "fiyat": 15.0, "stok_adedi": 6}
    ).json()

    cevap_tur = client.post(
        f"/arayuz/urunler/{eklenen['id']}/stok",
        data={"islem": "gecersiz", "miktar": 2},
    )
    cevap_sifir = client.post(
        f"/arayuz/urunler/{eklenen['id']}/stok",
        data={"islem": "giris", "miktar": 0},
    )
    cevap_ust = client.post(
        f"/arayuz/urunler/{eklenen['id']}/stok",
        data={"islem": "giris", "miktar": EN_BUYUK_SAYI + 1},
    )

    assert cevap_tur.status_code == 400
    assert "Geçersiz stok işlem türü seçildi." in cevap_tur.text
    assert cevap_sifir.status_code == 400
    assert "1.000.000.000" in cevap_sifir.text
    assert cevap_ust.status_code == 400
    assert "1.000.000.000" in cevap_ust.text


def test_olmayan_urun_stok_404_verir():
    cevap = client.post(
        "/arayuz/urunler/9999/stok",
        data={"islem": "giris", "miktar": 1},
    )

    assert cevap.status_code == 404
    assert "Ürün bulunamadı" in cevap.text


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


def test_siparisi_olan_urun_silinemez_uyarisi():
    urun = client.post(
        "/urunler/", json={"ad": "Siparişli Ürün", "fiyat": 50.0, "stok_adedi": 10}
    ).json()
    musteri_kayit = client.post(
        "/musteriler/",
        json={
            "ad": "Sipariş Müşterisi",
            "telefon": "05551110022",
            "eposta": "urunengel@mail.com",
            "adres": "Hatay",
        },
    ).json()
    client.post(
        "/siparisler/",
        json={"musteri_id": musteri_kayit["id"], "urun_id": urun["id"], "adet": 1},
    )

    cevap = client.post(f"/arayuz/urunler/{urun['id']}/sil")

    assert cevap.status_code == 409
    assert 'role="alert"' in cevap.text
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


def test_musteri_duzenle_formu_acilir_ve_kaydeder():
    eklenen = client.post(
        "/musteriler/",
        json={
            "ad": "Ayşe Demir",
            "telefon": "05551112244",
            "eposta": "ayse@mail.com",
            "adres": "Hatay",
        },
    ).json()

    liste = client.get("/arayuz/musteriler")
    assert f"/arayuz/musteriler/{eklenen['id']}/duzenle" in liste.text

    form = client.get(f"/arayuz/musteriler/{eklenen['id']}/duzenle")
    assert form.status_code == 200
    assert "Müşteriyi Düzenle" in form.text
    assert "Ayşe Demir" in form.text

    cevap = client.post(
        f"/arayuz/musteriler/{eklenen['id']}/duzenle",
        data={
            "ad": "Ayşe Yılmaz",
            "telefon": "05559998811",
            "eposta": "ayse@mail.com",
            "adres": "İskenderun",
        },
    )
    assert cevap.status_code == 200
    assert "Kayıt başarıyla güncellendi." in cevap.text
    assert "Ayşe Yılmaz" in cevap.text
    assert "İskenderun" in cevap.text


def test_olmayan_musteri_duzenle_404_verir():
    cevap_get = client.get("/arayuz/musteriler/9999/duzenle")
    cevap_post = client.post(
        "/arayuz/musteriler/9999/duzenle",
        data={
            "ad": "Yok",
            "telefon": "05551112233",
            "eposta": "yok@mail.com",
            "adres": "",
        },
    )

    assert cevap_get.status_code == 404
    assert "Müşteri bulunamadı" in cevap_get.text
    assert cevap_post.status_code == 404
    assert "Müşteri bulunamadı" in cevap_post.text


def test_musteri_duzenle_baska_eposta_409_ve_gecersiz_veri_400_verir():
    client.post(
        "/musteriler/",
        json={
            "ad": "İlk Müşteri",
            "telefon": "05551110001",
            "eposta": "ilk@mail.com",
            "adres": "Adana",
        },
    )
    ikinci = client.post(
        "/musteriler/",
        json={
            "ad": "İkinci Müşteri",
            "telefon": "05551110002",
            "eposta": "ikinci@mail.com",
            "adres": "Hatay",
        },
    ).json()

    cevap_409 = client.post(
        f"/arayuz/musteriler/{ikinci['id']}/duzenle",
        data={
            "ad": "İkinci Müşteri",
            "telefon": "05551110002",
            "eposta": "ilk@mail.com",
            "adres": "Hatay",
        },
    )
    cevap_400 = client.post(
        f"/arayuz/musteriler/{ikinci['id']}/duzenle",
        data={
            "ad": "İkinci Müşteri",
            "telefon": "123",
            "eposta": "ikinci@mail.com",
            "adres": "Hatay",
        },
    )

    assert cevap_409.status_code == 409
    assert 'role="alert"' in cevap_409.text
    assert "Bu e-posta başka bir müşteride kayıtlı" in cevap_409.text
    assert cevap_400.status_code == 400
    assert "Lütfen bilgileri kontrol edin" in cevap_400.text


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


def test_siparisi_olan_musteri_silinemez_uyarisi():
    urun = client.post(
        "/urunler/", json={"ad": "Kalemlik", "fiyat": 40.0, "stok_adedi": 8}
    ).json()
    musteri_kayit = client.post(
        "/musteriler/",
        json={
            "ad": "Siparişli Müşteri",
            "telefon": "05551112233",
            "eposta": "siparisli@mail.com",
            "adres": "İskenderun",
        },
    ).json()
    client.post(
        "/siparisler/",
        json={"musteri_id": musteri_kayit["id"], "urun_id": urun["id"], "adet": 2},
    )

    cevap = client.post(f"/arayuz/musteriler/{musteri_kayit['id']}/sil")

    assert cevap.status_code == 409
    assert 'role="alert"' in cevap.text
    assert "Siparişli Müşteri" in cevap.text


def test_siparisler_sayfasi_listeler():
    urun = client.post(
        "/urunler/", json={"ad": "Mouse", "fiyat": 150.0, "stok_adedi": 10}
    ).json()
    musteri_kayit = client.post(
        "/musteriler/",
        json={
            "ad": "Deniz Aydın",
            "telefon": "05553334455",
            "eposta": "deniz@mail.com",
            "adres": "Hatay",
        },
    ).json()
    client.post(
        "/siparisler/",
        json={"musteri_id": musteri_kayit["id"], "urun_id": urun["id"], "adet": 2},
    )

    cevap = client.get("/arayuz/siparisler")

    assert cevap.status_code == 200
    assert "text/html" in cevap.headers["content-type"]
    assert "Deniz Aydın" in cevap.text
    assert "Mouse" in cevap.text
    assert "300,00" in cevap.text
    assert "Beklemede" in cevap.text


def test_siparis_ekle_formu_acilir():
    client.post("/urunler/", json={"ad": "Monitör", "fiyat": 3000.0, "stok_adedi": 4})
    client.post(
        "/musteriler/",
        json={
            "ad": "Caner Kurt",
            "telefon": "05554445566",
            "eposta": "caner@mail.com",
            "adres": "Adana",
        },
    )

    cevap = client.get("/arayuz/siparisler/ekle")

    assert cevap.status_code == 200
    assert "text/html" in cevap.headers["content-type"]
    assert "Yeni Sipariş Oluştur" in cevap.text
    assert "Monitör" in cevap.text
    assert "Caner Kurt" in cevap.text


def test_siparis_ekle_formu_kaydeder_ve_stogu_duser():
    urun = client.post(
        "/urunler/", json={"ad": "Klavye", "fiyat": 400.0, "stok_adedi": 10}
    ).json()
    musteri_kayit = client.post(
        "/musteriler/",
        json={
            "ad": "Selin Test",
            "telefon": "05556667788",
            "eposta": "selintest@mail.com",
            "adres": "İskenderun",
        },
    ).json()

    cevap = client.post(
        "/arayuz/siparisler/ekle",
        data={
            "musteri_id": musteri_kayit["id"],
            "urun_id": urun["id"],
            "adet": 3,
        },
    )

    assert cevap.status_code == 200
    assert "Kayıt başarıyla sisteme eklendi." in cevap.text
    assert "Selin Test" in cevap.text
    assert "Klavye" in cevap.text
    assert client.get(f"/urunler/{urun['id']}").json()["stok_adedi"] == 7


def test_siparis_ekle_yetersiz_stok_hata_verir():
    urun = client.post(
        "/urunler/", json={"ad": "Az Stoklu Ürün", "fiyat": 90.0, "stok_adedi": 2}
    ).json()
    musteri_kayit = client.post(
        "/musteriler/",
        json={
            "ad": "Ece Demir",
            "telefon": "05557778899",
            "eposta": "ece@mail.com",
            "adres": "Hatay",
        },
    ).json()

    cevap = client.post(
        "/arayuz/siparisler/ekle",
        data={
            "musteri_id": musteri_kayit["id"],
            "urun_id": urun["id"],
            "adet": 5,
        },
    )

    assert cevap.status_code == 400
    assert 'role="alert"' in cevap.text
    assert client.get(f"/urunler/{urun['id']}").json()["stok_adedi"] == 2


def test_siparis_ekle_gecersiz_adet_hata_verir():
    urun = client.post(
        "/urunler/", json={"ad": "Kalem Seti", "fiyat": 50.0, "stok_adedi": 5}
    ).json()
    musteri_kayit = client.post(
        "/musteriler/",
        json={
            "ad": "Berk Kaya",
            "telefon": "05558889900",
            "eposta": "berk@mail.com",
            "adres": "Hatay",
        },
    ).json()

    cevap_sifir = client.post(
        "/arayuz/siparisler/ekle",
        data={"musteri_id": musteri_kayit["id"], "urun_id": urun["id"], "adet": 0},
    )
    cevap_ust = client.post(
        "/arayuz/siparisler/ekle",
        data={
            "musteri_id": musteri_kayit["id"],
            "urun_id": urun["id"],
            "adet": EN_BUYUK_SAYI + 1,
        },
    )

    assert cevap_sifir.status_code == 400
    assert "1.000.000.000" in cevap_sifir.text
    assert cevap_ust.status_code == 400
    assert "1.000.000.000" in cevap_ust.text


def test_siparis_ekle_olmayan_kayit_404_verir():
    cevap = client.post(
        "/arayuz/siparisler/ekle",
        data={"musteri_id": 9999, "urun_id": 9999, "adet": 1},
    )

    assert cevap.status_code == 404
    assert "Müşteri bulunamadı" in cevap.text


def test_siparis_durum_guncelle_onaylandi_ve_iptal_stok_iadesi():
    urun = client.post(
        "/urunler/", json={"ad": "Kulaklık", "fiyat": 200.0, "stok_adedi": 5}
    ).json()
    musteri_kayit = client.post(
        "/musteriler/",
        json={
            "ad": "Arda Yılmaz",
            "telefon": "05559990011",
            "eposta": "arda@mail.com",
            "adres": "Hatay",
        },
    ).json()
    siparis_kayit = client.post(
        "/siparisler/",
        json={"musteri_id": musteri_kayit["id"], "urun_id": urun["id"], "adet": 2},
    ).json()

    cevap_onay = client.post(
        f"/arayuz/siparisler/{siparis_kayit['id']}/durum",
        data={"durum": "onaylandı"},
    )
    assert cevap_onay.status_code == 200
    assert "Sipariş durumu güncellendi." in cevap_onay.text
    assert "Onaylandı" in cevap_onay.text

    cevap_iptal = client.post(f"/arayuz/siparisler/{siparis_kayit['id']}/iptal")
    assert cevap_iptal.status_code == 200
    assert "Sipariş iptal edildi ve stok geri eklendi." in cevap_iptal.text
    assert "İptal" in cevap_iptal.text
    assert client.get(f"/urunler/{urun['id']}").json()["stok_adedi"] == 5


def test_iptal_edilmis_siparis_guncellenemez_uyarisi():
    urun = client.post(
        "/urunler/", json={"ad": "Kablo", "fiyat": 30.0, "stok_adedi": 6}
    ).json()
    musteri_kayit = client.post(
        "/musteriler/",
        json={
            "ad": "Mina Şahin",
            "telefon": "05552223344",
            "eposta": "mina@mail.com",
            "adres": "İskenderun",
        },
    ).json()
    siparis_kayit = client.post(
        "/siparisler/",
        json={"musteri_id": musteri_kayit["id"], "urun_id": urun["id"], "adet": 1},
    ).json()
    client.post(f"/arayuz/siparisler/{siparis_kayit['id']}/iptal")

    cevap = client.post(
        f"/arayuz/siparisler/{siparis_kayit['id']}/durum",
        data={"durum": "onaylandı"},
    )

    assert cevap.status_code == 400
    assert "İptal edilmiş sipariş güncellenemez" in cevap.text


def test_siparis_gecersiz_durum_400_verir():
    urun = client.post(
        "/urunler/", json={"ad": "Priz", "fiyat": 80.0, "stok_adedi": 4}
    ).json()
    musteri_kayit = client.post(
        "/musteriler/",
        json={
            "ad": "Kerem Arslan",
            "telefon": "05553332211",
            "eposta": "kerem@mail.com",
            "adres": "Hatay",
        },
    ).json()
    siparis_kayit = client.post(
        "/siparisler/",
        json={"musteri_id": musteri_kayit["id"], "urun_id": urun["id"], "adet": 1},
    ).json()

    cevap = client.post(
        f"/arayuz/siparisler/{siparis_kayit['id']}/durum",
        data={"durum": "gecersiz"},
    )

    assert cevap.status_code == 400
    assert "Geçersiz sipariş durumu seçildi." in cevap.text


def test_ana_sayfa_siparis_kpi_gosterir():
    urun = client.post(
        "/urunler/", json={"ad": "USB Bellek", "fiyat": 120.0, "stok_adedi": 10}
    ).json()
    musteri_kayit = client.post(
        "/musteriler/",
        json={
            "ad": "Ceyda Koç",
            "telefon": "05554446677",
            "eposta": "ceyda@mail.com",
            "adres": "Hatay",
        },
    ).json()
    client.post(
        "/siparisler/",
        json={"musteri_id": musteri_kayit["id"], "urun_id": urun["id"], "adet": 1},
    )

    cevap = client.get("/arayuz/")

    assert cevap.status_code == 200
    assert "Toplam Sipariş" in cevap.text
    assert "1 bekleyen sipariş" in cevap.text
    assert "Sipariş Yönetimi" in cevap.text
    assert "/arayuz/siparisler" in cevap.text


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


def test_tedarikci_duzenle_formu_acilir_ve_kaydeder():
    eklenen = client.post(
        "/tedarikciler/",
        json={
            "ad": "Çukurova Ofis",
            "telefon": "03224445566",
            "eposta": "info@cukurova.com",
            "adres": "Adana",
        },
    ).json()

    liste = client.get("/arayuz/tedarikciler")
    assert f"/arayuz/tedarikciler/{eklenen['id']}/duzenle" in liste.text

    form = client.get(f"/arayuz/tedarikciler/{eklenen['id']}/duzenle")
    assert form.status_code == 200
    assert "Tedarikçiyi Düzenle" in form.text
    assert "Çukurova Ofis" in form.text

    cevap = client.post(
        f"/arayuz/tedarikciler/{eklenen['id']}/duzenle",
        data={
            "ad": "Çukurova Kırtasiye",
            "telefon": "03227778899",
            "eposta": "info@cukurova.com",
            "adres": "İskenderun",
        },
    )
    assert cevap.status_code == 200
    assert "Kayıt başarıyla güncellendi." in cevap.text
    assert "Çukurova Kırtasiye" in cevap.text
    assert "İskenderun" in cevap.text


def test_olmayan_tedarikci_duzenle_404_verir():
    cevap_get = client.get("/arayuz/tedarikciler/9999/duzenle")
    cevap_post = client.post(
        "/arayuz/tedarikciler/9999/duzenle",
        data={
            "ad": "Yok",
            "telefon": "03221112233",
            "eposta": "yok@firma.com",
            "adres": "",
        },
    )

    assert cevap_get.status_code == 404
    assert "Tedarikçi bulunamadı" in cevap_get.text
    assert cevap_post.status_code == 404
    assert "Tedarikçi bulunamadı" in cevap_post.text


def test_tedarikci_duzenle_baska_eposta_409_ve_gecersiz_veri_400_verir():
    client.post(
        "/tedarikciler/",
        json={
            "ad": "Birinci Firma",
            "telefon": "03221110001",
            "eposta": "birinci@firma.com",
            "adres": "Adana",
        },
    )
    ikinci = client.post(
        "/tedarikciler/",
        json={
            "ad": "İkinci Firma",
            "telefon": "03221110002",
            "eposta": "ikinci@firma.com",
            "adres": "Hatay",
        },
    ).json()

    cevap_409 = client.post(
        f"/arayuz/tedarikciler/{ikinci['id']}/duzenle",
        data={
            "ad": "İkinci Firma",
            "telefon": "03221110002",
            "eposta": "birinci@firma.com",
            "adres": "Hatay",
        },
    )
    cevap_400 = client.post(
        f"/arayuz/tedarikciler/{ikinci['id']}/duzenle",
        data={
            "ad": "İkinci Firma",
            "telefon": "123",
            "eposta": "ikinci@firma.com",
            "adres": "Hatay",
        },
    )

    assert cevap_409.status_code == 409
    assert 'role="alert"' in cevap_409.text
    assert "Bu e-posta başka bir tedarikçide kayıtlı" in cevap_409.text
    assert cevap_400.status_code == 400
    assert "Lütfen bilgileri kontrol edin" in cevap_400.text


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
    assert "500,00" in cevap.text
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
