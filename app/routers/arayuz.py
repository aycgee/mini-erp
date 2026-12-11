from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError

from app.database import baglanti
from app.routers import musteri

router = APIRouter(prefix="/arayuz", tags=["Arayüz"])

templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
def ana_sayfa(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="ana_sayfa.html",
        context={"baslik": "Mini ERP"},
    )


@router.get("/urunler", response_class=HTMLResponse)
def urunler_sayfasi(request: Request):
    with baglanti() as conn:
        satirlar = conn.execute("SELECT * FROM urunler").fetchall()
        urun_listesi = [dict(satir) for satir in satirlar]

    return templates.TemplateResponse(
        request=request,
        name="urunler.html",
        context={"baslik": "Ürün Listesi", "urunler": urun_listesi},
    )


@router.get("/urunler/ekle", response_class=HTMLResponse)
def urun_ekle_formu(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="urun_ekle.html",
        context={"baslik": "Yeni Ürün Ekle", "hata": None, "form_veri": None},
    )


@router.post("/urunler/ekle", response_class=HTMLResponse)
def urun_ekle_kaydet(
    request: Request,
    ad: str = Form(...),
    fiyat: float = Form(...),
    stok_adedi: int = Form(...),
):
    temiz_ad = ad.strip()
    if not temiz_ad or fiyat <= 0 or stok_adedi < 0:
        return templates.TemplateResponse(
            request=request,
            name="urun_ekle.html",
            status_code=400,
            context={
                "baslik": "Yeni Ürün Ekle",
                "hata": "Ürün adı boş olamaz, fiyat 0'dan büyük ve stok 0 veya üzeri olmalıdır.",
                "form_veri": {"ad": ad, "fiyat": fiyat, "stok_adedi": stok_adedi},
            },
        )

    with baglanti() as conn:
        conn.execute(
            "INSERT INTO urunler (ad, fiyat, stok_adedi) VALUES (?, ?, ?)",
            (temiz_ad, fiyat, stok_adedi),
        )
        conn.commit()

    return RedirectResponse(url="/arayuz/urunler", status_code=303)


@router.get("/musteriler", response_class=HTMLResponse)
def musteriler_sayfasi(request: Request):
    musteri_listesi = musteri.kayitlari_listele()
    return templates.TemplateResponse(
        request=request,
        name="musteriler.html",
        context={"baslik": "Müşteri Listesi", "musteriler": musteri_listesi},
    )


@router.get("/musteriler/ekle", response_class=HTMLResponse)
def musteri_ekle_formu(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="musteri_ekle.html",
        context={"baslik": "Yeni Müşteri Ekle", "hata": None, "form_veri": None},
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
                "hata": exc.detail,
                "form_veri": form_veri,
            },
        )

    return RedirectResponse(url="/arayuz/musteriler", status_code=303)


@router.get("/rapor", response_class=HTMLResponse)
def rapor_sayfasi(request: Request):
    with baglanti() as conn:
        satirlar = conn.execute("SELECT * FROM urunler").fetchall()
        urun_listesi = [dict(satir) for satir in satirlar]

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
            "toplam_urun": toplam_urun,
            "toplam_stok_degeri": toplam_stok_degeri,
            "dusuk_stok_urunler": dusuk_stok_urunler,
        },
    )