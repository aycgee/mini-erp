"""Sipariş sorguları: chatbot bunları sadece okumak için kullanır, veri değiştirmez."""

from app import database
from app.sorgular.temel import EN_COK_SATIR, arac, kucuk_harf

_SIPARIS_SORGU = (
    "SELECT s.id, m.ad AS musteri_adi, u.ad AS urun_adi, s.adet, s.durum, s.tarih "
    "FROM siparisler s "
    "LEFT JOIN musteriler m ON s.musteri_id = m.id "
    "LEFT JOIN urunler u ON s.urun_id = u.id"
)


def bekleyen_siparisler() -> list[dict]:
    """Durumu beklemede olan siparişleri müşteri adı ve ürün adıyla getirir."""
    with database.baglanti() as conn:
        satirlar = conn.execute(
            f"{_SIPARIS_SORGU} WHERE s.durum = ? ORDER BY s.id LIMIT ?",
            ("beklemede", EN_COK_SATIR),
        ).fetchall()
    return [dict(s) for s in satirlar]


def musterinin_siparisleri(musteri_adi: str) -> list[dict]:
    """Adında verilen kelime geçen müşterinin siparişlerini getirir."""
    aranan = kucuk_harf(musteri_adi.strip())
    if not aranan:
        return []
    with database.baglanti() as conn:
        satirlar = conn.execute(f"{_SIPARIS_SORGU} ORDER BY s.id DESC").fetchall()
    return [
        dict(s)
        for s in satirlar
        if s["musteri_adi"] and aranan in kucuk_harf(s["musteri_adi"])
    ][:EN_COK_SATIR]


def siparis_durum_ozeti() -> dict[str, int]:
    """Beklemede, onaylandı ve iptal durumlarındaki sipariş sayılarını verir."""
    ozet = {"beklemede": 0, "onaylandı": 0, "iptal": 0}
    with database.baglanti() as conn:
        satirlar = conn.execute(
            "SELECT durum, COUNT(*) AS sayi FROM siparisler GROUP BY durum"
        ).fetchall()
    for satir in satirlar:
        ozet[satir["durum"]] = satir["sayi"]
    return ozet


ARACLAR = [
    arac(
        "bekleyen_siparisler",
        "Durumu beklemede olan siparişleri müşteri adı ve ürün adıyla birlikte listeler.",
        bekleyen_siparisler,
    ),
    arac(
        "musterinin_siparisleri",
        "Adında verilen kelime geçen müşterinin siparişlerini ürün adı, adet ve durum bilgisiyle getirir.",
        musterinin_siparisleri,
        {"musteri_adi": {"type": "string", "description": "Müşteri adı ya da adının bir kısmı"}},
        ["musteri_adi"],
    ),
    arac(
        "siparis_durum_ozeti",
        "Beklemede, onaylandı ve iptal durumlarındaki toplam sipariş sayılarını özet olarak verir.",
        siparis_durum_ozeti,
    ),
]
