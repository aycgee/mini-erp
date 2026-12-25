from fastapi import APIRouter, HTTPException

from app import kisi_kayitlari
from app.models.tedarikci import Tedarikci, TedarikciOlustur
from app.routers.yanitlar import BULUNAMADI, CAKISMA

router = APIRouter(prefix="/tedarikciler", tags=["Tedarikçiler"])


TEDARIKCI_BULUNAMADI = "Tedarikçi bulunamadı"


# --- Veri erişim fonksiyonları ---
# Veritabanıyla sadece bu fonksiyonlar konuşur, endpoint'ler bunları çağırır.


def kayit_ekle(yeni: TedarikciOlustur) -> Tedarikci:
    return kisi_kayitlari.kayit_ekle(
        "tedarikciler",
        yeni,
        Tedarikci,
        "Bu e-posta ile kayıtlı bir tedarikçi zaten var",
    )


def kayitlari_listele() -> list[Tedarikci]:
    return kisi_kayitlari.kayitlari_listele("tedarikciler", Tedarikci)


def id_ile_getir(tedarikci_id: int) -> Tedarikci | None:
    return kisi_kayitlari.id_ile_getir("tedarikciler", tedarikci_id, Tedarikci)


def eposta_ile_getir(eposta: str) -> Tedarikci | None:
    return kisi_kayitlari.eposta_ile_getir("tedarikciler", eposta, Tedarikci)


def kayit_guncelle(tedarikci_id: int, yeni: TedarikciOlustur) -> Tedarikci:
    return kisi_kayitlari.kayit_guncelle("tedarikciler", tedarikci_id, yeni, Tedarikci)


def kayit_sil(tedarikci_id: int) -> None:
    kisi_kayitlari.kayit_sil("tedarikciler", tedarikci_id)


# --- Endpoint'ler ---


@router.post("/", response_model=Tedarikci, status_code=201, responses={409: CAKISMA})
def tedarikci_ekle(yeni: TedarikciOlustur):
    if eposta_ile_getir(yeni.eposta) is not None:
        raise HTTPException(status_code=409, detail="Bu e-posta ile kayıtlı bir tedarikçi zaten var")
    return kayit_ekle(yeni)


@router.get("/", response_model=list[Tedarikci])
def tedarikcileri_listele():
    return kayitlari_listele()


@router.get("/{tedarikci_id}", response_model=Tedarikci, responses={404: BULUNAMADI})
def tedarikci_getir(tedarikci_id: int):
    tedarikci = id_ile_getir(tedarikci_id)
    if tedarikci is None:
        raise HTTPException(status_code=404, detail=TEDARIKCI_BULUNAMADI)
    return tedarikci


@router.put("/{tedarikci_id}", response_model=Tedarikci, responses={404: BULUNAMADI, 409: CAKISMA})
def tedarikci_guncelle(tedarikci_id: int, yeni: TedarikciOlustur):
    if id_ile_getir(tedarikci_id) is None:
        raise HTTPException(status_code=404, detail=TEDARIKCI_BULUNAMADI)
    ayni_eposta = eposta_ile_getir(yeni.eposta)
    if ayni_eposta is not None and ayni_eposta.id != tedarikci_id:
        raise HTTPException(status_code=409, detail="Bu e-posta başka bir tedarikçide kayıtlı")
    return kayit_guncelle(tedarikci_id, yeni)


@router.delete("/{tedarikci_id}", status_code=204, responses={404: BULUNAMADI})
def tedarikci_sil(tedarikci_id: int):
    if id_ile_getir(tedarikci_id) is None:
        raise HTTPException(status_code=404, detail=TEDARIKCI_BULUNAMADI)
    kayit_sil(tedarikci_id)
