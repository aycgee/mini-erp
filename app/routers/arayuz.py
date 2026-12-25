from typing import Annotated

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError

from app.database import baglanti
from app.models.siparis import SiparisDurumGuncelle, SiparisOlustur
from app.models.tedarikci import TedarikciOlustur
from app.models.urun import EN_BUYUK_SAYI, StokHareketi, UrunOlustur
from app.routers import musteri, siparis, tedarikci, urunler

router = APIRouter(prefix="/arayuz", tags=["Arayüz"])

templates = Jinja2Templates(directory="app/templates")


def para_bicimi(tutar: float) -> str:
    """Tutarı Türkçe biçimde yazar: 16380 -> 16.380,00"""
    return f"{tutar:,.2f}".translate(str.maketrans(",.", ".,"))


templates.env.filters["para"] = para_bicimi

EN_BUYUK_SAYI_METIN = f"{EN_BUYUK_SAYI:,}".replace(",", ".")

URUNLER_HTML = "urunler.html"
URUN_EKLE_HTML = "urun_ekle.html"
URUN_DUZENLE_HTML = "urun_duzenle.html"
URUN_HAREKETLER_HTML = "urun_hareketler.html"
MUSTERILER_HTML = "musteriler.html"
MUSTERI_EKLE_HTML = "musteri_ekle.html"
MUSTERI_DUZENLE_HTML = "musteri_duzenle.html"
TEDARIKCILER_HTML = "tedarikciler.html"
TEDARIKCI_EKLE_HTML = "tedarikci_ekle.html"
TEDARIKCI_DUZENLE_HTML = "tedarikci_duzenle.html"
SIPARISLER_HTML = "siparisler.html"
SIPARIS_EKLE_HTML = "siparis_ekle.html"

URUN_LISTESI_BASLIK = "Ürün Listesi"
MUSTERI_LISTESI_BASLIK = "Müşteri Listesi"
TEDARIKCI_LISTESI_BASLIK = "Tedarikçi Listesi"
URUN_EKLE_BASLIK = "Yeni Ürün Ekle"
MUSTERI_EKLE_BASLIK = "Yeni Müşteri Ekle"
TEDARIKCI_EKLE_BASLIK = "Yeni Tedarikçi Ekle"
URUN_DUZENLE_BASLIK = "Ürünü Düzenle"
MUSTERI_DUZENLE_BASLIK = "Müşteriyi Düzenle"
TEDARIKCI_DUZENLE_BASLIK = "Tedarikçiyi Düzenle"
TEDARIKCI_BULUNAMADI = "Tedarikçi bulunamadı"


def _urunleri_getir() -> list[dict]:
    with baglanti() as conn:
        satirlar = conn.execute("SELECT * FROM urunler").fetchall()
    return [dict(satir) for satir in satirlar]


def _urunler_listesi_yaniti(
    request: Request,
    *,
    eklendi: bool = False,
    silindi: bool = False,
    guncellendi: bool = False,
    hata: str | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name=URUNLER_HTML,
        status_code=status_code,
        context={
            "baslik": URUN_LISTESI_BASLIK,
            "aktif_sayfa": "urunler",
            "urunler": _urunleri_getir(),
            "eklendi": eklendi,
            "silindi": silindi,
            "guncellendi": guncellendi,
            "hata": hata,
        },
    )


def _urun_hareket_yaniti(
    request: Request,
    secili_urun: dict,
    *,
    stok_guncellendi: bool = False,
    hata: str | None = None,
    form_veri: dict | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name=URUN_HAREKETLER_HTML,
        status_code=status_code,
        context={
            "baslik": f"Stok Hareket Geçmişi - {secili_urun['ad']}",
            "aktif_sayfa": "urunler",
            "urun": secili_urun,
            "hareketler": urunler.stok_gecmisi(secili_urun["id"]),
            "en_buyuk_sayi": EN_BUYUK_SAYI,
            "stok_guncellendi": stok_guncellendi,
            "hata": hata,
            "form_veri": form_veri,
        },
    )


def _musteriler_listesi_yaniti(
    request: Request,
    *,
    eklendi: bool = False,
    silindi: bool = False,
    guncellendi: bool = False,
    hata: str | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name=MUSTERILER_HTML,
        status_code=status_code,
        context={
            "baslik": MUSTERI_LISTESI_BASLIK,
            "aktif_sayfa": "musteriler",
            "musteriler": musteri.kayitlari_listele(),
            "eklendi": eklendi,
            "silindi": silindi,
            "guncellendi": guncellendi,
            "hata": hata,
        },
    )


