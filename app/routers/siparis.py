from datetime import datetime

from fastapi import APIRouter, HTTPException

from app import database
from app.models.siparis import Siparis, SiparisOlustur
from app.routers import musteri
from app.routers.urunler import stok_dus

router = APIRouter(prefix="/siparisler", tags=["Siparişler"])


# --- Veri erişim fonksiyonları ---
# Siparişler SQLite'ta tutulur. Endpoint'ler sadece bu fonksiyonları çağırır.


def _satirdan_siparis(satir) -> Siparis:
    return Siparis(**dict(satir))


def kayit_ekle(yeni: SiparisOlustur) -> Siparis:
    if musteri.id_ile_getir(yeni.musteri_id) is None:
        raise HTTPException(status_code=404, detail="Müşteri bulunamadı")

    tarih = datetime.now().isoformat()
    durum = "beklemede"

    with database.baglanti() as conn:
        stok_dus(conn, yeni.urun_id, yeni.adet)
        imlec = conn.execute(
            "INSERT INTO siparisler (musteri_id, urun_id, adet, durum, tarih) VALUES (?, ?, ?, ?, ?)",
            (yeni.musteri_id, yeni.urun_id, yeni.adet, durum, tarih),
        )
        siparis_id = imlec.lastrowid

    return Siparis(
        id=siparis_id,
        musteri_id=yeni.musteri_id,
        urun_id=yeni.urun_id,
        adet=yeni.adet,
        durum=durum,
        tarih=tarih,
    )


def kayitlari_listele() -> list[Siparis]:
    with database.baglanti() as conn:
        satirlar = conn.execute("SELECT * FROM siparisler ORDER BY id").fetchall()
    return [_satirdan_siparis(satir) for satir in satirlar]


def id_ile_getir(siparis_id: int) -> Siparis | None:
    with database.baglanti() as conn:
        satir = conn.execute("SELECT * FROM siparisler WHERE id = ?", (siparis_id,)).fetchone()
    return _satirdan_siparis(satir) if satir is not None else None


# --- Endpoint'ler ---


@router.post("/", response_model=Siparis, status_code=201)
def siparis_olustur(yeni: SiparisOlustur):
    return kayit_ekle(yeni)


@router.get("/", response_model=list[Siparis])
def siparisleri_listele():
    return kayitlari_listele()


@router.get("/{siparis_id}", response_model=Siparis)
def siparis_getir(siparis_id: int):
    siparis = id_ile_getir(siparis_id)
    if siparis is None:
        raise HTTPException(status_code=404, detail="Sipariş bulunamadı")
    return siparis
