import httpx
import pytest
from fastapi.testclient import TestClient

from app import database, yapay_zeka
from app.main import app
from app.sorgular import TUM_ARACLAR

client = TestClient(app)


@pytest.fixture(autouse=True)
def gecici_veritabani(tmp_path, monkeypatch):
    # Her test boş ve geçici bir veritabanı kullanır, gerçek veriye dokunmaz
    monkeypatch.setattr(database, "DB_YOLU", tmp_path / "test.db")
    database.tablolari_olustur()


@pytest.fixture
def anahtarli(monkeypatch):
    # Gerçek servise gitmeyiz: anahtar sahte, model cevapları testte hazırlanır
    monkeypatch.setenv("GEMINI_API_KEY", "sahte-anahtar")


def metin_cevabi(metin):
    return {"candidates": [{"content": {"role": "model", "parts": [{"text": metin}]}}]}


def arac_cagrisi(ad, args=None):
    cagri = {"name": ad, "args": args or {}}
    return {"candidates": [{"content": {"role": "model", "parts": [{"functionCall": cagri}]}}]}


def modeli_taklit_et(monkeypatch, cevaplar):
    gelen_icerikler = []
    sirali = iter(cevaplar)

    def sahte(icerikler):
        gelen_icerikler.append([dict(i) for i in icerikler])
        cevap = next(sirali)
        if isinstance(cevap, Exception):
            raise cevap
        return cevap

    monkeypatch.setattr(yapay_zeka, "_model_cagir", sahte)
    return gelen_icerikler


