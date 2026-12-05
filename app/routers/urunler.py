from fastapi import APIRouter, HTTPException

from app.models.urun import Urun, UrunOlustur

router = APIRouter(prefix="/urunler", tags=["Ürünler"])

# Veritabanı gelene kadar ürünleri geçici olarak bellekte tutuyoruz
urunler: list[Urun] = []


def _sira_bul(urun_id: int) -> int:
    # Verilen id'ye sahip ürünün listedeki yerini bulur, yoksa 404 döner
    for sira, urun in enumerate(urunler):
        if urun.id == urun_id:
            return sira
    raise HTTPException(status_code=404, detail="Ürün bulunamadı")


@router.post("/", response_model=Urun, status_code=201)
def urun_ekle(yeni: UrunOlustur):
    # En büyük id'nin bir fazlasını veriyoruz, silinen ürün olsa da id çakışmaz
    yeni_id = max((u.id for u in urunler), default=0) + 1
    urun = Urun(id=yeni_id, **yeni.model_dump())
    urunler.append(urun)
    return urun


@router.get("/", response_model=list[Urun])
def urunleri_listele():
    return urunler


@router.get("/{urun_id}", response_model=Urun)
def urun_getir(urun_id: int):
    return urunler[_sira_bul(urun_id)]


@router.put("/{urun_id}", response_model=Urun)
def urun_guncelle(urun_id: int, yeni: UrunOlustur):
    sira = _sira_bul(urun_id)
    guncel = Urun(id=urun_id, **yeni.model_dump())
    urunler[sira] = guncel
    return guncel


@router.delete("/{urun_id}", status_code=204)
def urun_sil(urun_id: int):
    urunler.pop(_sira_bul(urun_id))