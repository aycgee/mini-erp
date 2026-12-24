from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

router = APIRouter(prefix="/sohbet", tags=["Sohbet"])

templates = Jinja2Templates(directory="app/templates")


@router.get("", response_class=HTMLResponse)
def sohbet_sayfasi(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="sohbet.html",
        context={"baslik": "Chatbot", "aktif_sayfa": "sohbet"},
    )
