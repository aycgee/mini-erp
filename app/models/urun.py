from pydantic import BaseModel, ConfigDict, Field


# Çok büyük sayılar SQLite'a sığmadığı için üst sınır
EN_BUYUK_SAYI = 1_000_000_000


class UrunOlustur(BaseModel):
    """Yeni ürün eklerken kullanıcıdan alınan bilgiler."""
    model_config = ConfigDict(str_strip_whitespace=True)

    ad: str = Field(min_length=1)
    fiyat: float = Field(gt=0, le=EN_BUYUK_SAYI)
    stok_adedi: int = Field(default=0, ge=0, le=EN_BUYUK_SAYI)


class Urun(UrunOlustur):
    """Sistemde kayıtlı ürün: eklenen bilgilere ek olarak bir id'si var."""
    id: int
    # Girişler birikince sınır aşılabilir, kayıtlı ürün yine de listelenebilmeli
    stok_adedi: int = 0


class StokKaydi(BaseModel):
    """Stok hareket geçmişindeki tek satır."""
    id: int
    urun_id: int
    degisim: int
    yeni_stok: int
    tarih: str


class StokHareketi(BaseModel):
    """Pozitif sayı stok girişi, negatif sayı stok çıkışı."""
    miktar: int = Field(ge=-EN_BUYUK_SAYI, le=EN_BUYUK_SAYI)