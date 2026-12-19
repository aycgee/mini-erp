import pytest
from fastapi.testclient import TestClient

from app import database
from app.main import app
from app.sorgular import stok

client = TestClient(app)


@pytest.fixture(autouse=True)
def gecici_veritabani(tmp_path, monkeypatch):
    # Her test boş ve geçici bir veritabanı kullanır, gerçek veriye dokunmaz
    monkeypatch.setattr(database, "DB_YOLU", tmp_path / "test.db")
    database.tablolari_olustur()


def urun_ekle(ad, stok_adedi):
    client.post("/urunler/", json={"ad": ad, "fiyat": 10, "stok_adedi": stok_adedi})


def test_dusuk_stok_esige_gore_listeler():
    urun_ekle("Kalem", 2)
    urun_ekle("Defter", 50)
    sonuc = stok.dusuk_stoktaki_urunler(5)
    assert [u["ad"] for u in sonuc] == ["Kalem"]


def test_dusuk_stok_esik_verilince_degisir():
    urun_ekle("Kalem", 2)
    urun_ekle("Defter", 50)
    assert len(stok.dusuk_stoktaki_urunler(100)) == 2


def test_urun_stogu_buyuk_kucuk_harf_fark_etmez():
    urun_ekle("Kalem", 7)
    assert stok.urun_stogu("KALEM")[0]["stok_adedi"] == 7
    assert stok.urun_stogu("kal")[0]["ad"] == "Kalem"


def test_urun_stogu_turkce_harflerle_calisir():
    urun_ekle("İğne", 3)
    assert stok.urun_stogu("iğne")[0]["ad"] == "İğne"
    assert stok.urun_stogu("İĞNE")[0]["ad"] == "İğne"


def test_olmayan_urun_bos_liste_doner():
    assert stok.urun_stogu("Yok böyle ürün") == []
    assert stok.son_stok_hareketleri("Yok böyle ürün") == []


def test_son_stok_hareketleri_en_yeniden_baslar():
    urun_ekle("Kalem", 10)
    client.post("/urunler/1/stok", json={"miktar": 5})
    hareketler = stok.son_stok_hareketleri("Kalem")
    assert hareketler[0]["yeni_stok"] == 15
    assert hareketler[0]["urun"] == "Kalem"
    assert len(hareketler) == 2


def test_stok_araclari_tanimli():
    adlar = [a["ad"] for a in stok.ARACLAR]
    assert adlar == ["dusuk_stoktaki_urunler", "urun_stogu", "son_stok_hareketleri"]
