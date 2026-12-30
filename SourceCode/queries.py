"""Read-only report catalog. The website, SQL booklet and PDF use these same statements."""

from datetime import date, timedelta
import re


def defaults():
    return dict(
        sku="MAX-P",
        variant_id=1,
        start=str(date.today() - timedelta(days=29)),
        end=str(date.today()),
        lo=1000,
        hi=45000,
        keyword="",
        category="",
        brand="",
        min_count=2,
    )


queries = []


def add(title, purpose, tech, sql):
    sql = sql.strip()
    queries.append(
        dict(
            id=len(queries) + 1,
            title=title,
            purpose=purpose,
            tech=tech,
            sql=sql,
            params=list(dict.fromkeys(re.findall(r"(?<!:):(\w+)", sql))),
        )
    )


add(
    "En uygun teklifler",
    "Kargo dahil en ucuz satıcıları eşit fiyatlarda birlikte gösterir.",
    "INNER JOIN · Correlated Subquery",
    """
SELECT c.sku,c.name,c.label,o.platform,o.seller,o.total
FROM v_catalog c INNER JOIN v_offers o ON o.variant_id=c.id
WHERE o.total=(SELECT MIN(t.total) FROM v_offers t WHERE t.variant_id=c.id)
ORDER BY o.total,c.sku""",
)
add(
    "En çok ucuzlayan 10 seçenek",
    "İlk ve son günlük minimum arasındaki yüzde düşüşü sıralar.",
    "CTE · ARRAY_AGG · BETWEEN · HAVING",
    """
WITH prices AS (
 SELECT variant_id,(array_agg(low ORDER BY day))[1] AS first_price,
 (array_agg(low ORDER BY day DESC))[1] AS last_price
 FROM v_daily WHERE day BETWEEN :start::date AND :end::date
 GROUP BY variant_id HAVING COUNT(*)>=2)
SELECT c.sku,c.name,c.label,p.first_price,p.last_price,
 ROUND(100*(p.first_price-p.last_price)/p.first_price,2) AS discount
FROM prices p INNER JOIN v_catalog c ON c.id=p.variant_id
WHERE p.last_price<p.first_price ORDER BY discount DESC LIMIT 10""",
)
add(
    "Kategori ortalamasını aşanlar",
    "Her seçeneği yalnızca kendi kategorisinin güncel fiyat ortalamasıyla kıyaslar.",
    "Correlated Subquery · AVG · WHERE",
    """
SELECT sku,category,name,label,price FROM v_catalog c
WHERE price>(SELECT AVG(t.price) FROM v_catalog t WHERE t.category_id=c.category_id)
ORDER BY category,price DESC""",
)
add(
    "Kategoride en ucuz üç",
    "Her kategoride ilk üç fiyat basamağını bulur ve eşitlikleri korur.",
    "DENSE_RANK · PARTITION BY · Subquery",
    """
SELECT * FROM (SELECT category,sku,name,price,
 DENSE_RANK() OVER(PARTITION BY category ORDER BY price) AS rank_no
 FROM v_catalog WHERE price IS NOT NULL) r
WHERE rank_no<=3 ORDER BY category,rank_no""",
)
add(
    "Platformlar arası fark",
    "En az iki farklı platformda sunulan seçeneklerin toplam fiyat aralığını hesaplar.",
    "GROUP BY · COUNT DISTINCT · HAVING · MIN · MAX",
    """
SELECT v.sku,COUNT(DISTINCT o.platform_id) AS platforms,
 MIN(o.total) AS cheap,MAX(o.total) AS expensive,
 ROUND(100*(MAX(o.total)-MIN(o.total))/MIN(o.total),2) AS gap_pct
FROM variants v INNER JOIN v_offers o ON v.id=o.variant_id
GROUP BY v.id HAVING COUNT(DISTINCT o.platform_id)>=:min_count ORDER BY gap_pct DESC""",
)
add(
    "Favori sıralaması",
    "Seçenekleri takip eden üye sayısına göre sıralar.",
    "INNER JOIN · LEFT JOIN · GROUP BY · HAVING",
    """
SELECT p.name,v.sku,COUNT(f.id) AS followers
FROM products p INNER JOIN variants v ON v.product_id=p.id
LEFT JOIN favorites f ON f.variant_id=v.id
GROUP BY p.name,v.id HAVING COUNT(f.id)>=:min_count ORDER BY followers DESC""",
)
add(
    "Henüz favorisi olmayanlar",
    "Hiçbir kullanıcının kaydetmediği seçenekleri gösterir.",
    "LEFT JOIN · IS NULL",
    """
SELECT c.name,c.label,c.sku FROM v_catalog c
LEFT JOIN favorites f ON f.variant_id=c.id WHERE f.id IS NULL ORDER BY c.name""",
)
add(
    "Geçmiş ortalamanın altında",
    "Seçilen dönemdeki günlük en düşük tutarların ortalamasından ucuz olanları bulur.",
    "Subquery · AVG · BETWEEN · HAVING",
    """
SELECT c.name,c.sku,c.price,t.mean_price FROM v_catalog c INNER JOIN
 (SELECT variant_id,ROUND(AVG(low),2) AS mean_price FROM v_daily
 WHERE day BETWEEN :start::date AND :end::date GROUP BY variant_id HAVING COUNT(*)>=2) t
 ON c.id=t.variant_id WHERE c.price<t.mean_price ORDER BY t.mean_price-c.price DESC""",
)
add(
    "Hedefine ulaşan alarmlar",
    "Üye kimliklerini göstermeden hedefe ulaşan alarm sayısını ve hedef altındaki farkı bulur.",
    "INNER JOIN · SUM · GROUP BY",
    """
SELECT v.sku,COUNT(*) AS hits,SUM(t.target-t.price) AS total_gap
FROM v_triggered t INNER JOIN variants v ON v.id=t.variant_id
GROUP BY v.sku ORDER BY hits DESC""",
)
add(
    "En ucuz platform sayıları",
    "Her platformun en iyi fiyatı sunduğu benzersiz seçenek sayısını ölçer.",
    "LEFT JOIN · Subquery · COUNT DISTINCT",
    """
SELECT p.name,COUNT(DISTINCT w.variant_id) AS wins FROM platforms p
LEFT JOIN (SELECT o.* FROM v_offers o INNER JOIN v_catalog c
 ON c.id=o.variant_id AND o.total=c.price) w ON w.platform_id=p.id
GROUP BY p.id ORDER BY wins DESC,p.name""",
)
add(
    "Aylık değişim",
    "Seçilen SKU için aylık ortalamayı ve önceki gözlenen aya göre değişimi hesaplar.",
    "CTE · LAG · GROUP BY",
    """
WITH months AS (SELECT date_trunc('month',day)::date AS month,ROUND(AVG(low),2) AS mean
 FROM v_daily WHERE variant_id IN (SELECT id FROM variants WHERE sku=:sku) GROUP BY 1)
SELECT month,mean,ROUND(100*(mean/LAG(mean) OVER(ORDER BY month)-1),2) AS change_pct
FROM months ORDER BY month""",
)
add(
    "Fiyat oynaklığı",
    "Dönemde en az iki kez gözlenen fiyatların göreli standart sapmasını hesaplar.",
    "STDDEV_SAMP · BETWEEN · HAVING",
    """
SELECT v.sku,ROUND(100*STDDEV_SAMP(low)/AVG(low),2) AS volatility_pct
FROM v_daily d INNER JOIN variants v ON d.variant_id=v.id
WHERE day BETWEEN :start::date AND :end::date
GROUP BY v.id HAVING COUNT(*)>=2 ORDER BY volatility_pct DESC""",
)
add(
    "Dönemin dip fiyatı",
    "Güncel tutarı seçilen dönemin minimumuna eşit veya daha düşük seçenekleri bulur.",
    "Correlated Subquery · BETWEEN · MIN",
    """
SELECT sku,name,label,price FROM v_catalog c
WHERE price<=(SELECT MIN(low) FROM v_daily d WHERE d.variant_id=c.id
 AND day BETWEEN :start::date AND :end::date) ORDER BY price""",
)
add(
    "Kargo etkisi",
    "Kargo eklendiğinde sıralaması değişen teklifleri bulur.",
    "RANK · PARTITION BY · Subquery",
    """
SELECT * FROM (SELECT v.sku,o.platform,o.seller,o.price,o.shipping,o.total,
 RANK() OVER(PARTITION BY v.id ORDER BY o.price) AS raw_rank,
 RANK() OVER(PARTITION BY v.id ORDER BY o.total) AS final_rank
 FROM v_offers o INNER JOIN variants v ON v.id=o.variant_id) s
WHERE raw_rank<>final_rank ORDER BY sku,final_rank""",
)
add(
    "Stok denetimi",
    "Fiyatı girilmemiş, pasif veya tükenmiş ilanları ayırır.",
    "LEFT JOIN · CASE WHEN · IN",
    """
SELECT * FROM (SELECT l.id,v.sku,s.name,
 CASE WHEN NOT l.active THEN 'Pasif' WHEN h.id IS NULL THEN 'Eksik'
 WHEN h.stock=0 THEN 'Tükendi' ELSE 'Stokta' END AS status
 FROM listings l INNER JOIN variants v ON v.id=l.variant_id
 INNER JOIN sellers s ON s.id=l.seller_id LEFT JOIN v_latest h ON h.listing_id=l.id) t
WHERE status IN ('Pasif','Eksik','Tükendi')""",
)
add(
    "Katalog araması",
    "Metin, kategori, marka ve kargo dahil fiyat aralığı ile arar.",
    "LIKE · BETWEEN · CASE WHEN",
    """
SELECT sku,name,brand,category,label,price,
 CASE WHEN drop_pct>0 THEN 'Düştü' WHEN drop_pct<0 THEN 'Arttı' ELSE 'Sabit' END AS trend
FROM v_catalog WHERE LOWER(name||' '||brand||' '||label||' '||sku) LIKE LOWER(concat('%',:keyword::text,'%'))
AND category LIKE concat('%',:category::text,'%') AND brand LIKE concat('%',:brand::text,'%')
AND price BETWEEN :lo AND :hi ORDER BY price""",
)
add(
    "Marka ve kategori eşleşmeleri",
    "Arama ile eşleşen markaların hangi kategorilerde bulunduğunu gösterir.",
    "DISTINCT · INNER JOIN · LIKE",
    """
SELECT DISTINCT b.name AS brand,c.name AS category
FROM brands b INNER JOIN products p ON b.id=p.brand_id INNER JOIN categories c ON c.id=p.category_id
WHERE lower(b.name) LIKE lower(concat('%',:keyword::text,'%')) ORDER BY 1,2""",
)
add(
    "Güçlü satıcılar",
    "Puanı en az 4,50 olan ve aktif teklif veren satıcıları arar.",
    "DISTINCT · LIKE · IN · Subquery",
    """
SELECT DISTINCT s.name,p.name AS platform,s.rating FROM sellers s
INNER JOIN platforms p ON p.id=s.platform_id WHERE s.rating>=4.5
AND lower(s.name) LIKE lower(concat('%',:keyword::text,'%'))
AND s.id IN (SELECT seller_id FROM listings WHERE id IN (SELECT listing_id FROM v_offers))
ORDER BY rating DESC""",
)
add(
    "Katalog özeti",
    "Model, varyant, aktif teklif, platform, ölçüm ve alarm toplamlarını hesaplar.",
    "Subquery · COUNT · WHERE",
    """
SELECT (SELECT COUNT(*) FROM products) AS models,(SELECT COUNT(*) FROM variants) AS variants,
(SELECT COUNT(*) FROM v_offers) AS offers,(SELECT COUNT(*) FROM platforms) AS platforms,
(SELECT COUNT(*) FROM price_history) AS measurements,(SELECT COUNT(*) FROM alerts WHERE active) AS alarms,
(SELECT COUNT(*) FROM v_triggered) AS hits,(SELECT COUNT(*) FROM v_catalog WHERE drop_pct>0) AS falling""",
)
add(
    "Kategori dağılımı",
    "Farklı kategori seçeneklerinin payını karşılaştırır.",
    "LEFT JOIN · GROUP BY",
    """
SELECT c.name,COUNT(v.id) AS amount FROM categories c LEFT JOIN products p ON p.category_id=c.id
LEFT JOIN variants v ON v.product_id=p.id GROUP BY c.id ORDER BY amount DESC,c.name""",
)
add(
    "Günlük fiyat eğrisi",
    "Tek bir seçeneğin gün bazında görülen en düşük toplamını getirir.",
    "INNER JOIN · BETWEEN · ORDER BY",
    """
SELECT d.day,d.low FROM v_daily d INNER JOIN variants v ON v.id=d.variant_id
WHERE v.sku=:sku AND day BETWEEN :start::date AND :end::date ORDER BY d.day""",
)
add(
    "Fiyat dilimleri",
    "Satın alınabilen seçenekleri fiyat dilimlerine ayırır.",
    "CASE WHEN · GROUP BY · COUNT",
    """
SELECT CASE WHEN price<5000 THEN '1 · <5 bin' WHEN price<15000 THEN '2 · 5–15 bin'
 WHEN price<30000 THEN '3 · 15–30 bin' ELSE '4 · 30 bin+' END AS band,COUNT(*) AS amount
FROM v_catalog WHERE price IS NOT NULL GROUP BY 1 ORDER BY 1""",
)
add(
    "Puan ve teklif hacmi",
    "Satıcı puanları ile aktif teklif sayısını beraber gösterir.",
    "INNER JOIN · GROUP BY · COUNT",
    """
SELECT seller,platform,rating,COUNT(*) AS amount FROM v_offers GROUP BY seller,platform,rating ORDER BY 4 DESC""",
)
add(
    "Vitrin",
    "Her seçeneğin kargo dahil fiyatını, teklif sayısını ve referansını verir.",
    "View · ORDER BY",
    "SELECT * FROM v_catalog ORDER BY id",
)
add(
    "Teklif karşılaştırması",
    "Seçili seçeneğin güncel ve stoklu satıcı listesini verir.",
    "INNER JOIN · WHERE",
    """
SELECT o.* FROM v_offers o INNER JOIN variants v ON v.id=o.variant_id
WHERE v.sku=:sku ORDER BY total,rating DESC""",
)
add(
    "Kategoriler",
    "Katalog gezinme seçeneklerini sıralar.",
    "ORDER BY",
    "SELECT * FROM categories ORDER BY id",
)
add(
    "Günlük piyasa ortalaması",
    "Her gün gözlenen varyant minimumlarının ortalamasını gösterir.",
    "AVG · BETWEEN · GROUP BY",
    """
SELECT day,ROUND(AVG(low),2) AS mean FROM v_daily
WHERE day BETWEEN :start::date AND :end::date GROUP BY day ORDER BY day""",
)
add(
    "Fiyat avantajı",
    "Bütçeye uyan ve ücretsiz kargolu teklif sunan platformları bulur.",
    "DISTINCT · IN · BETWEEN",
    """
SELECT DISTINCT platform FROM v_offers WHERE shipping=0 AND total BETWEEN :lo AND :hi
AND variant_id IN (SELECT id FROM v_catalog WHERE offers>=:min_count) ORDER BY platform""",
)
add(
    "Vitrin grafik serileri",
    "Her seçeneğin son otuz günlük gözlemlerini döndürür.",
    "View · WHERE · ORDER BY",
    """
SELECT variant_id,day,low FROM v_daily WHERE day>=current_date-29 ORDER BY day""",
)
add(
    "Seçenek anahtarı",
    "Detay sayfasındaki sayısal kimliği ürün koduna dönüştürür.",
    "WHERE · Primary Key",
    "SELECT sku FROM variants WHERE id=:variant_id",
)
