"""Create the course report and diagram with Chromium. Private identifiers stay local."""

from pathlib import Path
from html import escape as e
import json, os, sys, tempfile
from playwright.sync_api import sync_playwright
from diagram import diagram, tables, root

sys.path.insert(0, str(root))
from SourceCode.queries import queries

repo = "https://github.com/YosefGul/FiyatRadar"
members = ["Kerem Taha YURTLU", "Yusuf İhsan GÜL"]
numbers = os.getenv("STUDENT_NUMBERS", "").split(",")
pages = []


def page(section, title, body):
    pages.append(
        f'<div class="page"><header><b>FiyatRadar</b> <span>{section}</span></header><h1>{title}</h1>{body}<footer>Veritabanı Yönetim Sistemleri &nbsp; / &nbsp; Dönem projesi <b>{len(pages) + 1:02}</b></footer></div>'
    )


def table(head, rows):
    return (
        "<table><thead><tr>"
        + "".join(f"<th>{e(k)}</th>" for k in head)
        + "</tr></thead><tbody>"
        + "".join(
            "<tr>" + "".join(f"<td>{e(str(c))}</td>" for c in row) + "</tr>"
            for row in rows
        )
        + "</tbody></table>"
    )


def img(file):
    return f'<img src="{(root / ("Docs/screens/" + file + ".jpg")).as_uri()}">'


def link(url):
    return f'<a href="{url}">{url}</a>'


