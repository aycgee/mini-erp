from fastapi import FastAPI

from app.routers import siparis, urunler

app = FastAPI()
app.include_router(urunler.router)
app.include_router(siparis.router)


@app.get("/")
def calisiyor():
    return {"mesaj": "çalışıyor"}