def _tedarikciler_listesi_yaniti(
    request: Request,
    *,
    eklendi: bool = False,
    silindi: bool = False,
    guncellendi: bool = False,
    hata: str | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name=TEDARIKCILER_HTML,
        status_code=status_code,
        context={
            "baslik": TEDARIKCI_LISTESI_BASLIK,
            "aktif_sayfa": "tedarikciler",
            "tedarikciler": tedarikci.kayitlari_listele(),
            "eklendi": eklendi,
            "silindi": silindi,
            "guncellendi": guncellendi,
            "hata": hata,
        },
    )


def _siparis_gorunum_listesi() -> list[dict]:
    siparis_listesi = siparis.kayitlari_listele()
    musteri_harita = {m.id: m.ad for m in musteri.kayitlari_listele()}
    urun_harita = {u["id"]: u for u in _urunleri_getir()}

    sonuc = []
    for kayit in siparis_listesi:
        urun_bilgi = urun_harita.get(kayit.urun_id)
        birim_fiyat = urun_bilgi["fiyat"] if urun_bilgi else 0.0
        urun_ad = urun_bilgi["ad"] if urun_bilgi else f"Ürün #{kayit.urun_id}"
        sonuc.append(
            {
                "id": kayit.id,
                "musteri_id": kayit.musteri_id,
                "musteri_ad": musteri_harita.get(
                    kayit.musteri_id, f"Müşteri #{kayit.musteri_id}"
                ),
                "urun_id": kayit.urun_id,
                "urun_ad": urun_ad,
                "adet": kayit.adet,
                "birim_fiyat": birim_fiyat,
                "toplam_tutar": round(birim_fiyat * kayit.adet, 2),
                "durum": kayit.durum,
                "tarih": kayit.tarih.strftime("%d.%m.%Y %H:%M"),
            }
        )
    return sonuc


def _siparis_listesi_yaniti(
    request: Request,
    *,
    eklendi: bool = False,
    guncellendi: bool = False,
    iptal_edildi: bool = False,
    hata: str | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name=SIPARISLER_HTML,
        status_code=status_code,
        context={
            "baslik": "Sipariş Listesi",
            "aktif_sayfa": "siparisler",
            "siparisler": _siparis_gorunum_listesi(),
            "eklendi": eklendi,
            "silindi": False,
            "guncellendi": guncellendi,
            "iptal_edildi": iptal_edildi,
            "hata": hata,
        },
    )


def _siparis_formu_yaniti(
    request: Request,
    *,
    hata: str | None = None,
    form_veri: dict | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name=SIPARIS_EKLE_HTML,
        status_code=status_code,
        context={
            "baslik": "Yeni Sipariş Oluştur",
            "aktif_sayfa": "siparisler",
            "musteriler": musteri.kayitlari_listele(),
            "urunler": _urunleri_getir(),
            "en_buyuk_sayi": EN_BUYUK_SAYI,
            "hata": hata,
            "form_veri": form_veri,
        },
    )


