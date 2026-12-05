from fastapi import FastAPI

from app.routers import urunler, musteri
from app.routers import arayuz, urunler

app = FastAPI()

app.include_router(urunler.router)
app.include_router(musteri.router)
app.include_router(arayuz.router)


@app.get("/")
def calisiyor():
    return {"mesaj": "çalışıyor"}