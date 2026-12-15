from fastapi import APIRouter

from app import database
from app.models.tedarikci import Tedarikci, TedarikciOlustur

router = APIRouter(prefix="/tedarikciler", tags=["Tedarikçiler"])


# --- Veri erişim fonksiyonları ---
# Veritabanıyla sadece bu fonksiyonlar konuşur, endpoint'ler bunları çağırır.


def _satirdan_tedarikci(satir) -> Tedarikci:
    return Tedarikci(**dict(satir))


def kayit_ekle(yeni: TedarikciOlustur) -> Tedarikci:
    with database.baglanti() as conn:
        imlec = conn.execute(
            "INSERT INTO tedarikciler (ad, telefon, eposta, adres) VALUES (?, ?, ?, ?)",
            (yeni.ad, yeni.telefon, yeni.eposta, yeni.adres),
        )
        tedarikci_id = imlec.lastrowid
    return Tedarikci(id=tedarikci_id, **yeni.model_dump())


def kayitlari_listele() -> list[Tedarikci]:
    with database.baglanti() as conn:
        satirlar = conn.execute("SELECT * FROM tedarikciler ORDER BY id").fetchall()
    return [_satirdan_tedarikci(satir) for satir in satirlar]


def id_ile_getir(tedarikci_id: int) -> Tedarikci | None:
    with database.baglanti() as conn:
        satir = conn.execute("SELECT * FROM tedarikciler WHERE id = ?", (tedarikci_id,)).fetchone()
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