@router.get("/", response_class=HTMLResponse)
def ana_sayfa(request: Request):
    urun_listesi = _urunleri_getir()
    musteri_listesi = musteri.kayitlari_listele()
    tedarikci_listesi = tedarikci.kayitlari_listele()
    siparis_listesi = siparis.kayitlari_listele()

    toplam_urun = len(urun_listesi)
    toplam_stok_adedi = sum(u["stok_adedi"] for u in urun_listesi)
    toplam_stok_degeri = sum(u["fiyat"] * u["stok_adedi"] for u in urun_listesi)
    kritik_urunler = [u for u in urun_listesi if u["stok_adedi"] <= 5]
    kritik_stok_sayisi = len(kritik_urunler)
    bekleyen_siparis_sayisi = sum(
        1 for kayit in siparis_listesi if kayit.durum == "beklemede"
    )

    tukenen_sayisi = sum(1 for u in urun_listesi if u["stok_adedi"] == 0)
    kritik_aralik_sayisi = sum(1 for u in urun_listesi if 0 < u["stok_adedi"] <= 5)
    yeterli_stok_sayisi = sum(1 for u in urun_listesi if u["stok_adedi"] > 5)

    en_degerli_urunler = sorted(
        urun_listesi,
        key=lambda u: u["fiyat"] * u["stok_adedi"],
        reverse=True,
    )[:6]
    grafik_etiketler = [u["ad"] for u in en_degerli_urunler]
    grafik_degerler = [round(u["fiyat"] * u["stok_adedi"], 2) for u in en_degerli_urunler]

    return templates.TemplateResponse(
        request=request,
        name="ana_sayfa.html",
        context={
            "baslik": "Mini ERP",
            "aktif_sayfa": "ana_sayfa",
            "toplam_urun": toplam_urun,
            "toplam_stok_adedi": toplam_stok_adedi,
            "toplam_stok_degeri": toplam_stok_degeri,
            "kritik_stok_sayisi": kritik_stok_sayisi,
            "toplam_musteri": len(musteri_listesi),
            "toplam_tedarikci": len(tedarikci_listesi),
            "toplam_siparis": len(siparis_listesi),
            "bekleyen_siparis_sayisi": bekleyen_siparis_sayisi,
            "kritik_urunler": kritik_urunler[:5],
            "grafik_etiketler": grafik_etiketler,
            "grafik_degerler": grafik_degerler,
            "stok_sagligi_verisi": [
                yeterli_stok_sayisi,
                kritik_aralik_sayisi,
                tukenen_sayisi,
            ],
        },
    )


@router.get("/urunler", response_class=HTMLResponse)
def urunler_sayfasi(
    request: Request,
    eklendi: int = 0,
    silindi: int = 0,
    guncellendi: int = 0,
):
    return _urunler_listesi_yaniti(
        request,
        eklendi=bool(eklendi),
        silindi=bool(silindi),
        guncellendi=bool(guncellendi),
    )


@router.get("/urunler/ekle", response_class=HTMLResponse)
def urun_ekle_formu(request: Request):
    return templates.TemplateResponse(
        request=request,
        name=URUN_EKLE_HTML,
        context={
            "baslik": URUN_EKLE_BASLIK,
            "aktif_sayfa": "urunler",
            "hata": None,
            "form_veri": None,
            "en_buyuk_sayi": EN_BUYUK_SAYI,
        },
    )


@router.post("/urunler/ekle", response_class=HTMLResponse)
def urun_ekle_kaydet(
    request: Request,
    ad: Annotated[str, Form()],
    fiyat: Annotated[float, Form()],
    stok_adedi: Annotated[int, Form()],
):
    form_veri = {"ad": ad, "fiyat": fiyat, "stok_adedi": stok_adedi}
    try:
        yeni_urun = UrunOlustur(ad=ad, fiyat=fiyat, stok_adedi=stok_adedi)
    except ValidationError:
        return templates.TemplateResponse(
            request=request,
            name=URUN_EKLE_HTML,
            status_code=400,
            context={
                "baslik": URUN_EKLE_BASLIK,
                "aktif_sayfa": "urunler",
                "hata": (
                    f"Ürün adı boş olamaz, fiyat 0'dan büyük, stok 0 veya üzeri "
                    f"ve sayısal değerler en fazla {EN_BUYUK_SAYI_METIN} olmalıdır."
                ),
                "form_veri": form_veri,
                "en_buyuk_sayi": EN_BUYUK_SAYI,
            },
        )

    with baglanti() as conn:
        if urunler.urun_adi_kayitli_mi(conn, yeni_urun.ad):
            return templates.TemplateResponse(
                request=request,
                name=URUN_EKLE_HTML,
                status_code=409,
                context={
                    "baslik": URUN_EKLE_BASLIK,
                    "aktif_sayfa": "urunler",
                    "hata": "Bu isimde bir ürün zaten var",
                    "form_veri": form_veri,
                    "en_buyuk_sayi": EN_BUYUK_SAYI,
                },
            )
        conn.execute(
            "INSERT INTO urunler (ad, fiyat, stok_adedi) VALUES (?, ?, ?)",
            (yeni_urun.ad, yeni_urun.fiyat, yeni_urun.stok_adedi),
        )
        conn.commit()

    return RedirectResponse(url="/arayuz/urunler?eklendi=1", status_code=303)


