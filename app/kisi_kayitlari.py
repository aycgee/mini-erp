import sqlite3
from typing import Literal, TypeVar

from fastapi import HTTPException
from pydantic import BaseModel

from app import database

Tablo = Literal["musteriler", "tedarikciler"]
ModelT = TypeVar("ModelT", bound=BaseModel)


def kayit_ekle(
    tablo: Tablo,
    yeni: BaseModel,
    model: type[ModelT],
    eposta_hatasi: str,
) -> ModelT:
    try:
        with database.baglanti() as conn:
            imlec = conn.execute(
                f"INSERT INTO {tablo} (ad, telefon, eposta, adres) VALUES (?, ?, ?, ?)",
                (yeni.ad, yeni.telefon, yeni.eposta, yeni.adres),
            )
            kayit_id = imlec.lastrowid
    except sqlite3.IntegrityError as hata:
        raise HTTPException(status_code=409, detail=eposta_hatasi) from hata
    return model(id=kayit_id, **yeni.model_dump())


def kayitlari_listele(tablo: Tablo, model: type[ModelT]) -> list[ModelT]:
    with database.baglanti() as conn:
        satirlar = conn.execute(f"SELECT * FROM {tablo} ORDER BY id").fetchall()
    return [model(**dict(satir)) for satir in satirlar]


def id_ile_getir(tablo: Tablo, kayit_id: int, model: type[ModelT]) -> ModelT | None:
    with database.baglanti() as conn:
        satir = conn.execute(f"SELECT * FROM {tablo} WHERE id = ?", (kayit_id,)).fetchone()
    return model(**dict(satir)) if satir is not None else None


def eposta_ile_getir(tablo: Tablo, eposta: str, model: type[ModelT]) -> ModelT | None:
    with database.baglanti() as conn:
        satir = conn.execute(f"SELECT * FROM {tablo} WHERE eposta = ?", (eposta,)).fetchone()
    return model(**dict(satir)) if satir is not None else None


def kayit_guncelle(tablo: Tablo, kayit_id: int, yeni: BaseModel, model: type[ModelT]) -> ModelT:
    with database.baglanti() as conn:
        conn.execute(
            f"UPDATE {tablo} SET ad = ?, telefon = ?, eposta = ?, adres = ? WHERE id = ?",
            (yeni.ad, yeni.telefon, yeni.eposta, yeni.adres, kayit_id),
        )
    return model(id=kayit_id, **yeni.model_dump())


def kayit_sil(tablo: Tablo, kayit_id: int) -> None:
    with database.baglanti() as conn:
        conn.execute(f"DELETE FROM {tablo} WHERE id = ?", (kayit_id,))
