from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

SiparisDurumu = Literal["beklemede", "onaylandı", "iptal"]


class SiparisOlustur(BaseModel):
    """Yeni sipariş oluştururken kullanıcıdan alınan bilgiler."""
    musteri_id: int = Field(gt=0)
    urun_id: int = Field(gt=0)
    adet: int = Field(gt=0, le=1_000_000_000)


class SiparisDurumGuncelle(BaseModel):
    """Sipariş durumunu güncellerken kullanıcıdan alınan yeni durum bilgisi."""
    durum: SiparisDurumu


class Siparis(SiparisOlustur):
    """Sistemde kayıtlı sipariş: id, durum ve oluşturulma tarihi eklenir."""
    id: int
    durum: SiparisDurumu = "beklemede"
    tarih: datetime
