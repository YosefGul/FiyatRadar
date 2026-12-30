-- D01 • Eğitim için üretilmiş sentetik örnekler. Gerçek mağaza verisi içermez.
BEGIN;
INSERT INTO categories(name,icon) VALUES ('Telefon','smartphone'),('Bilgisayar','laptop'),
 ('Kulaklık','headphones'),('Oyun','gamepad-2'),('Hoparlör','speaker'),('Aksesuar','mouse');
CREATE TEMP TABLE samples(sku text,category text,brand text,name text,label text,photo text,
 base numeric,discount numeric,description text) ON COMMIT DROP;
INSERT INTO samples VALUES
('MAX-P', 'Kulaklık', 'Apple', 'AirPods Max', 'Pembe', 'pink', '18499', '20', 'Kulak üstü tasarım • Aktif gürültü engelleme • Bluetooth'),
('13PM-128', 'Telefon', 'Apple', 'iPhone 13 Pro Max', 'Sierra Mavisi · 128 GB', 'ip3', '39999', '13', '6.7 inç ekran • Üçlü kamera • 5G'),
('XBOX-B', 'Oyun', 'Microsoft', 'Xbox Kablosuz Kontrolcü', 'Karbon Siyahı', 'pad', '2599', '21', 'Kablosuz bağlantı • Bluetooth • USB-C'),
('M2-256', 'Bilgisayar', 'Apple', 'MacBook Air M2', 'Gece Yarısı · 256 GB', 'mb', '31499', '14', '13.6 inç ekran • M2 çip • SSD'),
('MINI-Y', 'Hoparlör', 'Apple', 'HomePod mini', 'Sarı', 'speaker', '3799', '24', '360 derece ses • Wi-Fi • AirPlay'),
('SOLO-G', 'Kulaklık', 'Beats', 'Solo3', 'Altın', 'beatred', '6499', '22', 'Kulak üstü tasarım • Katlanabilir gövde • Bluetooth'),
('PRO-2', 'Kulaklık', 'Apple', 'AirPods Pro 2', 'Beyaz · USB-C', 'pods', '8999', '13', 'Kulak içi tasarım • Aktif gürültü engelleme • Bluetooth'),
('MAGIC-W', 'Aksesuar', 'Apple', 'Magic Mouse', 'Beyaz', 'mouse', '2499', '14', 'Kablosuz bağlantı • Multi-Touch yüzey • Bluetooth'),
('12-128', 'Telefon', 'Apple', 'iPhone 12', 'Mor · 128 GB', 'ip4', '21999', '12', '6.1 inç ekran • Çift kamera • 5G'),
('MAX-S', 'Kulaklık', 'Apple', 'AirPods Max', 'Gümüş', 'silver', '18999', '-3', 'Kulak üstü tasarım • Aktif gürültü engelleme • Bluetooth'),
('13PM-256', 'Telefon', 'Apple', 'iPhone 13 Pro Max', 'Sierra Mavisi · 256 GB', 'ip3', '42999', '8', '6.7 inç ekran • Üçlü kamera • 5G'),
('13PM-512', 'Telefon', 'Apple', 'iPhone 13 Pro Max', 'Sierra Mavisi · 512 GB', 'ip3', '45499', '-6', '6.7 inç ekran • Üçlü kamera • 5G'),
('M2-512', 'Bilgisayar', 'Apple', 'MacBook Air M2', 'Gece Yarısı · 512 GB', 'mb', '38499', '9', '13.6 inç ekran • M2 çip • SSD'),
('M2-1TB', 'Bilgisayar', 'Apple', 'MacBook Air M2', 'Gece Yarısı · 1 TB', 'mb', '42499', '-5', '13.6 inç ekran • M2 çip • SSD'),
('13-128', 'Telefon', 'Apple', 'iPhone 13', 'Pembe · 128 GB', 'ip5', '27499', '9', '6.1 inç ekran • Çift kamera • 5G'),
('13-256', 'Telefon', 'Apple', 'iPhone 13', 'Pembe · 256 GB', 'ip5', '29899', '6', '6.1 inç ekran • Çift kamera • 5G'),
('13-512', 'Telefon', 'Apple', 'iPhone 13', 'Pembe · 512 GB', 'ip5', '34499', '-2', '6.1 inç ekran • Çift kamera • 5G'),
('SOLO-R', 'Kulaklık', 'Beats', 'Solo3', 'Roze Altın', 'beats', '6899', '11', 'Kulak üstü tasarım • Katlanabilir gövde • Bluetooth'),
('12-64', 'Telefon', 'Apple', 'iPhone 12', 'Mor · 64 GB', 'ip4', '19699', '15', '6.1 inç ekran • Çift kamera • 5G'),
('12-256', 'Telefon', 'Apple', 'iPhone 12', 'Mor · 256 GB', 'ip4', '23499', '7', '6.1 inç ekran • Çift kamera • 5G');
-- D02 • Modelleri tekilleştir, SKU ile seçeneklerini bağla
INSERT INTO brands(name) SELECT DISTINCT brand FROM samples ORDER BY 1;
INSERT INTO products(brand_id,category_id,name,description)
 SELECT DISTINCT b.id,c.id,s.name,s.description FROM samples s JOIN brands b ON b.name=s.brand
 JOIN categories c ON c.name=s.category ORDER BY 3;
INSERT INTO variants(product_id,sku,label,photo)
 SELECT p.id,s.sku,s.label,s.photo FROM samples s JOIN brands b ON b.name=s.brand
 JOIN products p ON (p.name,p.brand_id)=(s.name,b.id)
 ORDER BY array_position(ARRAY['MAX-P','13PM-128','XBOX-B','M2-256','MINI-Y','SOLO-G','PRO-2','MAGIC-W','12-128','MAX-S','13PM-256','13PM-512','M2-512','M2-1TB','13-128','13-256','13-512','SOLO-R','12-64','12-256'],s.sku);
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