def test_anahtar_yoksa_ayarlanmamis_mesaji_doner(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    cevap = client.post("/chatbot/sor", json={"soru": "Merhaba"})
    assert cevap.status_code == 200
    assert cevap.json()["cevap"] == yapay_zeka.AYARLANMAMIS_MESAJI


def test_bos_soru_reddedilir():
    assert client.post("/chatbot/sor", json={"soru": "   "}).status_code == 422
    assert client.post("/chatbot/sor", json={}).status_code == 422


def test_cok_uzun_soru_reddedilir():
    assert client.post("/chatbot/sor", json={"soru": "a" * 501}).status_code == 422


def test_dogrudan_metin_cevabi(anahtarli, monkeypatch):
    modeli_taklit_et(monkeypatch, [metin_cevabi("Merhaba!")])
    cevap = client.post("/chatbot/sor", json={"soru": "Merhaba"})
    assert cevap.json()["cevap"] == "Merhaba!"


def test_model_sorgu_ister_sonuc_modele_geri_verilir(anahtarli, monkeypatch):
    client.post("/urunler/", json={"ad": "Kalem", "fiyat": 5, "stok_adedi": 2})
    gelenler = modeli_taklit_et(
        monkeypatch,
        [arac_cagrisi("dusuk_stoktaki_urunler"), metin_cevabi("Kalemin stoğu azaldı.")],
    )
    cevap = client.post("/chatbot/sor", json={"soru": "Hangi ürünlerin stoğu azaldı?"})
    assert cevap.json()["cevap"] == "Kalemin stoğu azaldı."

    # İkinci çağrıda sorgu sonucu modele verilmiş olmalı
    son_icerik = gelenler[1][-1]
    sonuc = son_icerik["parts"][0]["functionResponse"]
    assert sonuc["name"] == "dusuk_stoktaki_urunler"
    assert sonuc["response"]["sonuc"][0]["ad"] == "Kalem"


def test_sorgu_parametreleri_iletilir(anahtarli, monkeypatch):
    client.post("/urunler/", json={"ad": "Defter", "fiyat": 5, "stok_adedi": 40})
    gelenler = modeli_taklit_et(
        monkeypatch,
        [arac_cagrisi("dusuk_stoktaki_urunler", {"esik": 100}), metin_cevabi("Tamam")],
    )
    client.post("/chatbot/sor", json={"soru": "100 ve altı stoklar?"})
    sonuc = gelenler[1][-1]["parts"][0]["functionResponse"]["response"]["sonuc"]
    assert sonuc[0]["ad"] == "Defter"


def test_olmayan_sorgu_istenirse_hata_modele_bildirilir(anahtarli, monkeypatch):
    gelenler = modeli_taklit_et(
        monkeypatch, [arac_cagrisi("olmayan_sorgu"), metin_cevabi("Bunu yapamıyorum.")]
    )
    cevap = client.post("/chatbot/sor", json={"soru": "Bir şey yap"})
    assert cevap.json()["cevap"] == "Bunu yapamıyorum."
    sonuc = gelenler[1][-1]["parts"][0]["functionResponse"]["response"]["sonuc"]
    assert "hata" in sonuc


def test_yanlis_parametreli_sorgu_uygulamayi_cokertmez(anahtarli, monkeypatch):
    modeli_taklit_et(
        monkeypatch,
        [arac_cagrisi("dusuk_stoktaki_urunler", {"yanlis": 1}), metin_cevabi("Sorun oldu.")],
    )
    cevap = client.post("/chatbot/sor", json={"soru": "Test"})
    assert cevap.status_code == 200


def test_sonsuz_sorgu_dongusu_durdurulur(anahtarli, monkeypatch):
    modeli_taklit_et(
        monkeypatch, [arac_cagrisi("dusuk_stoktaki_urunler")] * yapay_zeka.EN_COK_ADIM
    )
    cevap = client.post("/chatbot/sor", json={"soru": "Test"})
    assert cevap.json()["cevap"] == yapay_zeka.ADIM_ASILDI_MESAJI


def test_bos_model_cevabi(anahtarli, monkeypatch):
    modeli_taklit_et(monkeypatch, [metin_cevabi("   ")])
    cevap = client.post("/chatbot/sor", json={"soru": "Test"})
    assert cevap.json()["cevap"] == yapay_zeka.BOS_CEVAP_MESAJI


def test_kota_dolunca_anlasilir_mesaj_doner(anahtarli, monkeypatch):
    istek = httpx.Request("POST", "http://test")
    hata = httpx.HTTPStatusError("kota", request=istek, response=httpx.Response(429, request=istek))
    modeli_taklit_et(monkeypatch, [hata])
    cevap = client.post("/chatbot/sor", json={"soru": "Test"})
    assert cevap.json()["cevap"] == yapay_zeka.KOTA_MESAJI


def test_baglanti_hatasinda_anlasilir_mesaj_doner(anahtarli, monkeypatch):
    modeli_taklit_et(monkeypatch, [httpx.ConnectError("baglanti yok")])
    cevap = client.post("/chatbot/sor", json={"soru": "Test"})
    assert cevap.json()["cevap"] == yapay_zeka.HATA_MESAJI


def test_bozuk_model_cevabi_uygulamayi_cokertmez(anahtarli, monkeypatch):
    modeli_taklit_et(monkeypatch, [{"beklenmeyen": "yapi"}])
    cevap = client.post("/chatbot/sor", json={"soru": "Test"})
    assert cevap.json()["cevap"] == yapay_zeka.HATA_MESAJI


def test_arac_tanimlari_modele_gonderilecek_bicimde():
    tanim = yapay_zeka._arac_tanimlari()[0]["functionDeclarations"]
    assert len(tanim) == len(TUM_ARACLAR)
    urun_stogu = next(t for t in tanim if t["name"] == "urun_stogu")
    assert urun_stogu["parameters"]["required"] == ["urun_adi"]


def test_tum_araclar_dogru_tanimlanmis():
    adlar = [a["ad"] for a in TUM_ARACLAR]
    assert len(adlar) == len(set(adlar)), "Aynı adlı iki sorgu var"
    for a in TUM_ARACLAR:
        assert a["aciklama"].strip(), f"{a['ad']} için açıklama yazılmamış"
        assert callable(a["fonksiyon"])
        assert set(a["zorunlu"]) <= set(a["parametreler"]), f"{a['ad']}: zorunlu parametre tanımsız"


def sahte_post_hazirla(monkeypatch, durumlar):
    """httpx.post yerine geçer: sırayla verilen durum kodlarıyla cevap döner."""
    gonderilen = {"sayi": 0}
    sirali = iter(durumlar)

    def sahte_post(adres, json, headers, timeout):
        gonderilen.update(adres=adres, json=json, headers=headers, timeout=timeout)
        gonderilen["sayi"] += 1
        durum = next(sirali)
        icerik = metin_cevabi("Merhaba") if durum == 200 else {"error": {"code": durum}}
        return httpx.Response(durum, json=icerik, request=httpx.Request("POST", adres))

    monkeypatch.setattr(yapay_zeka.httpx, "post", sahte_post)
    monkeypatch.setattr(yapay_zeka.time, "sleep", lambda saniye: None)
    return gonderilen


def test_istek_dogru_adrese_ve_anahtarla_gider(anahtarli, monkeypatch):
    gonderilen = sahte_post_hazirla(monkeypatch, [200])
    assert yapay_zeka.soru_sor("Merhaba") == "Merhaba"
    assert gonderilen["headers"]["x-goog-api-key"] == "sahte-anahtar"
    assert f"{yapay_zeka.MODEL}:generateContent" in gonderilen["adres"]
    assert "generationConfig" not in gonderilen["json"]


def test_dusunme_seviyesi_ayarlanirsa_istege_eklenir(anahtarli, monkeypatch):
    monkeypatch.setattr(yapay_zeka, "DUSUNME_SEVIYESI", "LOW")
    gonderilen = sahte_post_hazirla(monkeypatch, [200])
    yapay_zeka.soru_sor("Merhaba")
    ayar = gonderilen["json"]["generationConfig"]["thinkingConfig"]
    assert ayar == {"thinkingLevel": "LOW", "includeThoughts": False}


def test_model_yogunsa_tekrar_denenir(anahtarli, monkeypatch):
    gonderilen = sahte_post_hazirla(monkeypatch, [503, 503, 200])
    assert yapay_zeka.soru_sor("Merhaba") == "Merhaba"
    assert gonderilen["sayi"] == 3


def test_model_surekli_yogunsa_anlasilir_mesaj_doner(anahtarli, monkeypatch):
    gonderilen = sahte_post_hazirla(monkeypatch, [503, 503, 503])
    assert yapay_zeka.soru_sor("Merhaba") == yapay_zeka.KOTA_MESAJI
    assert gonderilen["sayi"] == yapay_zeka.DENEME_SAYISI


def test_gecersiz_istekte_tekrar_denenmez(anahtarli, monkeypatch):
    gonderilen = sahte_post_hazirla(monkeypatch, [400])
    assert yapay_zeka.soru_sor("Merhaba") == yapay_zeka.HATA_MESAJI
    assert gonderilen["sayi"] == 1
