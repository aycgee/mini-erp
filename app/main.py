from fastapi import FastAPI

from app.routers import urunler, musteri

app = FastAPI()
app.include_router(urunler.router)
app.include_router(musteri.router)


@app.get("/")
def calisiyor():
    return {"mesaj": "çalışıyor"}