@router.get("/urunler/{urun_id}/duzenle", response_class=HTMLResponse)
def urun_duzenle_formu(request: Request, urun_id: int):
    try:
        secili_urun = urunler.urun_getir(urun_id)
    except HTTPException as exc:
        return _urunler_listesi_yaniti(
            request, hata=exc.detail, status_code=exc.status_code
        )

    return templates.TemplateResponse(
        request=request,
        name=URUN_DUZENLE_HTML,
        context={
            "baslik": f"{URUN_DUZENLE_BASLIK} - {secili_urun['ad']}",
            "aktif_sayfa": "urunler",
            "urun": secili_urun,
            "hata": None,
            "form_veri": None,
            "en_buyuk_sayi": EN_BUYUK_SAYI,
        },
    )


@router.post("/urunler/{urun_id}/duzenle", response_class=HTMLResponse)
def urun_duzenle_kaydet(
    request: Request,
    urun_id: int,
    ad: Annotated[str, Form()],
    fiyat: Annotated[float, Form()],
    stok_adedi: Annotated[int, Form()],
):
    try:
        secili_urun = urunler.urun_getir(urun_id)
    except HTTPException as exc:
        return _urunler_listesi_yaniti(
            request, hata=exc.detail, status_code=exc.status_code
        )

    form_veri = {"ad": ad, "fiyat": fiyat, "stok_adedi": stok_adedi}
    try:
        guncel_urun = UrunOlustur(ad=ad, fiyat=fiyat, stok_adedi=stok_adedi)
        urunler.urun_guncelle(urun_id, guncel_urun)
    except ValidationError:
        return templates.TemplateResponse(
            request=request,
            name=URUN_DUZENLE_HTML,
            status_code=400,
            context={
                "baslik": f"{URUN_DUZENLE_BASLIK} - {secili_urun['ad']}",
                "aktif_sayfa": "urunler",
                "urun": secili_urun,
                "hata": (
                    f"Ürün adı boş olamaz, fiyat 0'dan büyük, stok 0 veya üzeri "
                    f"ve sayısal değerler en fazla {EN_BUYUK_SAYI_METIN} olmalıdır."
                ),
                "form_veri": form_veri,
                "en_buyuk_sayi": EN_BUYUK_SAYI,
            },
        )
    except HTTPException as exc:
        if exc.status_code == 404:
            return _urunler_listesi_yaniti(
                request, hata=exc.detail, status_code=exc.status_code
            )
        return templates.TemplateResponse(
            request=request,
            name=URUN_DUZENLE_HTML,
            status_code=exc.status_code,
            context={
                "baslik": f"{URUN_DUZENLE_BASLIK} - {secili_urun['ad']}",
                "aktif_sayfa": "urunler",
                "urun": secili_urun,
                "hata": exc.detail,
                "form_veri": form_veri,
                "en_buyuk_sayi": EN_BUYUK_SAYI,
            },
        )

    return RedirectResponse(url="/arayuz/urunler?guncellendi=1", status_code=303)


@router.get("/urunler/{urun_id}/hareketler", response_class=HTMLResponse)
def urun_hareketleri_sayfasi(
    request: Request,
    urun_id: int,
    stok_guncellendi: int = 0,
):
    try:
        secili_urun = urunler.urun_getir(urun_id)
    except HTTPException as exc:
        return _urunler_listesi_yaniti(
            request, hata=exc.detail, status_code=exc.status_code
        )

    return _urun_hareket_yaniti(
        request,
        secili_urun,
        stok_guncellendi=bool(stok_guncellendi),
    )


