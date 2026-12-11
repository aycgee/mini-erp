from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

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


@router.get("/musteriler", response_class=HTMLResponse)
def musteriler_sayfasi(request: Request):
    musteri_listesi = musteri.kayitlari_listele()
    return templates.TemplateResponse(
        request=request,
        name="musteriler.html",
        context={"baslik": "Müşteri Listesi", "musteriler": musteri_listesi},
    )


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