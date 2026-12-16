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
        conn.execute("""
            CREATE TABLE IF NOT EXISTS siparisler (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                musteri_id INTEGER NOT NULL,
                urun_id INTEGER NOT NULL,
                adet INTEGER NOT NULL,
                durum TEXT NOT NULL DEFAULT 'beklemede',
                tarih TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tedarikciler (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ad TEXT NOT NULL,
                telefon TEXT NOT NULL,
                eposta TEXT NOT NULL UNIQUE COLLATE NOCASE,
                adres TEXT NOT NULL DEFAULT ''
            )
        """)

        # Stok geçmişi tetikleyicilerle tutulur: stok hangi modülden değişirse değişsin kaydedilir
        conn.execute("""
            CREATE TABLE IF NOT EXISTS stok_hareketleri (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                urun_id INTEGER NOT NULL,
                degisim INTEGER NOT NULL,
                yeni_stok INTEGER NOT NULL,
                tarih TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
            )
        """)
        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS urun_ilk_stok
            AFTER INSERT ON urunler WHEN NEW.stok_adedi != 0
            BEGIN
                INSERT INTO stok_hareketleri (urun_id, degisim, yeni_stok)
                VALUES (NEW.id, NEW.stok_adedi, NEW.stok_adedi);
            END
        """)
        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS urun_stok_degisti
            AFTER UPDATE OF stok_adedi ON urunler WHEN NEW.stok_adedi != OLD.stok_adedi
            BEGIN
                INSERT INTO stok_hareketleri (urun_id, degisim, yeni_stok)
                VALUES (NEW.id, NEW.stok_adedi - OLD.stok_adedi, NEW.stok_adedi);
            END
        """)


tablolari_olustur()
