"""Chatbot'un yapay zeka (Gemini) bağlantısı.

Akış: soru modele gönderilir, model gerekirse app/sorgular altındaki sorgulardan birini
ister, sorgu çalıştırılıp sonucu modele geri verilir, model sonucu cümleye çevirir.
Model veritabanına doğrudan dokunmaz, yalnızca ARACLAR listelerindeki okuma sorgularını kullanır.
"""

import os
import time
from pathlib import Path

import httpx

from app.sorgular import TUM_ARACLAR

ADRES = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
ZAMAN_ASIMI = 60
DENEME_SAYISI = 3  # Model "yoğun" (503) derse kısa beklemeyle tekrar denenir
BEKLEME_SANIYE = 2
EN_COK_ADIM = 4

SISTEM_TALIMATI = (
    "Sen küçük bir ERP sisteminin (stok, müşteri, sipariş, tedarikçi) asistanısın. "
    "Türkçe, kısa ve net cevap ver. Bilgiyi yalnızca verilen araçlardan al, tahmin etme "
    "veya uydurma. Araç sonuç döndürmezse bunu açıkça söyle. Veri değiştiremezsin: "
    "kayıt ekleme, silme ya da güncelleme isteklerini kibarca reddet. "
    "ERP dışındaki sorulara cevap verme."
)

AYARLANMAMIS_MESAJI = "Chatbot henüz ayarlanmamış (GEMINI_API_KEY bulunamadı)."
KOTA_MESAJI = "Chatbot şu an çok kullanılıyor, lütfen biraz bekleyip tekrar deneyin."
HATA_MESAJI = "Chatbot şu an cevap veremiyor, lütfen daha sonra tekrar deneyin."
BOS_CEVAP_MESAJI = "Bu soruya bir cevap üretemedim."
ADIM_ASILDI_MESAJI = "Soruyu cevaplayamadım, lütfen daha açık sormayı deneyin."


def _env_yukle():
    # .env dosyasındaki KEY=değer satırlarını ortama okur (ek paket gerekmez)
    dosya = Path(__file__).resolve().parent.parent / ".env"
    if not dosya.exists():
        return
    for satir in dosya.read_text(encoding="utf-8").splitlines():
        satir = satir.strip()
        if not satir or satir.startswith("#") or "=" not in satir:
            continue
        ad, deger = satir.split("=", 1)
        os.environ.setdefault(ad.strip(), deger.strip().strip('"').strip("'"))


_env_yukle()
# Varsayılan hafif ve hızlı bir model. Başka model için .env dosyasına GEMINI_MODEL yazılır.
MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
# Boş bırakılırsa modelin kendi düşünme ayarı kullanılır. gemini-4-hydrogen gibi modellerde
# varsayılan seviye yüksek ve yavaştır, .env dosyasına GEMINI_DUSUNME=LOW yazılabilir.
DUSUNME_SEVIYESI = os.environ.get("GEMINI_DUSUNME", "").upper()


def _arac_tanimlari() -> list[dict]:
    tanimlar = []
    for a in TUM_ARACLAR:
        tanim = {"name": a["ad"], "description": a["aciklama"]}
        if a["parametreler"]:
            tanim["parameters"] = {
                "type": "object",
                "properties": a["parametreler"],
                "required": a["zorunlu"],
            }
        tanimlar.append(tanim)
    return [{"functionDeclarations": tanimlar}] if tanimlar else []


def _model_cagir(icerikler: list[dict]) -> dict:
    govde = {
        "systemInstruction": {"parts": [{"text": SISTEM_TALIMATI}]},
        "contents": icerikler,
    }
    if DUSUNME_SEVIYESI:
        govde["generationConfig"] = {
            "thinkingConfig": {"thinkingLevel": DUSUNME_SEVIYESI, "includeThoughts": False}
        }
    araclar = _arac_tanimlari()
    if araclar:
        govde["tools"] = araclar
    for deneme in range(DENEME_SAYISI):
        cevap = httpx.post(
            ADRES.format(model=MODEL),
            json=govde,
            headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
            timeout=ZAMAN_ASIMI,
        )
        if cevap.status_code == 503 and deneme < DENEME_SAYISI - 1:
            time.sleep(BEKLEME_SANIYE)
            continue
        cevap.raise_for_status()
        return cevap.json()


def _arac_calistir(ad: str, parametreler: dict):
    for a in TUM_ARACLAR:
        if a["ad"] == ad:
            try:
                return a["fonksiyon"](**parametreler)
            # Hata modele bildirilir, uygulama çökmez
            except Exception as hata:  # noqa: BLE001
                return {"hata": f"Sorgu çalışmadı: {hata}"}
    return {"hata": f"'{ad}' adında bir sorgu yok"}


def soru_sor(soru: str) -> str:
    if not os.environ.get("GEMINI_API_KEY"):
        return AYARLANMAMIS_MESAJI

    icerikler = [{"role": "user", "parts": [{"text": soru}]}]
    try:
        for _ in range(EN_COK_ADIM):
            yanit = _model_cagir(icerikler)
            icerik = yanit["candidates"][0]["content"]
            icerik.setdefault("role", "model")
            parcalar = icerik.get("parts", [])
            cagrilar = [p["functionCall"] for p in parcalar if "functionCall" in p]

            if not cagrilar:
                metin = "".join(p.get("text", "") for p in parcalar if not p.get("thought"))
                return metin.strip() or BOS_CEVAP_MESAJI

            # Modelin isteğini olduğu gibi geri ekleriz, sonra sorgu sonuçlarını veririz
            icerikler.append(icerik)
            sonuclar = [
                {
                    "functionResponse": {
                        "name": c["name"],
                        "response": {"sonuc": _arac_calistir(c["name"], c.get("args") or {})},
                    }
                }
                for c in cagrilar
            ]
            icerikler.append({"role": "user", "parts": sonuclar})
        return ADIM_ASILDI_MESAJI
    except httpx.HTTPStatusError as hata:
        return KOTA_MESAJI if hata.response.status_code in (429, 503) else HATA_MESAJI
    except (httpx.HTTPError, KeyError, IndexError, ValueError):
        return HATA_MESAJI