styles = """
@page{size:A4;margin:0}
*{box-sizing:border-box}
body{margin:0;color:#22242a;font:14px/1.55 'DejaVu Sans',Arial,sans-serif}
.page{position:relative;width:210mm;height:296mm;padding:15mm 16mm 18mm;break-after:page}
.page:last-child{break-after:auto}
header,footer{display:flex;justify-content:space-between;align-items:baseline;font-size:12px;color:#595952}
header{border-bottom:1px solid #ddd;padding-bottom:11px}header b{font-size:19px;letter-spacing:-.9px;color:#21201d}
footer{position:absolute;bottom:10mm;left:16mm;right:16mm;border-top:1px solid #dedede;padding-top:9px;font-size:11px}
h1{font-size:31px;letter-spacing:-1.4px;line-height:1.16;margin:26px 0 21px}
h2{font-size:19px;letter-spacing:-.55px;margin:21px 0 7px}
p{margin:8px 0 14px}
table{width:100%;border-spacing:0;font-size:12px;line-height:1.4}
td,th{padding:8px 9px;vertical-align:top;text-align:left;border-bottom:1px solid #e5e5e5}
th{background:#f8e5dc}td:first-child{font-weight:700;color:#393935}
.qa td,.qa th{padding:8px 5px;font-size:11.5px}.qa td:last-child{color:#156650}
.dict td{padding:5px 7px;font-size:11.5px}
.lead{font-size:17px;line-height:1.56;color:#3c3e43}
.hero{background:#ffe3d4;border-radius:25px;margin:30px 0;padding:50px 33px}
.hero h2{font-size:72px;letter-spacing:-5px;margin:0}
.hero p{font-size:23px}.hero b{color:#ba3514}
a{color:#17615a;overflow-wrap:anywhere}
pre{font:11.7px/1.36 'DejaVu Sans Mono',monospace;background:#f5f5f5;padding:10px 13px;border-radius:7px;white-space:pre-wrap;overflow-wrap:anywhere;margin:7px 0 15px}
img{width:100%;border:1px solid #ddd;border-radius:10px}
h3{font-size:16px;margin:15px 0 5px}small{font-size:11.6px;color:#166856}
.query p{font-size:12.5px;margin:3px 0} .page svg{width:100%}
.note{border-left:4px solid #fa5227;background:#fff6ee;padding:15px 18px;margin-block:19px}
"""
page(
    "VERİTABANI YÖNETİM SİSTEMLERİ",
    "Dönem projesi",
    """
<div class="hero"><b>WEB UYGULAMASI &nbsp; / &nbsp; POSTGRESQL</b><h2>FiyatRadar</h2><p>Ürün fiyat karşılaştırma ve takip sistemi</p></div>
<p class="lead">Aynı ürün seçeneğini hangi mağaza daha uygun fiyata sunuyor? Bugünkü fiyat, son 30 günün fiyatlarına göre nerede duruyor?</p>
<h2>Proje grubu</h2>"""
    + table(
        ["Öğrenci", "Numara"] if len(numbers) == 2 else ["Öğrenci"],
        [
            [member, numbers[i]] if len(numbers) == 2 else [member]
            for i, member in enumerate(members)
        ],
    )
    + f"<h2>Kaynak kodu</h2>{link(repo)}<p>PostgreSQL 16 · Python 3.12 · FastAPI · JavaScript · Chart.js</p>",
)
page(
    "01   /   İHTİYAÇ ANALİZİ",
    "Satın alma kararının üç adımı",
    """
<p class="lead">Farklı platformlarda aynı model adıyla sunulan ürünlerin depolama kapasitesi, rengi, kargo maliyeti veya stok durumu değişebilir. Karşılaştırmanın birimi benzersiz ürün seçeneğidir.</p>
<h2>1 &nbsp; Doğru ürünü bulmak</h2>
<p>Ziyaretçi ürün adı, SKU, kategori veya markayla arar. Örneğin 128 GB ve 256 GB telefonlar aynı modele bağlı iki seçenek olarak listelenir. Seçenek değiştiğinde teklifler ve grafik beraber yenilenir.</p>
<h2>2 &nbsp; Ödenecek tutarı karşılaştırmak</h2>
<p>Her ilan için en son fiyat kaydı seçilir. İlan pasifse veya bu kayıtta stok sıfırsa teklif listeden çıkar. Böylece eski bir stok kaydı fiyatı yanlışlıkla düşürmez. Kalan tekliflerde fiyat ve kargo toplanır. Sıralama toplam tutara veya satıcı puanına göre değiştirilebilir.</p>
<h2>3 &nbsp; Uygun zamanı seçmek</h2>
<p>Üye bir seçeneği favorilerine ekleyebilir veya hedef tutar tanımlar. Güncel toplam hedefe eşit veya altındaysa alarm uygulama içinde görünür. Bir fiyat değiştiğinde gösterge bir sonraki veri isteğinde yenilenir.</p>
<div class="note"><b>Kapsam</b><br>Satın alma işlemi uygulama dışında gerçekleşir. Ödeme, canlı mağaza entegrasyonu ve harici bildirim gönderimi bu sürümün kapsamı dışındadır.</div>
<h2>Uygulama katmanları</h2>"""
    + table(
        ["Katman", "Sorumluluk"],
        [
            [
                "Tarayıcı",
                "HTML, CSS, JavaScript ve Chart.js ile katalog, profil, grafik, filtre ve yönetim işlemleri.",
            ],
            [
                "FastAPI",
                "Kimlik doğrulama, yetki kontrolü, CSV işleme, sorgu parametreleri ve işlem sınırları.",
            ],
            [
                "PostgreSQL",
                "İlişkiler, kısıtlar, tarihçe, beş görünüm ve sorgu sonuçları.",
            ],
        ],
    ),
)
rules = [
    ("Ürün adı boş olamaz", "Ürün formunda yalnız boşluk gir."),
    ("SKU tektir", "MAX-P koduyla yeni seçenek ekle."),
    ("Fiyat sıfırdan büyük olmalı", "Ölçüm fiyatına sıfır gir."),
    ("Kargo negatif olamaz", "Kargo tutarını −5 yap."),
    ("Stok negatif olamaz", "Stok alanına −1 gir."),
    ("İleri tarihli ölçüm engellenir", "Ertesi günün tarihini seç."),
    ("İlan ve zaman birlikte tektir", "Aynı CSV dosyasını iki kez aktar."),
    ("Stoksuz teklifler elenir", "Bir ilana sıfır stoklu güncel kayıt ekle."),
    ("Kargo toplam tutara eklenir", "S14 ile sıra değişimini doğrula."),
    ("Bağlı kategori korunur", "Telefon kategorisini silmeyi dene."),
    ("E-posta tektir", "Aynı hesap ile yeniden kayıt ol."),
    ("Favori çifti tektir", "Üye ve seçeneği yönetimde tekrar ekle."),
    ("Hedef pozitif olmalı", "Alarm formuna sıfır gir."),
    ("Eşik eşitlikte de gerçekleşir", "Hedefe en düşük fiyatı yaz."),
    ("Yalnız yönetici veri yönetebilir", "Üye hesabıyla yönetim ekranını aç."),
    ("Satıcı puanı 0 ile 5 arasındadır", "Satıcıya 6 puan vermeyi dene."),
]
page(
    "02   /   BÜTÜNLÜK",
    "İş kuralları ve canlı gösterim",
    table(["No", "Kural", "Gösterim"], [(i + 1, *r) for i, r in enumerate(rules)])
    + """<h2>İşlem sınırları</h2><p>Üye ile profil aynı işlemde oluşturulur. Hata oluştuğunda ikisi de geri alınır. CSV içe aktarmada her satır ayrı bir kayıt noktası kullanır. Okunamayan bir fiyat, geçerli diğer satırların aktarılmasını engellemez.</p>
<h2>Yetkilendirme</h2><p>Parolalar bcrypt özetiyle saklanır. Oturum belirteci HttpOnly çerezde taşınır ve veritabanında özeti tutulur. Analiz ekranı yalnızca sunucuda tanımlanmış sorguları salt okunur bir işlemde çalıştırır.</p>""",
)
page(
    "03   /   VERİ MODELİ",
    "Varlıklar ve ilişkiler",
    diagram()
    + """
<h2>Kardinaliteler</h2>
<p><b>1:1</b> — profiles.user_id aynı anda PK ve FK görevindedir. Bir kullanıcı en çok bir profil alır. Uygulama kayıt sırasında profil de açar.</p>
<p><b>1:N</b> — Bir modelin birden çok seçeneği, bir ilanın birden çok ölçümü olabilir. Her ölçüm tek ilana bağlıdır. Manuel ölçümde import_id boş kalabilir.</p>
<p><b>N:N</b> — Kullanıcılar ve seçenekler favorites ile, satıcılar ve seçenekler listings ile bağlanır. Aynı çiftin ikinci bir kaydı UNIQUE kısıtıyla engellenir.</p>
<div class="note">Büyütülebilir bağımsız şema ER_Diagram.pdf dosyasındadır. Bileşik benzersizlikler SQL şemasında tanımlıdır.</div>""",
)
descriptions = [
    "Kategori listesi ve gezinme simgesi",
    "Üretici veya marka",
    "Model bilgileri ve ortak özellikler",
    "Karşılaştırma birimi, stok kodu ve görsel",
    "Mağaza ve ürün arama adresi",
    "Platforma bağlı satıcı ve puanı",
    "Tek seçenek için satıcı teklifi",
    "Aktarım kaynağı, zamanı ve sayıları",
    "Fiyat, kargo, stok ve zaman gözlemi",
    "Üyelik ve erişim rolü",
    "Görünen ad ve para birimi",
    "Üyenin izleme listesi",
    "Fiyat eşiği ve etkinlik",
    "Oturum özeti ve son geçerlilik zamanı",
]
for ix, keys in enumerate([list(tables)[:5], list(tables)[5:9], list(tables)[9:]]):
    rows = []
    for name in keys:
        for j, (col, typ, mark, fk, required) in enumerate(tables[name]):
            rows.append(
                [
                    name if j == 0 else "",
                    col,
                    typ,
                    ("Zorunlu" if required else "İsteğe bağlı"),
                    (mark + " " + fk).strip(),
                ]
            )
    page(
        "04   /   VERİ SÖZLÜĞÜ",
        ["Ürün kataloğu", "Teklifler ve ölçümler", "Üyelik ve takip"][ix],
        '<div class="dict">'
        + table(["Tablo", "Alan", "Tip", "Değer", "Anahtar / Hedef"], rows)
        + "</div><h2>Tabloların görevleri</h2>"
        + table(
            ["Tablo", "Görev"], [(n, descriptions[list(tables).index(n)]) for n in keys]
        ),
    )
