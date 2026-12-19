from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from app import yapay_zeka

router = APIRouter(prefix="/chatbot", tags=["Chatbot"])


class Soru(BaseModel):
    """Kullanıcının chatbot'a sorduğu soru."""
    model_config = ConfigDict(str_strip_whitespace=True)

    soru: str = Field(min_length=1, max_length=500)


class Cevap(BaseModel):
    cevap: str


@router.post("/sor", response_model=Cevap)
def sor(istek: Soru):
    return Cevap(cevap=yapay_zeka.soru_sor(istek.soru))
