"""Tedarikçi sorguları: chatbot bunları sadece okumak için kullanır, veri değiştirmez."""

from app import database
from app.sorgular.temel import EN_COK_SATIR, arac, kucuk_harf


def tedarikci_ara(ad: str) -> list[dict]:
    aranan = kucuk_harf(ad.strip())
    with database.baglanti() as conn:
        satirlar = conn.execute(
            "SELECT id, ad, telefon, eposta FROM tedarikciler ORDER BY ad"
        ).fetchall()
    return [dict(s) for s in satirlar if aranan in kucuk_harf(s["ad"])][:EN_COK_SATIR]


def tedarikci_sayisi() -> dict:
    with database.baglanti() as conn:
        sayi = conn.execute("SELECT COUNT(*) AS sayi FROM tedarikciler").fetchone()["sayi"]
    return {"tedarikci_sayisi": sayi}


ARACLAR = [
    arac(
        "tedarikci_ara",
        "Adında verilen kelime geçen tedarikçileri telefon ve e-posta bilgisiyle getirir.",
        tedarikci_ara,
        {"ad": {"type": "string", "description": "Tedarikçi adı ya da adının bir kısmı"}},
        ["ad"],
    ),
    arac(
        "tedarikci_sayisi",
        "Kayıtlı toplam tedarikçi sayısını söyler.",
        tedarikci_sayisi,
    ),
]