@router.post("/urunler/{urun_id}/stok", response_class=HTMLResponse)
def urun_stok_islem(
    request: Request,
    urun_id: int,
    islem: Annotated[str, Form()],
    miktar: Annotated[int, Form()],
):
    try:
        secili_urun = urunler.urun_getir(urun_id)
    except HTTPException as exc:
        return _urunler_listesi_yaniti(
            request, hata=exc.detail, status_code=exc.status_code
        )

    form_veri = {"islem": islem, "miktar": miktar}
    if islem not in ("giris", "cikis"):
        return _urun_hareket_yaniti(
            request,
            secili_urun,
            hata="Geçersiz stok işlem türü seçildi.",
            form_veri=form_veri,
            status_code=400,
        )

    if miktar <= 0 or miktar > EN_BUYUK_SAYI:
        return _urun_hareket_yaniti(
            request,
            secili_urun,
            hata=f"Miktar 1 ile {EN_BUYUK_SAYI_METIN} arasında tam sayı olmalıdır.",
            form_veri=form_veri,
            status_code=400,
        )

    degisim = miktar if islem == "giris" else -miktar
    try:
        hareket = StokHareketi(miktar=degisim)
        urunler.stok_hareketi(urun_id, hareket)
    except ValidationError:
        return _urun_hareket_yaniti(
            request,
            secili_urun,
            hata=f"Miktar 1 ile {EN_BUYUK_SAYI_METIN} arasında tam sayı olmalıdır.",
            form_veri=form_veri,
            status_code=400,
        )
    except HTTPException as exc:
        if exc.status_code == 404:
            return _urunler_listesi_yaniti(
                request, hata=exc.detail, status_code=exc.status_code
            )
        return _urun_hareket_yaniti(
            request,
            secili_urun,
            hata=exc.detail,
            form_veri=form_veri,
            status_code=exc.status_code,
        )

    return RedirectResponse(
        url=f"/arayuz/urunler/{urun_id}/hareketler?stok_guncellendi=1",
        status_code=303,
    )


@router.post("/urunler/{urun_id}/sil", response_class=HTMLResponse)
def urun_sil_islem(request: Request, urun_id: int):
    try:
        urunler.urun_sil(urun_id)
    except HTTPException as exc:
        return _urunler_listesi_yaniti(
            request, hata=exc.detail, status_code=exc.status_code
        )

    return RedirectResponse(url="/arayuz/urunler?silindi=1", status_code=303)


@router.get("/musteriler", response_class=HTMLResponse)
def musteriler_sayfasi(
    request: Request,
    eklendi: int = 0,
    silindi: int = 0,
    guncellendi: int = 0,
):
    return _musteriler_listesi_yaniti(
        request,
        eklendi=bool(eklendi),
        silindi=bool(silindi),
        guncellendi=bool(guncellendi),
    )


@router.get("/musteriler/ekle", response_class=HTMLResponse)
def musteri_ekle_formu(request: Request):
    return templates.TemplateResponse(
        request=request,
        name=MUSTERI_EKLE_HTML,
        context={
            "baslik": MUSTERI_EKLE_BASLIK,
            "aktif_sayfa": "musteriler",
            "hata": None,
            "form_veri": None,
        },
    )


@router.post("/musteriler/ekle", response_class=HTMLResponse)
def musteri_ekle_kaydet(
    request: Request,
    ad: Annotated[str, Form()],
    telefon: Annotated[str, Form()],
    eposta: Annotated[str, Form()],
    adres: Annotated[str, Form()] = "",
):
    form_veri = {"ad": ad, "telefon": telefon, "eposta": eposta, "adres": adres}
    try:
        yeni_musteri = musteri.MusteriOlustur(
            ad=ad, telefon=telefon, eposta=eposta, adres=adres
        )
        musteri.kayit_ekle(yeni_musteri)
    except ValidationError:
        return templates.TemplateResponse(
            request=request,
            name=MUSTERI_EKLE_HTML,
            status_code=400,
            context={
                "baslik": MUSTERI_EKLE_BASLIK,
                "aktif_sayfa": "musteriler",
                "hata": "Lütfen bilgileri kontrol edin (telefon 10-11 haneli rakam ve e-posta geçerli olmalıdır).",
                "form_veri": form_veri,
            },
        )
    except HTTPException as exc:
        return templates.TemplateResponse(
            request=request,
            name=MUSTERI_EKLE_HTML,
            status_code=exc.status_code,
            context={
                "baslik": MUSTERI_EKLE_BASLIK,
                "aktif_sayfa": "musteriler",
                "hata": exc.detail,
                "form_veri": form_veri,
            },
        )

    return RedirectResponse(url="/arayuz/musteriler?eklendi=1", status_code=303)


@router.get("/musteriler/{musteri_id}/duzenle", response_class=HTMLResponse)
def musteri_duzenle_formu(request: Request, musteri_id: int):
    mevcut = musteri.id_ile_getir(musteri_id)
    if mevcut is None:
        return _musteriler_listesi_yaniti(
            request, hata=musteri.MUSTERI_BULUNAMADI, status_code=404
        )

    return templates.TemplateResponse(
        request=request,
        name=MUSTERI_DUZENLE_HTML,
        context={
            "baslik": f"{MUSTERI_DUZENLE_BASLIK} - {mevcut.ad}",
            "aktif_sayfa": "musteriler",
            "musteri": mevcut,
            "hata": None,
            "form_veri": None,
        },
    )


