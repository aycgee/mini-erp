from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError

from app.database import baglanti
from app.models.siparis import SiparisDurumGuncelle, SiparisOlustur
from app.models.tedarikci import TedarikciOlustur
from app.models.urun import EN_BUYUK_SAYI, UrunOlustur
from app.routers import musteri, siparis, tedarikci, urunler

router = APIRouter(prefix="/arayuz", tags=["Arayüz"])

templates = Jinja2Templates(directory="app/templates")

EN_BUYUK_SAYI_METIN = f"{EN_BUYUK_SAYI:,}".replace(",", ".")
SIPARISLER_HTML = "siparisler.html"
SIPARIS_EKLE_HTML = "siparis_ekle.html"


def _urunleri_getir() -> list[dict]:
    with baglanti() as conn:
        satirlar = conn.execute("SELECT * FROM urunler").fetchall()
    return [dict(satir) for satir in satirlar]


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
def urunler_sayfasi(request: Request, eklendi: int = 0, silindi: int = 0):
    return templates.TemplateResponse(
        request=request,
        name="urunler.html",
        context={
            "baslik": "Ürün Listesi",
            "aktif_sayfa": "urunler",
            "urunler": _urunleri_getir(),
            "eklendi": bool(eklendi),
            "silindi": bool(silindi),
            "hata": None,
        },
    )


@router.get("/urunler/ekle", response_class=HTMLResponse)
def urun_ekle_formu(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="urun_ekle.html",
        context={
            "baslik": "Yeni Ürün Ekle",
            "aktif_sayfa": "urunler",
            "hata": None,
            "form_veri": None,
            "en_buyuk_sayi": EN_BUYUK_SAYI,
        },
    )


