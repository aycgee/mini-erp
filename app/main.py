from fastapi import FastAPI

from app.routers import urunler, musteriler

app = FastAPI()
app.include_router(urunler.router)
app.include_router(musteriler.router)


@app.get("/")
def calisiyor():
    return {"mesaj": "çalışıyor"}