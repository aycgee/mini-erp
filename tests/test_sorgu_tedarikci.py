import pytest
from fastapi.testclient import TestClient

from app import database
from app.main import app
from app.sorgular import tedarikci
from app.sorgular.temel import EN_COK_SATIR

client = TestClient(app)


@pytest.fixture(autouse=True)
def gecici_veritabani(tmp_path, monkeypatch):
    # Her test boş ve geçici bir veritabanı kullanır, gerçek veriye dokunmaz
    monkeypatch.setattr(database, "DB_YOLU", tmp_path / "test.db")
    database.tablolari_olustur()


def tedarikci_ekle(ad, eposta, telefon="03221234567"):
    cevap = client.post("/tedarikciler/", json={"ad": ad, "telefon": telefon, "eposta": eposta})
    assert cevap.status_code == 201


def test_tedarikci_ara_adin_bir_kismiyla_bulur():
    tedarikci_ekle("Anadolu Ofis", "anadolu@ornek.com")
    tedarikci_ekle("Hatay Kağıt", "hatay@ornek.com")
    sonuc = tedarikci.tedarikci_ara("ofis")
    assert [t["ad"] for t in sonuc] == ["Anadolu Ofis"]


def test_tedarikci_ara_telefon_ve_eposta_getirir():
    tedarikci_ekle("Anadolu Ofis", "satis@ornek.com", telefon="03261112233")
    sonuc = tedarikci.tedarikci_ara("Anadolu")[0]
    assert sonuc["telefon"] == "03261112233"
    assert sonuc["eposta"] == "satis@ornek.com"


def test_tedarikci_ara_turkce_harflerle_calisir():
    tedarikci_ekle("İskenderun Işık", "isik@ornek.com")
    for aranan in ("iskenderun", "İSKENDERUN", "ışık", "IŞIK"):
        assert tedarikci.tedarikci_ara(aranan)[0]["ad"] == "İskenderun Işık"


def test_olmayan_tedarikci_bos_liste_doner():
    tedarikci_ekle("Anadolu Ofis", "anadolu@ornek.com")
    assert tedarikci.tedarikci_ara("Yok böyle tedarikçi") == []


def test_tedarikci_ara_sonuc_sayisini_sinirlar():
    for i in range(EN_COK_SATIR + 1):
        tedarikci_ekle(f"Firma {i}", f"firma{i}@ornek.com")
    assert len(tedarikci.tedarikci_ara("firma")) == EN_COK_SATIR


def test_tedarikci_sayisi_bos_veritabaninda_sifir():
    assert tedarikci.tedarikci_sayisi() == {"tedarikci_sayisi": 0}


def test_tedarikci_sayisi_eklenenleri_sayar():
    tedarikci_ekle("Anadolu Ofis", "anadolu@ornek.com")
    tedarikci_ekle("Hatay Kağıt", "hatay@ornek.com")
    assert tedarikci.tedarikci_sayisi() == {"tedarikci_sayisi": 2}


def test_tedarikci_araclari_tanimli():
    adlar = [a["ad"] for a in tedarikci.ARACLAR]
    assert adlar == ["tedarikci_ara", "tedarikci_sayisi"]
