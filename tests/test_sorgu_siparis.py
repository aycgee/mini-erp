import pytest
from fastapi.testclient import TestClient

from app import database
from app.main import app
from app.sorgular import siparis

client = TestClient(app)


@pytest.fixture(autouse=True)
def gecici_veritabani(tmp_path, monkeypatch):
    # Her test boş ve geçici bir veritabanı kullanır, gerçek veriye dokunmaz
    monkeypatch.setattr(database, "DB_YOLU", tmp_path / "test.db")
    database.tablolari_olustur()


def musteri_ekle(ad, eposta):
    cevap = client.post(
        "/musteriler/",
        json={"ad": ad, "telefon": "05551234567", "eposta": eposta, "adres": ""},
    )
    return cevap.json()["id"]


def urun_ekle(ad, stok_adedi=50):
    cevap = client.post(
        "/urunler/",
        json={"ad": ad, "fiyat": 10, "stok_adedi": stok_adedi},
    )
    return cevap.json()["id"]


def siparis_ekle(musteri_id, urun_id, adet=2):
    cevap = client.post(
        "/siparisler/",
        json={"musteri_id": musteri_id, "urun_id": urun_id, "adet": adet},
    )
    return cevap.json()["id"]


def test_bekleyen_siparisler_musteri_ve_urun_adiyla_gelir():
    m1 = musteri_ekle("Ayşe Yılmaz", "ayse@mail.com")
    m2 = musteri_ekle("Mehmet Demir", "mehmet@mail.com")
    u1 = urun_ekle("Kalem")
    u2 = urun_ekle("Defter")

    s1 = siparis_ekle(m1, u1, 3)
    s2 = siparis_ekle(m2, u2, 1)
    s3 = siparis_ekle(m2, u1, 2)
    client.put(f"/siparisler/{s2}", json={"durum": "onaylandı"})
    client.delete(f"/siparisler/{s3}")

    sonuc = siparis.bekleyen_siparisler()
    assert len(sonuc) == 1
    assert sonuc[0]["id"] == s1
    assert sonuc[0]["musteri_adi"] == "Ayşe Yılmaz"
    assert sonuc[0]["urun_adi"] == "Kalem"
    assert sonuc[0]["adet"] == 3
    assert sonuc[0]["durum"] == "beklemede"


def test_musterinin_siparisleri_turkce_ve_buyuk_kucuk_harf_duyarsiz():
    m1 = musteri_ekle("İlknur Işık", "ilknur@mail.com")
    m2 = musteri_ekle("Ahmet Kaya", "ahmet@mail.com")
    u1 = urun_ekle("Kalem")
    u2 = urun_ekle("Silgi")

    siparis_ekle(m1, u1, 4)
    siparis_ekle(m2, u2, 1)

    assert len(siparis.musterinin_siparisleri("İLKNUR")) == 1
    assert siparis.musterinin_siparisleri("ilknur")[0]["urun_adi"] == "Kalem"
    assert siparis.musterinin_siparisleri("ışık")[0]["musteri_adi"] == "İlknur Işık"


def test_olmayan_veya_bos_musteri_bos_liste_doner():
    assert siparis.musterinin_siparisleri("Yok Böyle Müşteri") == []
    assert siparis.musterinin_siparisleri("   ") == []


def test_siparis_durum_ozeti_bosken_sifirlar_doner():
    assert siparis.siparis_durum_ozeti() == {"beklemede": 0, "onaylandı": 0, "iptal": 0}


def test_siparis_durum_ozeti_durumlari_sayar():
    m1 = musteri_ekle("Ayşe Yılmaz", "ayse@mail.com")
    u1 = urun_ekle("Kalem")

    siparis_ekle(m1, u1, 1)
    siparis_ekle(m1, u1, 2)
    s3 = siparis_ekle(m1, u1, 3)
    s4 = siparis_ekle(m1, u1, 1)
    client.put(f"/siparisler/{s3}", json={"durum": "onaylandı"})
    client.delete(f"/siparisler/{s4}")

    assert siparis.siparis_durum_ozeti() == {"beklemede": 2, "onaylandı": 1, "iptal": 1}


def test_siparis_araclari_tanimli():
    adlar = [a["ad"] for a in siparis.ARACLAR]
    assert adlar == ["bekleyen_siparisler", "musterinin_siparisleri", "siparis_durum_ozeti"]
