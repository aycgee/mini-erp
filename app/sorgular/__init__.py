from app.sorgular import musteri, siparis, stok, tedarikci

# Chatbot'un kullanabildiği tüm sorgular. Yeni sorgu eklemek için ilgili modülün
# ARACLAR listesine eklemek yeterli, bu dosyaya dokunmaya gerek yok.
TUM_ARACLAR = stok.ARACLAR + musteri.ARACLAR + siparis.ARACLAR + tedarikci.ARACLAR
