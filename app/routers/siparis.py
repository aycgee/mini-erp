from datetime import datetime

from fastapi import APIRouter, HTTPException

from app import database
from app.models.siparis import Siparis, SiparisDurumGuncelle, SiparisDurumu, SiparisOlustur
from app.routers import musteri
from app.routers.urunler import stok_dus
from app.routers.yanitlar import BULUNAMADI, GECERSIZ_ISTEK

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


def durumu_degistir(siparis_id: int, yeni_durum: SiparisDurumu) -> Siparis | None:
    # Durum değişikliği ve stok iadesi aynı veritabanı işleminde yapılır
    with database.baglanti() as conn:
        sonuc = conn.execute(
            "UPDATE siparisler SET durum = ? WHERE id = ? AND durum != 'iptal'",
            (yeni_durum, siparis_id),
        )
        if sonuc.rowcount and yeni_durum == "iptal":
            conn.execute(
                "UPDATE urunler SET stok_adedi = stok_adedi + "
                "(SELECT adet FROM siparisler WHERE id = ?) "
                "WHERE id = (SELECT urun_id FROM siparisler WHERE id = ?)",
                (siparis_id, siparis_id),
            )

    siparis = id_ile_getir(siparis_id)
    # İptal edilmiş sipariş yeniden açılamaz; tekrar iptal etmek stoğu değiştirmez
    if siparis is not None and siparis.durum == "iptal" and yeni_durum != "iptal":
        raise HTTPException(status_code=400, detail="İptal edilmiş sipariş güncellenemez")
    return siparis


def _bul_veya_404(siparis: Siparis | None) -> Siparis:
    if siparis is None:
        raise HTTPException(status_code=404, detail="Sipariş bulunamadı")
    return siparis


# --- Endpoint'ler ---


@router.post("/", response_model=Siparis, status_code=201, responses={400: GECERSIZ_ISTEK, 404: BULUNAMADI})
def siparis_olustur(yeni: SiparisOlustur):
    return kayit_ekle(yeni)


@router.get("/", response_model=list[Siparis])
def siparisleri_listele():
    return kayitlari_listele()


@router.get("/{siparis_id}", response_model=Siparis, responses={404: BULUNAMADI})
def siparis_getir(siparis_id: int):
    return _bul_veya_404(id_ile_getir(siparis_id))


@router.put("/{siparis_id}", response_model=Siparis, responses={400: GECERSIZ_ISTEK, 404: BULUNAMADI})
def siparis_durum_guncelle(siparis_id: int, guncelleme: SiparisDurumGuncelle):
    return _bul_veya_404(durumu_degistir(siparis_id, guncelleme.durum))


@router.delete("/{siparis_id}", response_model=Siparis, responses={400: GECERSIZ_ISTEK, 404: BULUNAMADI})
def siparis_iptal_et(siparis_id: int):
    return _bul_veya_404(durumu_degistir(siparis_id, "iptal"))
