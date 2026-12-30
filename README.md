# FiyatRadar

**Ürün fiyat karşılaştırma ve takip sistemi** · Veritabanı Yönetim Sistemleri dönem projesi  
**Grup** · Kerem Taha YURTLU ve Yusuf İhsan GÜL  
**Depo** · [YosefGul/FiyatRadar](https://github.com/YosefGul/FiyatRadar)

Aynı ürün seçeneğinin stokta olan tekliflerini kargo dahil tutara göre karşılaştırır. Günlük en düşük fiyatlar, hedef alarmları, favoriler ve SQL raporları PostgreSQL'den gelir. Veriler eğitim amacıyla üretilmiştir. Fiyatlar gerçek piyasa teklifi değildir. Bağlantılar mağazada ürün araması açar.

![Keşif ana sayfası](Docs/screens/kesif.jpg)

## Kurulum

Docker Engine veya Docker Desktop, Docker Compose v2+, Python 3.10+ ve ilk kurulumda internet gerekir. Linux ve macOS betiği curl kullanır. Terminali proje klasöründe açın.

**Linux ve macOS**

```bash
bash baslat.sh
```

**Windows PowerShell**

```powershell
python Scripts/configure.py
python Scripts/assets.py
docker compose up --build -d --wait
```

Windows için aynı akış `baslat.ps1` içinde de bulunur. Windows'ta Python komutu `py` ise ilk iki adımda bunu kullanın. Sadece PostgreSQL verileri Docker biriminde kalır. İlk açılışta 120 günlük seri kurulum gününe göre üretilir. Aynı kurulumun sonraki açılışlarında veriler korunur.

| Yerel bağlantı | Kullanım |
|---|---|
| [Keşif](http://127.0.0.1:8217/) | Arama, filtreleme ve fiyat karşılaştırma |
| [Katalog](http://127.0.0.1:8217/#/katalog) | Kategori, marka ve bütçe |
| [Yönetim paneli](http://127.0.0.1:8217/#/panel) | 8 gösterge ve 6 grafik |
| [SQL ve raporlar](http://127.0.0.1:8217/#/sql) | 30 sabit sorgu, parametreler, CSV ve yazdırma |
| [Veri yönetimi](http://127.0.0.1:8217/#/yonetim) | 11 kaynakta düzenleme ve aktarım günlüğü |
| [API şeması](http://127.0.0.1:8217/docs) | FastAPI uçları |

**Yönetici** hesabı `admin@radar.test` adresindedir. Parola ilk kurulumda yerel `.env` içindeki `ADMIN_PASSWORD` alanına rastgele yazılır. Hesap simgesinden veya veri yönetiminden giriş yapın. Kullanıcı hesabı için Kayıt ol düğmesini seçin. Başlangıçtaki 32 yapay hesabın parolası yoktur. Kişisel profil ve alarmlar oturum gerektirir. Yönetici parolası profil üzerinden değişirse içe aktarma betiği için yerel ayarı da güncelleyin. `.env` dosyasını paylaşmayın. Veritabanı birimi korunurken silmeyin. Yönetici parolası yalnızca ilk hesap oluşturulurken bu dosyadan okunur.

Uygulama yalnız yerel makineye açılır. Port çakışırsa ilk başlatmadan önce `python3 Scripts/configure.py` çalıştırıp `.env` içindeki WEB_PORT ve DB_PORT değerlerini değiştirebilirsiniz. Varsayılan veritabanı bağlantısı 127.0.0.1, 55489, fiyatradar, radar ve yerel DB_PASSWORD ile yapılır.

```bash
docker compose ps
docker compose logs --tail 40 web
docker compose stop
docker compose start
```

## Kullanım ve sunum

1. Keşif sayfasındaki AirPods Max ürününü açın. Pembe ve gümüş seçeneklerin SKU ve tekliflerini karşılaştırın. Ürün varyantı modelin renk, kapasite gibi özelliklerle ayrılmış satış seçeneğidir.
2. Grafikte 7, 30, 90 gün veya 1 yılı seçin. Geçerli günün en son fiyatıyla o gün içinde görülen en düşük fiyat farklı olabilir. Boş tarihlere fiyat uydurulmaz.
3. Kayıt olun. Kalbe dokunun. Hedef fiyatı en ucuz teklife eşit ayarlayın. Alarmlarım ekranında eşleşmeyi kontrol edin. Alarm durumu veriler yeniden alındığında hesaplanır. Harici e-posta veya SMS gönderilmez.
4. Yönetim panelinden SQL ve raporlar bölümüne geçin. S02 ile iki tarih, S16 ile fiyat aralığı seçin. S14 ile kargonun sıralamaya etkisini gösterin. Çalıştır, CSV ve Yazdır düğmelerini kullanın.
5. Yönetici olarak Yeni kayıt ile bir fiyat ölçümü girin. Zamanı boş bırakırsanız sunucu saati kullanılır. Düzenle, veri hatasını düzeltir. Tarihçeyi korumak için değişen fiyatı **yeni kayıt** olarak girin. Ürün ve seçenek ekledikten sonra bir satıcı ilanı ve ölçüm oluşturun.
6. CSV aktar bölümünden örnek dosyayı indirin. [Data/prices.csv](Data/prices.csv) ilk denemede iki geçerli satır, bir tekrar ve bir negatif fiyat içerir. Yineleme durumunda aynı ilan ve zaman atlanır. Form hatalarını ve aktarım günlüğünü gösterin.

![Ürün sayfası](Docs/screens/urun.jpg)
![Analiz ekranı](Docs/screens/panel.jpg)
![SQL paneli](Docs/screens/sql.jpg)

## Veri modeli ve proje yapısı

| Dosya | İşlev |
|---|---|
| [Project_Report.pdf](Project_Report.pdf) | İş kuralları, veri sözlüğü, testler, SQL açıklamaları ve önerilen iş bölümü |
| [ER_Diagram.pdf](ER_Diagram.pdf) | 14 ilişkili tablo, anahtarlar ve kardinaliteler |
| [TumKodlar.sql](TumKodlar.sql) | Kurulum, 5 görünüm, sentetik veri, 30 SELECT ve 11'er INSERT, UPDATE, DELETE örneği |
| [Database.backup](Database.backup) | PostgreSQL özel biçimli temiz ders yedeği |
| [SourceCode](SourceCode) | Python 3.12, FastAPI, psycopg, PostgreSQL 16, HTML, CSS, JavaScript ve Chart.js |
| [Scripts](Scripts) | Veri hazırlama, aktarım, test ve rapor üretimi |
| [Docs/tests.json](Docs/tests.json) | 30 doğrulamanın amacı, işlemi, beklenen ve gerçekleşen sonuçları |
| [Docs/Sunum.md](Docs/Sunum.md) | Canlı gösterim sırası ve teknik açıklamalar |

Kurulumda Docker, SourceCode/sql altındaki iki dosyayı sırasıyla çalıştırır. TumKodlar.sql ve Database.backup alternatif kurulum yöntemleridir. **Aynı veritabanına üçünü birlikte uygulamayın.** Aşağıdaki örnekler çalışan Docker veritabanı içinde iki ayrı yeni veritabanı oluşturur. İsimler önceden kullanılıyorsa farklı boş bir geliştirme ortamı seçin. Komutlar Bash içindir.

```bash
docker compose exec -T db psql -X -U radar -d postgres -v ON_ERROR_STOP=1 < TumKodlar.sql
docker compose exec -T db createdb -U radar radar_kopya
docker compose exec -T db pg_restore -U radar -O -x --exit-on-error -d radar_kopya < Database.backup
docker compose exec -T db psql -U radar -d radar_kopya -c 'SELECT count(*) FROM price_history'
```

TumKodlar.sql psql komutları içerir ve fiyatradar_ders veritabanını oluşturur. Deneme DML işlemleri ROLLBACK ile geri alınır. Yedek 13.320 fiyat içerir. Yedeğin tarihleri sabittir. Son 30 gün gibi hareketli dönemler için yeni Compose kurulumu veya yeni veri aktarımı tercih edilebilir. Kullanıcı parolaları ve oturumlar temiz ders yedeğinde bulunmaz.

## Kaynaklar ve otomatik aktarım

- [Katalog](Data/catalog.csv), [örnek aktarım](Data/prices.csv) ve [veri üreticisi](Scripts/seed.py) bu proje için hazırlanmıştır. Hesaplar, stoklar, satıcılar ve fiyat geçmişi sentetiktir. Canlı web kazıma kullanılmaz.
- [Apple Store](https://www.apple.com/tr/store) ürün görsellerinin kaynak kimlikleri [Data/photos.csv](Data/photos.csv) dosyasında, CDN adres yapısı [Scripts/assets.py](Scripts/assets.py) içindedir. [Örnek görsel kaynağı](https://store.storeimages.cdn-apple.com/4982/as-images.apple.com/is/airpods-max-select-pink-202011?wid=940&hei=940&fmt=png-alpha). Ürün görselleri yerel önbelleğe alınır. Alınamayan görselin yerine kategori simgesi gösterilir. İlgili markalar ve görsel hakları sahiplerine aittir.
- [PostgreSQL](https://www.postgresql.org/docs/16/), [FastAPI](https://fastapi.tiangolo.com/), [Psycopg](https://www.psycopg.org/psycopg3/docs/), [Chart.js](https://www.chartjs.org/), [Lucide](https://lucide.dev/), [Fontsource](https://fontsource.org/). Paket lisansları Docs klasöründedir.
- Türkçe metin için UTF-8 CSV kullanın. İlk satır `listing_id,price,shipping,stock,observed_at` olmalıdır. ISO 8601 zaman damgasına saat dilimi ekleyin. Tek aktarım en çok 5.000 satır ve 900 KB alır. Zamanlanmış görevler aşağıdaki aktarım komutunu çağırabilir. Aynı dosyanın tekrarı ikinci bir fiyat oluşturmaz.

```bash
python3 Scripts/import_prices.py Data/prices.csv
```

## Testler ve yeniden üretim

Çalışan Compose veritabanına ve proje kökündeki .env dosyasına ihtiyaç vardır. Testler rastgele adlandırılmış geçici veritabanlarını oluşturup sonunda kaldırır. Ana uygulama veritabanını değiştirmezler. Tarayıcı testi ekran görüntülerini yeniler.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python Scripts/test_system.py
python Scripts/browser.py
python Scripts/seed.py
python Scripts/booklet.py
python Scripts/diagram.py
python Scripts/report.py
```

Chrome zaten kuruluysa Playwright tarayıcısı yerine CHROME ortam değişkeniyle tarayıcının tam yolunu belirtebilirsiniz. Rapor ve testlerde yapay zekâ destekli geliştirme kullanılmıştır. Her iki üyenin tasarımı, sorguları ve kodu inceleyip kendi katkılarını kendi hesaplarıyla belgelemesi beklenir.
