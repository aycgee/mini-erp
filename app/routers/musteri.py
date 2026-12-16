import sqlite3

from fastapi import APIRouter, HTTPException

from app import database
from app.models.musteri import Musteri, MusteriOlustur

router = APIRouter(prefix="/musteriler", tags=["Müşteriler"])

# Hata mesajları tek yerde durur, tekrar yazılmaz
MUSTERI_BULUNAMADI = "Müşteri bulunamadı"
EPOSTA_ZATEN_KAYITLI = "Bu e-posta ile kayıtlı bir müşteri zaten var"
EPOSTA_BASKA_MUSTERIDE = "Bu e-posta başka bir müşteride kayıtlı"
SIPARISI_OLAN_MUSTERI = "Siparişi olan müşteri silinemez"


# --- Veri erişim fonksiyonları ---
# Müşteriler SQLite'ta tutulur. Endpoint'ler sadece bu fonksiyonları çağırır.


def _satirdan_musteri(satir) -> Musteri:
    return Musteri(**dict(satir))


def kayit_ekle(yeni: MusteriOlustur) -> Musteri:
    try:
        with database.baglanti() as conn:
            imlec = conn.execute(
                "INSERT INTO musteriler (ad, telefon, eposta, adres) VALUES (?, ?, ?, ?)",
                (yeni.ad, yeni.telefon, yeni.eposta, yeni.adres),
            )
            musteri_id = imlec.lastrowid
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail=EPOSTA_ZATEN_KAYITLI)
    return Musteri(id=musteri_id, **yeni.model_dump())


def kayitlari_listele() -> list[Musteri]:
    with database.baglanti() as conn:
        satirlar = conn.execute("SELECT * FROM musteriler ORDER BY id").fetchall()
    return [_satirdan_musteri(satir) for satir in satirlar]


def id_ile_getir(musteri_id: int) -> Musteri | None:
    with database.baglanti() as conn:
        satir = conn.execute("SELECT * FROM musteriler WHERE id = ?", (musteri_id,)).fetchone()
    return _satirdan_musteri(satir) if satir is not None else None


def eposta_ile_getir(eposta: str) -> Musteri | None:
    # Tabloda e-posta büyük/küçük harfe duyarsız karşılaştırılır
    with database.baglanti() as conn:
        satir = conn.execute("SELECT * FROM musteriler WHERE eposta = ?", (eposta,)).fetchone()
    return _satirdan_musteri(satir) if satir is not None else None


def kayit_guncelle(musteri_id: int, yeni: MusteriOlustur) -> Musteri:
    # Id değişmez, sadece diğer alanlar güncellenir
    with database.baglanti() as conn:
        conn.execute(
            "UPDATE musteriler SET ad = ?, telefon = ?, eposta = ?, adres = ? WHERE id = ?",
            (yeni.ad, yeni.telefon, yeni.eposta, yeni.adres, musteri_id),
        )
    return Musteri(id=musteri_id, **yeni.model_dump())


def kayit_sil(musteri_id: int) -> None:
    with database.baglanti() as conn:
        conn.execute("DELETE FROM musteriler WHERE id = ?", (musteri_id,))


def siparisi_var_mi(musteri_id: int) -> bool:
    with database.baglanti() as conn:
        satir = conn.execute("SELECT 1 FROM siparisler WHERE musteri_id = ?", (musteri_id,)).fetchone()
    return satir is not None


def sifirla():
    """Testlerde müşterileri silip id sayacını başa almak için."""
    with database.baglanti() as conn:
        conn.execute("DELETE FROM musteriler")
        conn.execute("DELETE FROM sqlite_sequence WHERE name = 'musteriler'")


# --- Endpoint'ler ---


@router.post("/", response_model=Musteri, status_code=201)
def musteri_ekle(yeni: MusteriOlustur):
    if eposta_ile_getir(yeni.eposta) is not None:
        raise HTTPException(status_code=409, detail=EPOSTA_ZATEN_KAYITLI)
    return kayit_ekle(yeni)


@router.get("/", response_model=list[Musteri])
def musterileri_listele():
    return kayitlari_listele()


@router.get("/{musteri_id}", response_model=Musteri)
def musteri_getir(musteri_id: int):
    musteri = id_ile_getir(musteri_id)
    if musteri is None:
        raise HTTPException(status_code=404, detail=MUSTERI_BULUNAMADI)
    return musteri


@router.put("/{musteri_id}", response_model=Musteri)
def musteri_guncelle(musteri_id: int, yeni: MusteriOlustur):
    if id_ile_getir(musteri_id) is None:
        raise HTTPException(status_code=404, detail=MUSTERI_BULUNAMADI)
    ayni_eposta = eposta_ile_getir(yeni.eposta)
    if ayni_eposta is not None and ayni_eposta.id != musteri_id:
        raise HTTPException(status_code=409, detail=EPOSTA_BASKA_MUSTERIDE)
    return kayit_guncelle(musteri_id, yeni)


@router.delete("/{musteri_id}", status_code=204)
def musteri_sil(musteri_id: int):
    if id_ile_getir(musteri_id) is None:
        raise HTTPException(status_code=404, detail=MUSTERI_BULUNAMADI)
    if siparisi_var_mi(musteri_id):
        raise HTTPException(status_code=409, detail=SIPARISI_OLAN_MUSTERI)
    kayit_sil(musteri_id)