page(
    "05   /   VERİ HAZIRLAMA",
    "Normalizasyon ve veri aktarımı",
    """
<h2>Üçüncü normal form</h2>
<p><b>1NF.</b> Her ilanda bir seçenek ve bir satıcı bulunur. Fiyatlar gün sütunlarına yayılmaz. Her gözlem, ilan kimliği ve zamanıyla ayrı kayıt olur. Açıklama tek metin alanıdır.</p>
<p><b>2NF.</b> Aday anahtar olan (listing_id, observed_at) çifti ilgili fiyatı, stok ve kargo tutarını birlikte belirler. Mağazanın sabit nitelikleri gözlem tablosuna yazılmaz.</p>
<p><b>3NF.</b> Platformun arama adresi platform kimliğine bağlıdır. Satıcıdan platforma, ilandan satıcıya yabancı anahtarlar izlenir. Kategori ve marka adları yalnız kendi tablolarında saklanır. Toplam maliyet ve indirim oranları sorgu sırasında hesaplanır.</p>
<h2>Örnek veri üretimi</h2>
<p>Data/catalog.csv dosyasındaki 20 seçeneğin her biri bir taban tutar ve eğilim içerir. Scripts/seed.py modelleri tekilleştirir. SQL üreticisi 111 ilan için 120 gün boyunca fiyat dalgalanması, stok ve kargo ekler. 13.320 gözlem, altı kategori ve beş platformla deneme yapılır. 32 yapay üyenin oturum açacak şifresi yoktur.</p>
<div class="note"><b>Veri niteliği</b><br>Fiyatlar, ilişkiler, satıcı puanları ve hesaplar eğitim amacıyla üretilmiştir. Mağaza adları gösterim amaçlıdır. Bulgular gerçek piyasa ölçümü olarak yorumlanamaz.</div>
<h2>Yeni ölçüm almak</h2>
<p>Yönetici CSV yükler veya Scripts/import_prices.py çalıştırılır. Alanlar ilan numarası, fiyat, kargo, stok ve ölçüm zamanıdır. Eksik alan, geçersiz ilan, zaman tekrarı ve negatif değerler kontrol edilir. Kabul ve ret sayıları import_logs tablosuna kaydedilir.</p>
<p>Dosya kaynağı ve üretim yöntemi depoda bulunur.<br>"""
    + link(repo + "/tree/main/Data")
    + "</p>",
)
page(
    "06   /   SQL TASARIMI",
    "Görünümler ve sorgu kapsamı",
    table(
        ["Görünüm", "Hesaplama"],
        [
            ("v_latest", "DISTINCT ON ile her ilan için en son gözlemi seçer."),
            (
                "v_offers",
                "Güncel gözlemi etkin ilanlara, satıcılara ve platformlara bağlar.",
            ),
            (
                "v_daily",
                "İstanbul gününe göre gözlenen en düşük kargo dahil fiyatı bulur.",
            ),
            (
                "v_catalog",
                "Satışı olmayan seçenekleri de korur. Referans son 30 gündeki ilk günlük minimumdur.",
            ),
            (
                "v_triggered",
                "Hedefe ulaşmış aktif alarmları güncel tekliflerden türetir.",
            ),
        ],
    )
    + """
<h2>Tekniklerin yerleri</h2>"""
    + table(
        ["Teknik", "TumKodlar.sql içindeki örnekler"],
        [
            ("INSERT, UPDATE, DELETE", "E01–E11, G01–G11, X01–X11. Her biri 11 işlem."),
            ("WHERE ve ORDER BY", "S01–S05, S07, S08, S11–S18 ve diğerleri."),
            ("DISTINCT", "S17, S18, S28. Ayrıca S05 ve S10 içinde COUNT DISTINCT."),
            ("LIKE, BETWEEN, IN", "S16–S18, S02, S08, S12, S13, S15, S21, S27, S28."),
            ("INNER JOIN", "S01, S02, S05, S06, S08, S09, S12, S14, S17, S18."),
            ("LEFT JOIN", "S06, S07, S10, S15, S20."),
            ("Üç veya daha fazla tablo", "S06, S15, S17, S20, V02, V04."),
            ("GROUP BY, HAVING", "S02, S05, S06, S08, S12 ve V05."),
            ("COUNT, SUM, AVG, MIN, MAX", "S05, S08, S09."),
            ("Alt sorgu", "S01, S03, S04, S08, S10, S11, S13, S14, S15."),
            ("İlişkili alt sorgu", "S01, S03, S13."),
            ("CASE WHEN", "S15, S16, S22."),
        ],
    )
    + """<p>Ek A’da web ekranındaki parametreli sorgular yer alır. TumKodlar.sql aynı sorguları örnek değerlerle çalıştırır. Ekleme, düzenleme ve silme örnekleri işlem sonunda geri alınır.</p>""",
)
for i, (title, key, heading, text) in enumerate(
    [
        (
            "Keşif ve arama",
            "kesif",
            "Başlangıç noktası",
            "Öne çıkan ürünün fiyatı, referansı ve küçük grafiği PostgreSQL verileriyle oluşur. Kategori çubuğu, metin araması ve en düşük / en yüksek fiyat alanları katalogdaki seçenekleri daraltır.",
        ),
        (
            "Seçenek ve fiyat geçmişi",
            "urun",
            "Gözlenen fiyat ile güncel fiyat",
            "Üst kısımda en son stoklu teklifler karşılaştırılır. Grafik seçilen dönemdeki günlük minimumları gösterir. Bir ürün sabah daha ucuz olup öğleden sonra pahalanırsa grafikteki son minimum ile güncel teklif farklı olabilir.",
        ),
        (
            "Yönetim paneli",
            "panel",
            "Sekiz gösterge ve altı grafik",
            "S19 sayımları besler. S27, S20, S10, S22, S23 ve S06 sırasıyla çizgi, halka, yatay çubuk, sütun, dağılım ve kutupsal alan grafiklerini üretir. Alt bölüm S02 sonuçlarını listeler.",
        ),
        (
            "SQL ve raporlar",
            "sql",
            "Tekrarlanabilir analiz",
            "Sorgu numarası, amaç, kullanılan teknik, kod ve parametreler aynı ekranda bulunur. Tarih aralığı değiştirilip tekrar çalıştırılabilir. Sonuç tablosu kayıt sayısıyla gelir ve CSV olarak indirilebilir.",
        ),
        (
            "Kayıt yönetimi",
            "yonetim",
            "Veri yaşam döngüsü",
            "11 kaynakta ekleme, güncelleme, silme ve listeleme vardır. Aktarım günlüğü salt okunurdur. Yeni fiyat için yeni kayıt eklenir. Düzenleme seçeneği veri hatası düzeltmek içindir. Üye yönetimi ve aktarım yalnız yöneticiye açıktır.",
        ),
    ]
):
    page(
        "07   /   WEB UYGULAMASI", title, img(key) + f"<h2>{heading}</h2><p>{text}</p>"
    )
