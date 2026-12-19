"""Chatbot sorgularının ortak yardımcıları.

Her modül (stok, müşteri, sipariş, tedarikçi) kendi dosyasında sorgu fonksiyonları
yazar ve bunları dosyanın sonundaki ARACLAR listesine ekler. Ayrıntılar: docs/chatbot.md
"""

# Chatbot'a bir seferde en fazla bu kadar satır döndürülür
EN_COK_SATIR = 20


def kucuk_harf(metin: str) -> str:
    # Türkçe harfler için: Python'un lower() fonksiyonu "İ" ve "I" harflerini yanlış çevirir
    return metin.replace("İ", "i").replace("I", "ı").lower()


def arac(ad, aciklama, fonksiyon, parametreler=None, zorunlu=None):
    """Chatbot'un çağırabileceği bir sorguyu tanımlar.

    ad:          sorgunun kısa, boşluksuz adı (ör. "dusuk_stoktaki_urunler")
    aciklama:    yapay zekanın ne zaman kullanacağını anlaması için tek cümle
    fonksiyon:   gerçek Python fonksiyonu (sadece okuma yapar, veri değiştirmez)
    parametreler: {"esik": {"type": "integer", "description": "..."}} biçiminde sözlük
    zorunlu:     zorunlu parametre adlarının listesi
    """
    return {
        "ad": ad,
        "aciklama": aciklama,
        "fonksiyon": fonksiyon,
        "parametreler": parametreler or {},
        "zorunlu": zorunlu or [],
    }
