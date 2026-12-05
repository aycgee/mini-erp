from fastapi import APIRouter, HTTPException

from app.models.musteri import Musteri, MusteriOlustur

router = APIRouter(prefix="/musteriler", tags=["Müşteriler"])

# Veritabanı gelene kadar müşterileri geçici olarak bellekte tutuyoruz
musteriler: list[Musteri] = []
sonraki_id = 1


# --- Veri erişim fonksiyonları ---
# Veritabanına geçilince sadece bu fonksiyonlar değişecek, endpoint'lere dokunulmayacak.


def kayit_ekle(yeni: MusteriOlustur) -> Musteri:
    global sonraki_id
    musteri = Musteri(id=sonraki_id, **yeni.model_dump())
    sonraki_id += 1
    musteriler.append(musteri)
    return musteri


def kayitlari_listele() -> list[Musteri]:
    return musteriler


def id_ile_getir(musteri_id: int) -> Musteri | None:
    for musteri in musteriler:
        if musteri.id == musteri_id:
            return musteri
    return None


def eposta_ile_getir(eposta: str) -> Musteri | None:
    for musteri in musteriler:
        if musteri.eposta.lower() == eposta.lower():
            return musteri
    return None


def kayit_guncelle(musteri_id: int, yeni: MusteriOlustur) -> Musteri:
    # Id değişmez, sadece diğer alanlar güncellenir
    guncel = Musteri(id=musteri_id, **yeni.model_dump())
    for sira, musteri in enumerate(musteriler):
        if musteri.id == musteri_id:
            musteriler[sira] = guncel
    return guncel


def kayit_sil(musteri_id: int) -> None:
    for sira, musteri in enumerate(musteriler):
        if musteri.id == musteri_id:
            del musteriler[sira]
            return


def sifirla():
    """Testlerde listeyi ve id sayacını başa almak için."""
    global sonraki_id
    musteriler.clear()
    sonraki_id = 1


# --- Endpoint'ler ---


@router.post("/", response_model=Musteri, status_code=201)
def musteri_ekle(yeni: MusteriOlustur):
    if eposta_ile_getir(yeni.eposta) is not None:
        raise HTTPException(status_code=409, detail="Bu e-posta ile kayıtlı bir müşteri zaten var")
    return kayit_ekle(yeni)


@router.get("/", response_model=list[Musteri])
def musterileri_listele():
    return kayitlari_listele()


@router.get("/{musteri_id}", response_model=Musteri)
def musteri_getir(musteri_id: int):
    musteri = id_ile_getir(musteri_id)
    if musteri is None:
        raise HTTPException(status_code=404, detail="Müşteri bulunamadı")
    return musteri


@router.put("/{musteri_id}", response_model=Musteri)
def musteri_guncelle(musteri_id: int, yeni: MusteriOlustur):
    if id_ile_getir(musteri_id) is None:
        raise HTTPException(status_code=404, detail="Müşteri bulunamadı")
    ayni_eposta = eposta_ile_getir(yeni.eposta)
    if ayni_eposta is not None and ayni_eposta.id != musteri_id:
        raise HTTPException(status_code=409, detail="Bu e-posta başka bir müşteride kayıtlı")
    return kayit_guncelle(musteri_id, yeni)


@router.delete("/{musteri_id}", status_code=204)
def musteri_sil(musteri_id: int):
    if id_ile_getir(musteri_id) is None:
        raise HTTPException(status_code=404, detail="Müşteri bulunamadı")
    kayit_sil(musteri_id)