tests = json.loads((root / "Docs/tests.json").read_text())
for i in range(0, len(tests), 15):
    page(
        "08   /   DOĞRULAMA",
        f"Entegrasyon testleri · {i + 1}–{i + 15}",
        '<div class="qa">'
        + table(
            ["No", "Amaç", "İşlem", "Beklenen", "Gerçekleşen", "Durum"],
            tests[i : i + 15],
        )
        + "</div><p>Scripts/test_system.py geçici bir PostgreSQL veritabanı oluşturur. HTTP durumları ve veri değerleri API yanıtlarından karşılaştırılır. Sonuç dosyası Docs/tests.json ile birlikte saklanır.</p>",
    )
page(
    "09   /   SONUÇ",
    "Değerlendirme ve görev planı",
    """
<h2>Sonuçların yorumu</h2>
<p>Başlangıç veri setinde 111 ilan arasından son ölçümünde stok olan 108 teklif kalır. MAX-P seçeneğinde 30 günlük referans 23.124 TL, son teklif 18.499 TL’dir. Fark 4.625 TL, göreli düşüş yaklaşık %20’dir. Aynı modelin gümüş seçeneği ayrı SKU ile izlenir.</p>
<p>S14, kargo eklendiğinde bazı ilanların sıra değiştirdiğini gösterir. S01 en düşük tutarda eşitlik varsa her iki satıcıyı da döndürür. S10 bu nedenle birden fazla platforma aynı seçenek için birincilik verebilir.</p>
<h2>Önerilen görev dağılımı</h2>"""
    + table(
        ["Üye", "Sorumluluk ve sunum hazırlığı"],
        [
            [
                members[0],
                "ER modeli, normalizasyon, SQL raporları, yedekleme ve geri yükleme.",
            ],
            [
                members[1],
                "Web arayüzü, API, kullanıcı işlemleri, veri aktarımı ve grafikler.",
            ],
            [
                "Ortak",
                "İş kuralları, testler, kod incelemesi ve çalışan uygulamanın sunumu.",
            ],
        ],
    )
    + """
<p>Bu tablo görev önerisidir. Gerçek katkılar grup üyelerinin yaptığı çalışmalar ve kendi GitHub kayıtları üzerinden değerlendirilmelidir.</p>
<h2>Doğrulama ve sınırlar</h2>
<p>Tarayıcıda ürün seçimi, 90 günlük grafik, üyelik, favoriler, alarm, arama, CSV indirme, marka işlemleri ve fiyat aktarımı sınanmıştır. 320, 390, 820 ve 1280 piksel genişliklerde altı sayfa taşma açısından kontrol edilmiştir.</p>
<p>Geliştirmede yapay zekâ desteği kullanıldı. Uygulamanın gerçek pazara uyarlanması için izinli güncel fiyat akışı, güvenilir SKU eşleştirme ve saha doğrulaması gerekir.</p>""",
)
page(
    "10   /   KAYNAKÇA",
    "Kaynaklar ve yeniden kurulum",
    """
<h2>Proje ve veri kaynakları</h2>
<p>Proje ölçütleri dersin Veritabani_Donem_Projesi.docx belgesinin 4–14. bölümlerinden alınmıştır. Örnek fiyatlar ve kullanıcılar yerel üretimdir.</p>
"""
    + "".join(
        f"<p><b>{name}</b><br>{link(url)}</p>"
        for name, url in [
            ("GitHub deposu", repo),
            ("Örnek ürün kataloğu", repo + "/blob/main/Data/catalog.csv"),
            ("Veri üretim kodu", repo + "/blob/main/Scripts/seed.py"),
            ("Apple Store ürün görselleri", "https://www.apple.com/tr/store"),
            ("Görsel kodları ve CDN kaynakları", repo + "/blob/main/Data/photos.csv"),
        ]
    )
    + """
<h2>Teknik kaynaklar</h2>"""
    + "".join(
        f"<p>{name} &nbsp; {link(url)}</p>"
        for name, url in [
            ("PostgreSQL 16", "https://www.postgresql.org/docs/16/"),
            ("FastAPI", "https://fastapi.tiangolo.com/"),
            ("Psycopg", "https://www.psycopg.org/psycopg3/docs/"),
            ("Chart.js", "https://www.chartjs.org/"),
            ("Lucide", "https://lucide.dev/"),
            ("Yazı tipleri", "https://fontsource.org/"),
        ]
    )
    + """
<div class="note">Kurulum için README.md, ilişkiler için ER_Diagram.pdf, tüm SQL işlemleri için TumKodlar.sql kullanılır. Database.backup temiz örnek veri yedeğidir. Çalışan hesap bilgileri ayrı tutulur.</div>""",
)
for n in range(0, len(queries), 3):
    body = ""
    for q in queries[n : n + 3]:
        body += f'<div class="query"><h3>S{q["id"]:02} &nbsp; {e(q["title"])}</h3><p>{e(q["purpose"])}</p><small>{e(q["tech"])}</small><pre>{e(q["sql"])}</pre></div>'
    page("EK A   /   SQL KATALOĞU", f"Sorgular &nbsp; {n + 1:02}–{n + 3:02}", body)

