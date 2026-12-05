from datetime import datetime

from fastapi import APIRouter, HTTPException

from app.models.siparis import (
    Siparis,
    SiparisDurumGuncelle,
    SiparisDurumu,
    SiparisOlustur,
)

router = APIRouter(prefix="/siparisler", tags=["Siparişler"])

# Veritabanı gelene kadar siparişleri geçici olarak bellekte tutuyoruz
siparisler: list[Siparis] = []


# Veri erişim fonksiyonları: veritabanına geçildiğinde yalnızca bu katman güncellenecek
def siparis_kaydet(yeni: SiparisOlustur) -> Siparis:
    siparis = Siparis(
        id=len(siparisler) + 1,
        durum="beklemede",
        tarih=datetime.now(),
        **yeni.model_dump(),
    )
    siparisler.append(siparis)
    return siparis


def siparisleri_getir() -> list[Siparis]:
    return siparisler


def siparis_id_ile_getir(siparis_id: int) -> Siparis | None:
    for siparis in siparisler:
        if siparis.id == siparis_id:
            return siparis
    return None


def siparis_durumunu_degistir(siparis_id: int, yeni_durum: SiparisDurumu) -> Siparis | None:
    siparis = siparis_id_ile_getir(siparis_id)
    if siparis is None:
        return None
    siparis.durum = yeni_durum
    return siparis


def _siparis_bul_veya_404(siparis: Siparis | None) -> Siparis:
    if siparis is None:
        raise HTTPException(status_code=404, detail="Sipariş bulunamadı")
    return siparis


@router.post("/", response_model=Siparis, status_code=201)
def siparis_olustur(yeni: SiparisOlustur):
    return siparis_kaydet(yeni)


@router.get("/", response_model=list[Siparis])
def siparisleri_listele():
    return siparisleri_getir()


@router.get("/{id}", response_model=Siparis)
def siparis_getir(id: int):
    return _siparis_bul_veya_404(siparis_id_ile_getir(id))


@router.put("/{id}", response_model=Siparis)
def siparis_durum_guncelle(id: int, guncelleme: SiparisDurumGuncelle):
    return _siparis_bul_veya_404(siparis_durumunu_degistir(id, guncelleme.durum))


@router.delete("/{id}", response_model=Siparis)
def siparis_iptal_et(id: int):
    return _siparis_bul_veya_404(siparis_durumunu_degistir(id, "iptal"))
