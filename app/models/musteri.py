
from pydantic import BaseModel, Field


class MusteriOlustur(BaseModel):
    """Yeni müşteri eklerken kullanıcıdan alınan bilgiler."""
    ad: str = Field(min_length=1)
    telefon: str = Field(min_length=1)
    eposta: str = Field(min_length=3)
    adres: str = ""


class Musteri(MusteriOlustur):
    """Sistemde kayıtlı müşteri: eklenen bilgilere ek olarak bir id'si var."""
    id: int