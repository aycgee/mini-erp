"""Stok sorguları: chatbot bunları sadece okumak için kullanır, veri değiştirmez."""

from app import database
from app.sorgular.temel import EN_COK_SATIR, arac, kucuk_harf


def dusuk_stoktaki_urunler(esik: int = 5) -> list[dict]:
    with database.baglanti() as conn:
        satirlar = conn.execute(
            "SELECT id, ad, fiyat, stok_adedi FROM urunler "
            "WHERE stok_adedi <= ? ORDER BY stok_adedi, ad LIMIT ?",
            (esik, EN_COK_SATIR),
        ).fetchall()
    return [dict(s) for s in satirlar]


def _urun_ara(conn, urun_adi: str) -> list[dict]:
    aranan = kucuk_harf(urun_adi.strip())
    satirlar = conn.execute("SELECT id, ad, fiyat, stok_adedi FROM urunler ORDER BY ad").fetchall()
    return [dict(s) for s in satirlar if aranan in kucuk_harf(s["ad"])][:EN_COK_SATIR]


def urun_stogu(urun_adi: str) -> list[dict]:
    with database.baglanti() as conn:
        return _urun_ara(conn, urun_adi)


def son_stok_hareketleri(urun_adi: str, adet: int = 10) -> list[dict]:
    adet = max(1, min(adet, EN_COK_SATIR))
    with database.baglanti() as conn:
        bulunanlar = _urun_ara(conn, urun_adi)
        if not bulunanlar:
            return []
        urun = bulunanlar[0]
        satirlar = conn.execute(
            "SELECT degisim, yeni_stok, tarih FROM stok_hareketleri "
            "WHERE urun_id = ? ORDER BY id DESC LIMIT ?",
            (urun["id"], adet),
        ).fetchall()
    return [{"urun": urun["ad"], **dict(s)} for s in satirlar]


ARACLAR = [
    arac(
        "dusuk_stoktaki_urunler",
        "Stoğu belirli bir sayıya eşit ya da altında olan ürünleri listeler.",
        dusuk_stoktaki_urunler,
        {"esik": {"type": "integer", "description": "Bu sayı ve altındaki stoklar listelenir, varsayılan 5"}},
    ),
    arac(
        "urun_stogu",
        "Adında verilen kelime geçen ürünlerin fiyat ve stok adedini getirir.",
        urun_stogu,
        {"urun_adi": {"type": "string", "description": "Ürün adı ya da adının bir kısmı"}},
        ["urun_adi"],
    ),
    arac(
        "son_stok_hareketleri",
        "Bir ürünün son stok giriş ve çıkışlarını getirir.",
        son_stok_hareketleri,
        {
            "urun_adi": {"type": "string", "description": "Ürün adı ya da adının bir kısmı"},
            "adet": {"type": "integer", "description": "Kaç hareket getirileceği, varsayılan 10"},
        },
        ["urun_adi"],
    ),
]
