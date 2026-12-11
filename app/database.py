import sqlite3
from contextlib import contextmanager

DB_YOLU = "mini_erp.db"


@contextmanager
def baglanti():
    # Bağlantıyı açar, hata yoksa değişiklikleri kaydeder, sonunda kapatır
    conn = sqlite3.connect(DB_YOLU)
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def tablolari_olustur():
    with baglanti() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS urunler (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ad TEXT NOT NULL,
                fiyat REAL NOT NULL,
                stok_adedi INTEGER NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS musteriler (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ad TEXT NOT NULL,
                telefon TEXT NOT NULL,
                eposta TEXT NOT NULL UNIQUE COLLATE NOCASE,
                adres TEXT NOT NULL DEFAULT ''
            )
        """)

tablolari_olustur()