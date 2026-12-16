import sqlite3

from fastapi import APIRouter, HTTPException

from app import database
from app.models.tedarikci import Tedarikci, TedarikciOlustur

router = APIRouter(prefix="/tedarikciler", tags=["Tedarikçiler"])


# --- Veri erişim fonksiyonları ---
# Veritabanıyla sadece bu fonksiyonlar konuşur, endpoint'ler bunları çağırır.


def _satirdan_tedarikci(satir) -> Tedarikci:
    return Tedarikci(**dict(satir))


def kayit_ekle(yeni: TedarikciOlustur) -> Tedarikci:
    try:
        with database.baglanti() as conn:
            imlec = conn.execute(
                "INSERT INTO tedarikciler (ad, telefon, eposta, adres) VALUES (?, ?, ?, ?)",
                (yeni.ad, yeni.telefon, yeni.eposta, yeni.adres),
            )
            tedarikci_id = imlec.lastrowid
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Bu e-posta ile kayıtlı bir tedarikçi zaten var")
    return Tedarikci(id=tedarikci_id, **yeni.model_dump())


def kayitlari_listele() -> list[Tedarikci]:
    with database.baglanti() as conn:
        satirlar = conn.execute("SELECT * FROM tedarikciler ORDER BY id").fetchall()
    return [_satirdan_tedarikci(satir) for satir in satirlar]


def id_ile_getir(tedarikci_id: int) -> Tedarikci | None:
    with database.baglanti() as conn:
        satir = conn.execute("SELECT * FROM tedarikciler WHERE id = ?", (tedarikci_id,)).fetchone()
    return _satirdan_tedarikci(satir) if satir is not None else None


def eposta_ile_getir(eposta: str) -> Tedarikci | None:
    # Tabloda e-posta büyük/küçük harfe duyarsız karşılaştırılır
    with database.baglanti() as conn:
        satir = conn.execute("SELECT * FROM tedarikciler WHERE eposta = ?", (eposta,)).fetchone()
    return _satirdan_tedarikci(satir) if satir is not None else None


def kayit_guncelle(tedarikci_id: int, yeni: TedarikciOlustur) -> Tedarikci:
    # Id değişmez, sadece diğer alanlar güncellenir
    with database.baglanti() as conn:
        conn.execute(
            "UPDATE tedarikciler SET ad = ?, telefon = ?, eposta = ?, adres = ? WHERE id = ?",
            (yeni.ad, yeni.telefon, yeni.eposta, yeni.adres, tedarikci_id),
        )
    return Tedarikci(id=tedarikci_id, **yeni.model_dump())


def kayit_sil(tedarikci_id: int) -> None:
    with database.baglanti() as conn:
        conn.execute("DELETE FROM tedarikciler WHERE id = ?", (tedarikci_id,))


# --- Endpoint'ler ---


@router.post("/", response_model=Tedarikci, status_code=201)
def tedarikci_ekle(yeni: TedarikciOlustur):
    if eposta_ile_getir(yeni.eposta) is not None:
        raise HTTPException(status_code=409, detail="Bu e-posta ile kayıtlı bir tedarikçi zaten var")
    return kayit_ekle(yeni)


@router.get("/", response_model=list[Tedarikci])
def tedarikcileri_listele():
    return kayitlari_listele()


@router.get("/{tedarikci_id}", response_model=Tedarikci)
def tedarikci_getir(tedarikci_id: int):
    tedarikci = id_ile_getir(tedarikci_id)
    if tedarikci is None:
        raise HTTPException(status_code=404, detail="Tedarikçi bulunamadı")
    return tedarikci


@router.put("/{tedarikci_id}", response_model=Tedarikci)
def tedarikci_guncelle(tedarikci_id: int, yeni: TedarikciOlustur):
    if id_ile_getir(tedarikci_id) is None:
        raise HTTPException(status_code=404, detail="Tedarikçi bulunamadı")
    ayni_eposta = eposta_ile_getir(yeni.eposta)
    if ayni_eposta is not None and ayni_eposta.id != tedarikci_id:
        raise HTTPException(status_code=409, detail="Bu e-posta başka bir tedarikçide kayıtlı")
    return kayit_guncelle(tedarikci_id, yeni)


@router.delete("/{tedarikci_id}", status_code=204)
def tedarikci_sil(tedarikci_id: int):
    if id_ile_getir(tedarikci_id) is None:
        raise HTTPException(status_code=404, detail="Tedarikçi bulunamadı")
    kayit_sil(tedarikci_id)
