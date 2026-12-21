"""Müşteri sorguları: chatbot bunları sadece okumak için kullanır, veri değiştirmez.

Nasıl yazılır: docs/chatbot.md dosyasındaki örneğe bakın.
Her sorgu fonksiyonu yazıldıktan sonra aşağıdaki ARACLAR listesine arac(...) ile eklenir.
"""

from app import database
from app.sorgular.temel import EN_COK_SATIR, arac, kucuk_harf


def musteri_ara(ad: str) -> list[dict]:
    aranan = kucuk_harf(ad.strip())
    with database.baglanti() as conn:
        satirlar = conn.execute(
            "SELECT id, ad, telefon, eposta FROM musteriler ORDER BY ad"
        ).fetchall()
    return [dict(s) for s in satirlar if aranan in kucuk_harf(s["ad"])][:EN_COK_SATIR]


def musteri_sayisi() -> dict:
    with database.baglanti() as conn:
        sayi = conn.execute("SELECT COUNT(*) AS sayi FROM musteriler").fetchone()["sayi"]
    return {"musteri_sayisi": sayi}


ARACLAR = [
    arac(
        "musteri_ara",
        "Adında verilen kelime geçen müşterileri telefon ve e-posta bilgisiyle getirir.",
        musteri_ara,
        {"ad": {"type": "string", "description": "Müşteri adı ya da adının bir kısmı"}},
        ["ad"],
    ),
    arac(
        "musteri_sayisi",
        "Kayıtlı toplam müşteri sayısını söyler.",
        musteri_sayisi,
        {},
    ),
]