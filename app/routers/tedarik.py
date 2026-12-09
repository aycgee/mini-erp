from pydantic import BaseModel, Field


class TedarikciOlustur(BaseModel):
    """Yeni tedarikçi eklerken kullanıcıdan alınan bilgiler."""
    ad: str = Field(min_length=1)
    telefon: str = Field(min_length=1)
    eposta: str = Field(pattern=r"^[^@\s]+@[^@\s]+$")
    adres: str = ""


class Tedarikci(TedarikciOlustur):
    """Sistemde kayıtlı tedarikçi: eklenen bilgilere ek olarak bir id'si var."""
    id: int
