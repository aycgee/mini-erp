import pytest
from fastapi.testclient import TestClient

from app import database
from app.main import app
from app.sorgular import musteri

client = TestClient(app)


@pytest.fixture(autouse=True)
def gecici_veritabani(tmp_path, monkeypatch):
    # Her test boş ve geçici bir veritabanı kullanır, gerçek veriye dokunmaz
    monkeypatch.setattr(database, "DB_YOLU", tmp_path / "test.db")
    database.tablolari_olustur()


def musteri_ekle(ad, telefon="05551112233", eposta=None):
    eposta = eposta or f"{ad.replace(' ', '').lower()}@ornek.com"
    client.post("/musteriler/", json={"ad": ad, "telefon": telefon, "eposta": eposta})


def test_musteri_ara_adin_bir_kismiyla_bulur():
    musteri_ekle("Ayşe Yılmaz")
    musteri_ekle("Mehmet Kaya")
    sonuc = musteri.musteri_ara("yılmaz")
    assert [m["ad"] for m in sonuc] == ["Ayşe Yılmaz"]


def test_musteri_ara_telefon_ve_eposta_getirir():
    musteri_ekle("Ayşe Yılmaz", telefon="05551112233", eposta="ayse@ornek.com")
    sonuc = musteri.musteri_ara("Ayşe")[0]
    assert sonuc["telefon"] == "05551112233"
    assert sonuc["eposta"] == "ayse@ornek.com"


def test_musteri_ara_buyuk_kucuk_harf_fark_etmez():
    musteri_ekle("Mehmet Kaya")
    assert musteri.musteri_ara("MEHMET")[0]["ad"] == "Mehmet Kaya"
    assert musteri.musteri_ara("kaya")[0]["ad"] == "Mehmet Kaya"


def test_musteri_ara_turkce_harflerle_calisir():
    musteri_ekle("İpek Şahin")
    assert musteri.musteri_ara("ipek")[0]["ad"] == "İpek Şahin"
    assert musteri.musteri_ara("İPEK")[0]["ad"] == "İpek Şahin"


def test_olmayan_musteri_bos_liste_doner():
    assert musteri.musteri_ara("Yok böyle müşteri") == []


def test_musteri_sayisi_bos_veritabaninda_sifir():
    assert musteri.musteri_sayisi() == {"musteri_sayisi": 0}


def test_musteri_sayisi_eklenenleri_sayar():
    musteri_ekle("Ayşe Yılmaz")
    musteri_ekle("Mehmet Kaya")
    assert musteri.musteri_sayisi()["musteri_sayisi"] == 2


def test_musteri_araclari_tanimli():
    adlar = [a["ad"] for a in musteri.ARACLAR]
    assert adlar == ["musteri_ara", "musteri_sayisi"]