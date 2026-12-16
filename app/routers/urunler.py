from fastapi import APIRouter, HTTPException

from app.database import baglanti
from app.models.urun import StokHareketi, Urun, UrunOlustur

router = APIRouter(prefix="/urunler", tags=["Ürünler"])


@router.post("/", response_model=Urun, status_code=201)
def urun_ekle(yeni: UrunOlustur):
    with baglanti() as conn:
        sonuc = conn.execute(
            "INSERT INTO urunler (ad, fiyat, stok_adedi) VALUES (?, ?, ?)",
            (yeni.ad, yeni.fiyat, yeni.stok_adedi),
        )
    return Urun(id=sonuc.lastrowid, **yeni.model_dump())


@router.get("/", response_model=list[Urun])
def urunleri_listele():
    with baglanti() as conn:
        satirlar = conn.execute("SELECT * FROM urunler").fetchall()
    return [dict(satir) for satir in satirlar]

@router.get("/dusuk-stok", response_model=list[Urun])
def dusuk_stok_listele(esik: int = 5):
    with baglanti() as conn:
        satirlar = conn.execute("SELECT * FROM urunler WHERE stok_adedi <= ?", (esik,)).fetchall()
    return [dict(satir) for satir in satirlar]


@router.post("/{urun_id}/stok", response_model=Urun)
def stok_hareketi(urun_id: int, hareket: StokHareketi):
    if hareket.miktar == 0:
        raise HTTPException(status_code=400, detail="Miktar sıfır olamaz")
    with baglanti() as conn:
        if hareket.miktar < 0:
            stok_dus(conn, urun_id, -hareket.miktar)
        else:
            conn.execute(
                "UPDATE urunler SET stok_adedi = stok_adedi + ? WHERE id = ?",
                (hareket.miktar, urun_id),
            )
    return urun_getir(urun_id)

@router.get("/{urun_id}", response_model=Urun)
def urun_getir(urun_id: int):
    with baglanti() as conn:
        satir = conn.execute("SELECT * FROM urunler WHERE id = ?", (urun_id,)).fetchone()
    if satir is None:
        raise HTTPException(status_code=404, detail="Ürün bulunamadı")
    return dict(satir)


@router.put("/{urun_id}", response_model=Urun)
def urun_guncelle(urun_id: int, yeni: UrunOlustur):
    with baglanti() as conn:
        sonuc = conn.execute(
            "UPDATE urunler SET ad = ?, fiyat = ?, stok_adedi = ? WHERE id = ?",
            (yeni.ad, yeni.fiyat, yeni.stok_adedi, urun_id),
        )
    if sonuc.rowcount == 0:
        raise HTTPException(status_code=404, detail="Ürün bulunamadı")
    return Urun(id=urun_id, **yeni.model_dump())


@router.delete("/{urun_id}", status_code=204)
def urun_sil(urun_id: int):
    with baglanti() as conn:
        # Siparişi olan ürün silinirse iptalde stok geri eklenemez
        if conn.execute("SELECT 1 FROM siparisler WHERE urun_id = ?", (urun_id,)).fetchone():
            raise HTTPException(status_code=409, detail="Siparişi olan ürün silinemez")
        sonuc = conn.execute("DELETE FROM urunler WHERE id = ?", (urun_id,))
    if sonuc.rowcount == 0:
        raise HTTPException(status_code=404, detail="Ürün bulunamadı")

def stok_dus(conn, urun_id: int, adet: int):
    # Sipariş modülü kullanacak: stok yeterliyse düşer, değilse hata verir
    if adet <= 0:
        raise HTTPException(status_code=400, detail="Adet sıfırdan büyük olmalı")
    sonuc = conn.execute(
        "UPDATE urunler SET stok_adedi = stok_adedi - ? WHERE id = ? AND stok_adedi >= ?",
        (adet, urun_id, adet),
    )
    if sonuc.rowcount == 0:
        satir = conn.execute("SELECT id FROM urunler WHERE id = ?", (urun_id,)).fetchone()
        if satir is None:
            raise HTTPException(status_code=404, detail="Ürün bulunamadı")
        raise HTTPException(status_code=400, detail="Yetersiz stok")        