@router.post("/musteriler/{musteri_id}/duzenle", response_class=HTMLResponse)
def musteri_duzenle_kaydet(
    request: Request,
    musteri_id: int,
    ad: Annotated[str, Form()],
    telefon: Annotated[str, Form()],
    eposta: Annotated[str, Form()],
    adres: Annotated[str, Form()] = "",
):
    mevcut = musteri.id_ile_getir(musteri_id)
    if mevcut is None:
        return _musteriler_listesi_yaniti(
            request, hata=musteri.MUSTERI_BULUNAMADI, status_code=404
        )

    form_veri = {"ad": ad, "telefon": telefon, "eposta": eposta, "adres": adres}
    try:
        guncel_musteri = musteri.MusteriOlustur(
            ad=ad, telefon=telefon, eposta=eposta, adres=adres
        )
        musteri.musteri_guncelle(musteri_id, guncel_musteri)
    except ValidationError:
        return templates.TemplateResponse(
            request=request,
            name=MUSTERI_DUZENLE_HTML,
            status_code=400,
            context={
                "baslik": f"{MUSTERI_DUZENLE_BASLIK} - {mevcut.ad}",
                "aktif_sayfa": "musteriler",
                "musteri": mevcut,
                "hata": "Lütfen bilgileri kontrol edin (telefon 10-11 haneli rakam ve e-posta geçerli olmalıdır).",
                "form_veri": form_veri,
            },
        )
    except HTTPException as exc:
        if exc.status_code == 404:
            return _musteriler_listesi_yaniti(
                request, hata=exc.detail, status_code=exc.status_code
            )
        return templates.TemplateResponse(
            request=request,
            name=MUSTERI_DUZENLE_HTML,
            status_code=exc.status_code,
            context={
                "baslik": f"{MUSTERI_DUZENLE_BASLIK} - {mevcut.ad}",
                "aktif_sayfa": "musteriler",
                "musteri": mevcut,
                "hata": exc.detail,
                "form_veri": form_veri,
            },
        )

    return RedirectResponse(url="/arayuz/musteriler?guncellendi=1", status_code=303)


@router.post("/musteriler/{musteri_id}/sil", response_class=HTMLResponse)
def musteri_sil_islem(request: Request, musteri_id: int):
    try:
        musteri.musteri_sil(musteri_id)
    except HTTPException as exc:
        return _musteriler_listesi_yaniti(
            request, hata=exc.detail, status_code=exc.status_code
        )

    return RedirectResponse(url="/arayuz/musteriler?silindi=1", status_code=303)


@router.get("/siparisler", response_class=HTMLResponse)
def siparisler_sayfasi(
    request: Request,
    eklendi: int = 0,
    guncellendi: int = 0,
    iptal_edildi: int = 0,
):
    return _siparis_listesi_yaniti(
        request,
        eklendi=bool(eklendi),
        guncellendi=bool(guncellendi),
        iptal_edildi=bool(iptal_edildi),
    )


@router.get("/siparisler/ekle", response_class=HTMLResponse)
def siparis_ekle_formu(request: Request):
    return _siparis_formu_yaniti(request)


@router.post("/siparisler/ekle", response_class=HTMLResponse)
def siparis_ekle_kaydet(
    request: Request,
    musteri_id: Annotated[int, Form()],
    urun_id: Annotated[int, Form()],
    adet: Annotated[int, Form()],
):
    form_veri = {"musteri_id": musteri_id, "urun_id": urun_id, "adet": adet}
    try:
        yeni_siparis = SiparisOlustur(
            musteri_id=musteri_id, urun_id=urun_id, adet=adet
        )
        siparis.kayit_ekle(yeni_siparis)
    except ValidationError:
        return _siparis_formu_yaniti(
            request,
            hata=(
                f"Müşteri, ürün ve adet alanlarını kontrol edin "
                f"(adet 1 ile {EN_BUYUK_SAYI_METIN} arasında olmalıdır)."
            ),
            form_veri=form_veri,
            status_code=400,
        )
    except HTTPException as exc:
        return _siparis_formu_yaniti(
            request,
            hata=exc.detail,
            form_veri=form_veri,
            status_code=exc.status_code,
        )

    return RedirectResponse(url="/arayuz/siparisler?eklendi=1", status_code=303)


