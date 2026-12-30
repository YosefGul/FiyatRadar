# FiyatRadar canlı gösterim notları

## İlk iki dakika

Keşif ekranından AirPods Max ürününe gidin. En ucuz teklif ve son 30 günün en düşük tutarlarını gösterin. Pembe ve gümüş arasındaki fiyatları neden birleştirmediğinizi açıklayın. Aynı model farklı SKU değerlerine sahiptir. Renk ve depolama seçimi karşılaştırmayı değiştirir.

## Veri değişince ne olur?

1. Bir üyeyle oturum açıp MAX-P seçeneğini favoriye ekleyin. Mevcut en düşük tutarın biraz altında bir hedef kaydedin.
2. Aynı tarayıcıda ayrı bir gizli pencereden yönetici olarak giriş yapın. İlana ait SKU ve satıcıyı kontrol edin.
3. Fiyat geçmişi ekranında o ilana hedeften daha ucuz, stoklu ve kargosuz bir **yeni ölçüm** ekleyin. Ölçüm zamanını boş bırakın.
4. Üye sayfasını yenileyin. Hedefe ulaşan alarmı, en ucuz satıcıyı ve gün içi minimumu inceleyin.
5. Gösterim sonrasında yalnızca kendi eklediğiniz test ölçümünü kimliğinden doğrulayıp kaldırabilirsiniz.

## SQL incelemesi

- S01 her teklifi aynı SKU içindeki minimumla karşılaştırır. Eşitlikte birden çok kayıt gelir.
- S02 ilk ve son gözlemi tarihe göre seçer. Düşüş oranı, ilk tutardan son tutar çıkarılıp ilk tutara bölünerek bulunur. Tek gözlemli gruplar HAVING ile dışarıda kalır.
- S04 her kategori için sıralamayı yeniden başlatır. DENSE_RANK eşit tutarlara aynı sırayı verir.
- S07 favori kaydı olmayan seçenekleri LEFT JOIN ile korur ve sağ tarafın boş kaldığı satırları seçer.
- S11 önce aylık ortalamaları bulur. LAG bir önceki gözlenen ayı getirir. İlk ay için önceki değer boştur.
- S14 aynı teklifi kargodan önce ve sonra sıralar. Böylece kullanıcıya görünen etiket fiyatının kararı nasıl etkilediği ölçülür.
- S16 içinde bütçe aralığını daraltarak boş sonuç örneği gösterin. CSV çıktısını indirin.

## Sorulabilecek noktalar

**Son stok neden önce seçiliyor?** Önce stoksuzları filtrelemek, stok bittikten sonra eski bir teklifin yeniden görünmesine neden olur.

**3NF nerede görülüyor?** İlan bir satıcıya, satıcı bir platforma bağlıdır. Platform adresi değişince yalnızca platforms tablosu güncellenir.

**Tekrarlı veriye karşı iki katman nasıl çalışıyor?** Her CSV satırı işlem içinde ayrı bir kayıt noktası kullanır. Aynı ilan ve zaman için benzersizlik kısıtı son kontrolü yapar.

**Hangi bilgiler örnektir?** Kurulumda üretilen tüm fiyatlar, puanlar ve hesaplar sentetiktir. Güncel satıcı fiyatı garantisi verilmez. Alarmlar uygulama içinde çalışır.