with sync_playwright() as w:
    b = w.chromium.launch(executable_path=os.getenv("CHROME") or None)
    p = b.new_page()
    p.set_content(
        "<style>@page{size:A3 landscape;margin:6mm}body{margin:0}</style>" + diagram()
    )
    p.pdf(
        path=root / "ER_Diagram.pdf", prefer_css_page_size=True, print_background=True
    )
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / "report.html"
        f.write_text(
            '<!DOCTYPE html><html lang="tr"><meta charset="utf-8"><title>FiyatRadar • Proje raporu</title><style>'
            + styles
            + "</style>"
            + "".join(pages)
            + "</html>"
        )
        p.goto(f.as_uri())
        p.emulate_media(media="print")
        assert p.evaluate("Array.from(document.images).every(i=>i.naturalWidth>0)")
        overflow = p.evaluate(
            """Array.from(document.querySelectorAll('.page')).map((s,i)=>[i+1,s.querySelector('footer').getBoundingClientRect().top-s.querySelector('footer').previousElementSibling.getBoundingClientRect().bottom]).filter(r=>r[1]<6)"""
        )
        print("Pages", len(pages), "overflow", overflow)
        if overflow:
            raise RuntimeError("Page overflow")
        p.pdf(
            path=root
            / (
                "Project_Report.pdf"
                if len(numbers) != 2
                else "Ogrenci_Raporu.local.pdf"
            ),
            prefer_css_page_size=True,
            print_background=True,
        )
    b.close()
