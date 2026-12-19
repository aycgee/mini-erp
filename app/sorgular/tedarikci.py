"""Tedarikçi sorguları: chatbot bunları sadece okumak için kullanır, veri değiştirmez.

Nasıl yazılır: docs/chatbot.md dosyasındaki örneğe bakın.
Her sorgu fonksiyonu yazıldıktan sonra aşağıdaki ARACLAR listesine arac(...) ile eklenir.
"""

from app import database
from app.sorgular.temel import EN_COK_SATIR, arac, kucuk_harf  # noqa: F401

ARACLAR = []
