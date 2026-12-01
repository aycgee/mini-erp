
from fastapi import APIRouter

from app.models.musteri import Musteri, MusteriOlustur

router = APIRouter(prefix="/musteriler", tags=["Müşteriler"])

# Veritabanı gelene kadar müşterileri geçici olarak bellekte tutuyoruz
musteriler: list[Musteri] = []


@router.post("/", response_model=Musteri, status_code=201)
def musteri_ekle(yeni: MusteriOlustur):
    musteri = Musteri(id=len(musteriler) + 1, **yeni.model_dump())
    musteriler.append(musteri)
    return musteri


@router.get("/", response_model=list[Musteri])
def musterileri_listele():
    return musteriler 