@router.post("/siparisler/{siparis_id}/durum", response_class=HTMLResponse)
def siparis_durum_guncelle_islem(
    request: Request,
    siparis_id: int,
    durum: Annotated[str, Form()],
):
    try:
        guncelleme = SiparisDurumGuncelle(durum=durum)
    except ValidationError:
        return _siparis_listesi_yaniti(
            request,
            hata="Geçersiz sipariş durumu seçildi.",
            status_code=400,
        )

    try:
        guncellenen = siparis.durumu_degistir(siparis_id, guncelleme.durum)
    except HTTPException as exc:
        return _siparis_listesi_yaniti(
            request,
            hata=exc.detail,
            status_code=exc.status_code,
        )

    if guncellenen is None:
        return _siparis_listesi_yaniti(
            request,
            hata="Sipariş bulunamadı",
            status_code=404,
        )

    parametre = "iptal_edildi=1" if guncelleme.durum == "iptal" else "guncellendi=1"
    return RedirectResponse(url=f"/arayuz/siparisler?{parametre}", status_code=303)


@router.post("/siparisler/{siparis_id}/iptal", response_class=HTMLResponse)
def siparis_iptal_islem(request: Request, siparis_id: int):
    sonuc = siparis.durumu_degistir(siparis_id, "iptal")
    if sonuc is None:
        return _siparis_listesi_yaniti(
            request,
            hata="Sipariş bulunamadı",
            status_code=404,
        )

    return RedirectResponse(url="/arayuz/siparisler?iptal_edildi=1", status_code=303)


@router.get("/tedarikciler", response_class=HTMLResponse)
def tedarikciler_sayfasi(
    request: Request,
    eklendi: int = 0,
    silindi: int = 0,
    guncellendi: int = 0,
):
    return _tedarikciler_listesi_yaniti(
        request,
        eklendi=bool(eklendi),
        silindi=bool(silindi),
        guncellendi=bool(guncellendi),
    )


@router.get("/tedarikciler/ekle", response_class=HTMLResponse)
def tedarikci_ekle_formu(request: Request):
    return templates.TemplateResponse(
        request=request,
        name=TEDARIKCI_EKLE_HTML,
        context={
            "baslik": TEDARIKCI_EKLE_BASLIK,
            "aktif_sayfa": "tedarikciler",
            "hata": None,
            "form_veri": None,
        },
    )


@router.post("/tedarikciler/ekle", response_class=HTMLResponse)
def tedarikci_ekle_kaydet(
    request: Request,
    ad: Annotated[str, Form()],
    telefon: Annotated[str, Form()],
    eposta: Annotated[str, Form()],
    adres: Annotated[str, Form()] = "",
):
    form_veri = {"ad": ad, "telefon": telefon, "eposta": eposta, "adres": adres}
    try:
        yeni_tedarikci = TedarikciOlustur(
            ad=ad, telefon=telefon, eposta=eposta, adres=adres
        )
        tedarikci.tedarikci_ekle(yeni_tedarikci)
    except ValidationError:
        return templates.TemplateResponse(
            request=request,
            name=TEDARIKCI_EKLE_HTML,
            status_code=400,
            context={
                "baslik": TEDARIKCI_EKLE_BASLIK,
                "aktif_sayfa": "tedarikciler",
                "hata": (
                    "Lütfen bilgileri kontrol edin "
                    "(ad boş olamaz, telefon 10-11 haneli rakam ve e-posta geçerli olmalıdır)."
                ),
                "form_veri": form_veri,
            },
        )
    except HTTPException as exc:
        return templates.TemplateResponse(
            request=request,
            name=TEDARIKCI_EKLE_HTML,
            status_code=exc.status_code,
            context={
                "baslik": TEDARIKCI_EKLE_BASLIK,
                "aktif_sayfa": "tedarikciler",
                "hata": exc.detail,
                "form_veri": form_veri,
            },
        )

    return RedirectResponse(url="/arayuz/tedarikciler?eklendi=1", status_code=303)