@router.post("/urunler/ekle", response_class=HTMLResponse)
def urun_ekle_kaydet(
    request: Request,
    ad: str = Form(...),
    fiyat: float = Form(...),
    stok_adedi: int = Form(...),
):
    form_veri = {"ad": ad, "fiyat": fiyat, "stok_adedi": stok_adedi}
    try:
        yeni_urun = UrunOlustur(ad=ad, fiyat=fiyat, stok_adedi=stok_adedi)
    except ValidationError:
        return templates.TemplateResponse(
            request=request,
            name="urun_ekle.html",
            status_code=400,
            context={
                "baslik": "Yeni Ürün Ekle",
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
                name="urun_ekle.html",
                status_code=409,
                context={
                    "baslik": "Yeni Ürün Ekle",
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


@router.get("/urunler/{urun_id}/hareketler", response_class=HTMLResponse)
def urun_hareketleri_sayfasi(request: Request, urun_id: int):
    try:
        secili_urun = urunler.urun_getir(urun_id)
        hareketler = urunler.stok_gecmisi(urun_id)
    except HTTPException as exc:
        return templates.TemplateResponse(
            request=request,
            name="urunler.html",
            status_code=exc.status_code,
            context={
                "baslik": "Ürün Listesi",
                "aktif_sayfa": "urunler",
                "urunler": _urunleri_getir(),
                "eklendi": False,
                "silindi": False,
                "hata": exc.detail,
            },
        )

    return templates.TemplateResponse(
        request=request,
        name="urun_hareketler.html",
        context={
            "baslik": f"Stok Hareket Geçmişi - {secili_urun['ad']}",
            "aktif_sayfa": "urunler",
            "urun": secili_urun,
            "hareketler": hareketler,
        },
    )


@router.post("/urunler/{urun_id}/sil", response_class=HTMLResponse)
def urun_sil_islem(request: Request, urun_id: int):
    try:
        urunler.urun_sil(urun_id)
    except HTTPException as exc:
        return templates.TemplateResponse(
            request=request,
            name="urunler.html",
            status_code=exc.status_code,
            context={
                "baslik": "Ürün Listesi",
                "aktif_sayfa": "urunler",
                "urunler": _urunleri_getir(),
                "eklendi": False,
                "silindi": False,
                "hata": exc.detail,
            },
        )

    return RedirectResponse(url="/arayuz/urunler?silindi=1", status_code=303)


@router.get("/musteriler", response_class=HTMLResponse)
def musteriler_sayfasi(request: Request, eklendi: int = 0, silindi: int = 0):
    musteri_listesi = musteri.kayitlari_listele()
    return templates.TemplateResponse(
        request=request,
        name="musteriler.html",
        context={
            "baslik": "Müşteri Listesi",
            "aktif_sayfa": "musteriler",
            "musteriler": musteri_listesi,
            "eklendi": bool(eklendi),
            "silindi": bool(silindi),
            "hata": None,
        },
    )


@router.get("/musteriler/ekle", response_class=HTMLResponse)
def musteri_ekle_formu(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="musteri_ekle.html",
        context={
            "baslik": "Yeni Müşteri Ekle",
            "aktif_sayfa": "musteriler",
            "hata": None,
            "form_veri": None,
        },
    )


@router.post("/musteriler/ekle", response_class=HTMLResponse)
def musteri_ekle_kaydet(
    request: Request,
    ad: str = Form(...),
    telefon: str = Form(...),
    eposta: str = Form(...),
    adres: str = Form(""),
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
            name="musteri_ekle.html",
            status_code=400,
            context={
                "baslik": "Yeni Müşteri Ekle",
                "aktif_sayfa": "musteriler",
                "hata": "Lütfen bilgileri kontrol edin (telefon 10-11 haneli rakam ve e-posta geçerli olmalıdır).",
                "form_veri": form_veri,
            },
        )
    except HTTPException as exc:
        return templates.TemplateResponse(
            request=request,
            name="musteri_ekle.html",
            status_code=exc.status_code,
            context={
                "baslik": "Yeni Müşteri Ekle",
                "aktif_sayfa": "musteriler",
                "hata": exc.detail,
                "form_veri": form_veri,
            },
        )

    return RedirectResponse(url="/arayuz/musteriler?eklendi=1", status_code=303)


@router.post("/musteriler/{musteri_id}/sil", response_class=HTMLResponse)
def musteri_sil_islem(request: Request, musteri_id: int):
    try:
        musteri.musteri_sil(musteri_id)
    except HTTPException as exc:
        return templates.TemplateResponse(
            request=request,
            name="musteriler.html",
            status_code=exc.status_code,
            context={
                "baslik": "Müşteri Listesi",
                "aktif_sayfa": "musteriler",
                "musteriler": musteri.kayitlari_listele(),
                "eklendi": False,
                "silindi": False,
                "hata": exc.detail,
            },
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
    musteri_id: int = Form(...),
    urun_id: int = Form(...),
    adet: int = Form(...),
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
    durum: str = Form(...),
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
def tedarikciler_sayfasi(request: Request, eklendi: int = 0, silindi: int = 0):
    tedarikci_listesi = tedarikci.kayitlari_listele()
    return templates.TemplateResponse(
        request=request,
        name="tedarikciler.html",
        context={
            "baslik": "Tedarikçi Listesi",
            "aktif_sayfa": "tedarikciler",
            "tedarikciler": tedarikci_listesi,
            "eklendi": bool(eklendi),
            "silindi": bool(silindi),
            "hata": None,
        },
    )


@router.get("/tedarikciler/ekle", response_class=HTMLResponse)
def tedarikci_ekle_formu(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="tedarikci_ekle.html",
        context={
            "baslik": "Yeni Tedarikçi Ekle",
            "aktif_sayfa": "tedarikciler",
            "hata": None,
            "form_veri": None,
        },
    )


@router.post("/tedarikciler/ekle", response_class=HTMLResponse)
def tedarikci_ekle_kaydet(
    request: Request,
    ad: str = Form(...),
    telefon: str = Form(...),
    eposta: str = Form(...),
    adres: str = Form(""),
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
            name="tedarikci_ekle.html",
            status_code=400,
            context={
                "baslik": "Yeni Tedarikçi Ekle",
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
            name="tedarikci_ekle.html",
            status_code=exc.status_code,
            context={
                "baslik": "Yeni Tedarikçi Ekle",
                "aktif_sayfa": "tedarikciler",
                "hata": exc.detail,
                "form_veri": form_veri,
            },
        )

    return RedirectResponse(url="/arayuz/tedarikciler?eklendi=1", status_code=303)


@router.post("/tedarikciler/{tedarikci_id}/sil", response_class=HTMLResponse)
def tedarikci_sil_islem(request: Request, tedarikci_id: int):
    try:
        tedarikci.tedarikci_sil(tedarikci_id)
    except HTTPException as exc:
        return templates.TemplateResponse(
            request=request,
            name="tedarikciler.html",
            status_code=exc.status_code,
            context={
                "baslik": "Tedarikçi Listesi",
                "aktif_sayfa": "tedarikciler",
                "tedarikciler": tedarikci.kayitlari_listele(),
                "eklendi": False,
                "silindi": False,
                "hata": exc.detail,
            },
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
