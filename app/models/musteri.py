from typing import Annotated

from pydantic import BaseModel, EmailStr, Field, StringConstraints


class MusteriOlustur(BaseModel):
    """Yeni müşteri eklerken kullanıcıdan alınan bilgiler."""
    # Baştaki ve sondaki boşluklar silinir, sadece boşluktan oluşan ad reddedilir
    ad: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    # Telefon sadece rakam olmalı ve 10-11 hane olmalı (örn. 05551234567)
    telefon: str = Field(pattern=r"^\d{10,11}$")
    # Geçerli bir e-posta adresi olmalı (örn. ayse@mail.com)
    eposta: EmailStr
    adres: str = ""


class Musteri(MusteriOlustur):
    """Sistemde kayıtlı müşteri: eklenen bilgilere ek olarak bir id'si var."""
    id: int