@router.get("/tedarikciler/{tedarikci_id}/duzenle", response_class=HTMLResponse)
def tedarikci_duzenle_formu(request: Request, tedarikci_id: int):
    mevcut = tedarikci.id_ile_getir(tedarikci_id)
    if mevcut is None:
        return _tedarikciler_listesi_yaniti(
            request, hata=TEDARIKCI_BULUNAMADI, status_code=404
        )

    return templates.TemplateResponse(
        request=request,
        name=TEDARIKCI_DUZENLE_HTML,
        context={
            "baslik": f"{TEDARIKCI_DUZENLE_BASLIK} - {mevcut.ad}",
            "aktif_sayfa": "tedarikciler",
            "tedarikci": mevcut,
            "hata": None,
            "form_veri": None,
        },
    )


@router.post("/tedarikciler/{tedarikci_id}/duzenle", response_class=HTMLResponse)
def tedarikci_duzenle_kaydet(
    request: Request,
    tedarikci_id: int,
    ad: Annotated[str, Form()],
    telefon: Annotated[str, Form()],
    eposta: Annotated[str, Form()],
    adres: Annotated[str, Form()] = "",
):
    mevcut = tedarikci.id_ile_getir(tedarikci_id)
    if mevcut is None:
        return _tedarikciler_listesi_yaniti(
            request, hata=TEDARIKCI_BULUNAMADI, status_code=404
        )

    form_veri = {"ad": ad, "telefon": telefon, "eposta": eposta, "adres": adres}
    try:
        guncel_tedarikci = TedarikciOlustur(
            ad=ad, telefon=telefon, eposta=eposta, adres=adres
        )
        tedarikci.tedarikci_guncelle(tedarikci_id, guncel_tedarikci)
    except ValidationError:
        return templates.TemplateResponse(
            request=request,
            name=TEDARIKCI_DUZENLE_HTML,
            status_code=400,
            context={
                "baslik": f"{TEDARIKCI_DUZENLE_BASLIK} - {mevcut.ad}",
                "aktif_sayfa": "tedarikciler",
                "tedarikci": mevcut,
                "hata": (
                    "Lütfen bilgileri kontrol edin "
                    "(ad boş olamaz, telefon 10-11 haneli rakam ve e-posta geçerli olmalıdır)."
                ),
                "form_veri": form_veri,
            },
        )
    except HTTPException as exc:
        if exc.status_code == 404:
            return _tedarikciler_listesi_yaniti(
                request, hata=exc.detail, status_code=exc.status_code
            )
        return templates.TemplateResponse(
            request=request,
            name=TEDARIKCI_DUZENLE_HTML,
            status_code=exc.status_code,
            context={
                "baslik": f"{TEDARIKCI_DUZENLE_BASLIK} - {mevcut.ad}",
                "aktif_sayfa": "tedarikciler",
                "tedarikci": mevcut,
                "hata": exc.detail,
                "form_veri": form_veri,
            },
        )

    return RedirectResponse(url="/arayuz/tedarikciler?guncellendi=1", status_code=303)


@router.post("/tedarikciler/{tedarikci_id}/sil", response_class=HTMLResponse)
def tedarikci_sil_islem(request: Request, tedarikci_id: int):
    try:
        tedarikci.tedarikci_sil(tedarikci_id)
    except HTTPException as exc:
        return _tedarikciler_listesi_yaniti(
            request, hata=exc.detail, status_code=exc.status_code
        )

    return RedirectResponse(url="/arayuz/tedarikciler?silindi=1", status_code=303)


@router.get("/rapor", response_class=HTMLResponse)
def rapor_sayfasi(request: Request):
    urun_listesi = _urunleri_getir()
    with baglanti() as conn:
        dusuk_satirlar = conn.execute(
            "SELECT * FROM urunler WHERE stok_adedi <= ?", (5,)
        ).fetchall()
        dusuk_stok_urunler = [dict(satir) for satir in dusuk_satirlar]

    toplam_urun = len(urun_listesi)
    toplam_stok_degeri = sum(u["fiyat"] * u["stok_adedi"] for u in urun_listesi)

    return templates.TemplateResponse(
        request=request,
        name="rapor.html",
        context={
            "baslik": "Stok ve Özet Raporu",
            "aktif_sayfa": "rapor",
            "toplam_urun": toplam_urun,
            "toplam_stok_degeri": toplam_stok_degeri,
            "dusuk_stok_urunler": dusuk_stok_urunler,
            "urunler": urun_listesi,
        },
    )
