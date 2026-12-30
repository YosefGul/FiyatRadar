"""Build a reproducible SQL dataset from catalog.csv. Does not access the database."""

from pathlib import Path
import csv

root = Path(__file__).resolve().parents[1]
data = list(csv.DictReader((root / "Data/catalog.csv").open(encoding="utf8")))


def q(v):
    return "'" + v.replace("'", "''") + "'"


def vals(r):
    return "(" + ", ".join(map(q, r.values())) + ")"


assert len(set(r["sku"] for r in data)) == len(data)
sql = (
    """-- D01 • Eğitim için üretilmiş sentetik örnekler. Gerçek mağaza verisi içermez.
BEGIN;
INSERT INTO categories(name,icon) VALUES ('Telefon','smartphone'),('Bilgisayar','laptop'),
 ('Kulaklık','headphones'),('Oyun','gamepad-2'),('Hoparlör','speaker'),('Aksesuar','mouse');
CREATE TEMP TABLE samples(sku text,category text,brand text,name text,label text,photo text,
 base numeric,discount numeric,description text) ON COMMIT DROP;
INSERT INTO samples VALUES
"""
    + ",\n".join(map(vals, data))
    + """;
-- D02 • Modelleri tekilleştir, SKU ile seçeneklerini bağla
INSERT INTO brands(name) SELECT DISTINCT brand FROM samples ORDER BY 1;
INSERT INTO products(brand_id,category_id,name,description)
 SELECT DISTINCT b.id,c.id,s.name,s.description FROM samples s JOIN brands b ON b.name=s.brand
 JOIN categories c ON c.name=s.category ORDER BY 3;
INSERT INTO variants(product_id,sku,label,photo)
 SELECT p.id,s.sku,s.label,s.photo FROM samples s JOIN brands b ON b.name=s.brand
 JOIN products p ON (p.name,p.brand_id)=(s.name,b.id)
 ORDER BY array_position(ARRAY["""
    + ",".join(q(r["sku"]) for r in data)
    + """],s.sku);
-- D03 • Beş platform ve bağımsız satıcılar
INSERT INTO platforms(name,search_url) VALUES
 ('Amazon','https://www.amazon.com.tr/s?k='),('Hepsiburada','https://www.hepsiburada.com/ara?q='),
 ('Trendyol','https://www.trendyol.com/sr?q='),('MediaMarkt','https://www.mediamarkt.com.tr/tr/search.html?query='),
 ('N11','https://www.n11.com/arama?q=');
INSERT INTO sellers(platform_id,name,rating) VALUES
 (1,'Atlas Teknoloji',4.85),(2,'TeknoPark',4.72),(3,'Sepet Elektronik',4.65),
 (4,'Merkez Mağaza',4.91),(5,'Dijital Nokta',4.39),(1,'Mavi Piksel',4.57),(3,'Kuzey Bilişim',4.24);
INSERT INTO listings(variant_id,seller_id)
 SELECT v.id,s.id FROM variants v CROSS JOIN sellers s WHERE s.id<=5 OR (s.id=6 AND v.id%3=0) OR (s.id=7 AND v.id%4=0);
-- D04 • Her ilanda 120 gün. Fiyat eğilimi, kısa dalgalanmalar, kargo ve stok farklıdır.
INSERT INTO import_logs(source) VALUES ('Data/catalog.csv • Sentetik fiyat serisi');
WITH series AS (
 SELECT l.id,v.id AS vid,l.seller_id AS sid,d,s.base,s.discount,
 CASE WHEN l.seller_id IN (2,5) THEN 79.90 ELSE 0 END AS ship,
 ((l.seller_id-1+(v.id-1)*4+CASE WHEN v.id IN (9,14) THEN 1 ELSE 0 END)%5) + CASE WHEN l.seller_id>5 THEN 2 ELSE 0 END AS premium
 FROM listings l JOIN variants v ON v.id=l.variant_id JOIN samples s ON s.sku=v.sku
 CROSS JOIN generate_series(0,119) d)
INSERT INTO price_history(listing_id,price,shipping,stock,observed_at,import_id)
 SELECT id,round(base*(1+discount/(100-discount)*least(1,d/29.0)
 + CASE WHEN d IN (0,29) THEN 0 ELSE 0.028*sin(d*0.49+vid)+0.013*cos(d*sid)+0.009*sin(d*3.7) END
 + premium*0.022))-ship,ship,CASE WHEN premium>0 AND (d+vid+sid)%17=0 THEN 0 ELSE 1+(d+vid+sid)%36 END,
 (current_date-d)::timestamp AT TIME ZONE 'Europe/Istanbul',1 FROM series;
UPDATE import_logs SET accepted=(SELECT count(*) FROM price_history) WHERE id=1;
-- D05 • Yapay kullanıcılar oturum açamaz. Yönetici ilk çalıştırmada ayrı oluşturulur.
INSERT INTO users(email) SELECT 'demo'||g||'@example.invalid' FROM generate_series(1,32) g;
INSERT INTO profiles(user_id,display_name) SELECT id,'Ziyaretçi '||id FROM users;
INSERT INTO favorites(user_id,variant_id) SELECT u.id,v.id FROM users u CROSS JOIN variants v
 WHERE v.id<18 AND (u.id+v.id)%(2+v.id%7)=0;
INSERT INTO alerts(user_id,variant_id,target)
 SELECT f.user_id,f.variant_id,round(s.base*(0.88+(f.user_id%5)*0.04))
 FROM favorites f JOIN variants v ON v.id=f.variant_id JOIN samples s ON v.sku=s.sku WHERE f.id%3=0;
COMMIT;
"""
)
(root / "SourceCode/sql/02-seed.sql").write_text(sql)
