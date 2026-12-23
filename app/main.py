from fastapi import FastAPI

from app.routers import arayuz, chatbot, musteri, siparis, sohbet, tedarikci, urunler

app = FastAPI()

app.include_router(urunler.router)
app.include_router(musteri.router)
app.include_router(arayuz.router)
app.include_router(siparis.router)
app.include_router(tedarikci.router)
app.include_router(chatbot.router)
app.include_router(sohbet.router)


@app.get("/")
def calisiyor():
    return {"mesaj": "çalışıyor"}
