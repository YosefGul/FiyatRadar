"""Integration scenarios on a new isolated PostgreSQL database. Run from repo root."""

from pathlib import Path
import json, os, secrets, sys
from datetime import date, timedelta
from fastapi.testclient import TestClient

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
for line in (root / ".env").read_text().splitlines():
    k, v = line.split("=", 1)
    os.environ[k] = v
from SourceCode.main import db, app
from SourceCode.resources import fields
from psycopg import sql


def test_project():
    temp = "test_radar_" + secrets.token_hex(5)
    os.environ["DB_NAME"] = "postgres"
    with db() as control:
        control.autocommit = True
        control.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(temp)))
        try:
            os.environ["DB_NAME"] = temp
            with db() as c:
                for f in ["01-schema", "02-seed"]:
                    c.execute((root / f"SourceCode/sql/{f}.sql").read_text())
            with TestClient(app, headers={"x-radar": "1"}) as client:
                checks(client)
        finally:
            control.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(temp)))
            os.environ.pop("DB_NAME", None)


def checks(client):
    results = []

    def case(name, action, expected, actual):
        results.append(
            [
                len(results) + 1,
                name,
                action,
                str(expected),
                str(actual),
                "Geçti" if expected == actual else "Kaldı",
            ]
        )
        assert expected == actual, results[-1]

    def req(path, data=None, verb="POST"):
        return (
            client.get("/api/" + path)
            if data is None
            else client.request(verb, "/api/" + path, json=data)
        )

    def manage(t, data, method="POST"):
        return req("manage/" + t, data, method)

    case("Yetki", "Ziyaretçi ile yönetim listesi aç", 401, req("manage").status_code)
    case(
        "Özet",
        "Gösterge panelinde ölçüm sayısını al",
        13320,
        req("dashboard").json()["19"][0]["measurements"],
    )
    case(
        "Katalog",
        "Kargo dahil MAX-P tutarını oku",
        18499,
        int(req("catalog").json()["products"][0]["price"]),
    )
    case(
        "Analiz",
        "Tüm raporları varsayılan parametrelerle çalıştır",
        30,
        sum(req("query/" + str(i), {}).status_code == 200 for i in range(1, 31)),
    )
    case(
        "Sorgu sınırı",
        "Tanımsız sorgu no. 99 gönder",
        404,
        req("query/99", {}).status_code,
    )
    case(
        "Boş sonuç",
        "Olmayan bir SKU metniyle filtrele",
        0,
        len(req("query/16", dict(keyword="zzzzzzz")).json()["rows"]),
    )
    case(
        "Filtre",
        "Pembe kulaklık ara",
        1,
        len(req("query/16", dict(category="Kulaklık", keyword="Pembe")).json()["rows"]),
    )
    case(
        "Tarih",
        "Ters tarih aralığıyla rapor iste",
        400,
        req("query/2", dict(start="2025-01-05", end="2025-01-04")).status_code,
    )
    case(
        "Kargo farkı",
        "Kargo nedeniyle sıra değişen teklif var mı?",
        True,
        len(req("query/14", {}).json()["rows"]) > 0,
    )
    login = dict(
        email="test@example.invalid", password=secrets.token_hex(8), name="Test"
    )
    case("Kayıt", "Üye ve profil oluştur", 200, req("auth/register", login).status_code)
    case(
        "Eşsizlik",
        "Aynı e-postayı tekrar kaydet",
        400,
        req("auth/register", login).status_code,
    )
    case("Rol ayrımı", "Üye ile yönetim ekranı iste", 403, req("manage").status_code)
    for _ in range(2):
        req("track/favorites/1", dict(on=True))
    case("Favori", "Aynı seçeneği iki kez ekle", [1], req("me").json()["favorites"])
    case(
        "Hedef",
        "Negatif alarm gir",
        400,
        req("track/alerts/1", dict(target=-1)).status_code,
    )
    req("track/alerts/1", dict(target=19000))
    case(
        "Alarm",
        "Hedefi 19.000 TL ayarla ve eşleşmeyi oku",
        18499,
        int(req("me").json()["alerts"][0]["price"]),
    )
    req("auth/logout", {})
    case(
        "Çıkış", "Oturum kapandıktan sonra profili oku", None, req("me").json()["user"]
    )
    case(
        "Giriş",
        "Yönetici girişi yap",
        200,
        req(
            "auth/login",
            dict(email="admin@radar.test", password=os.environ["ADMIN_PASSWORD"]),
        ).status_code,
    )
    case(
        "Listeleme",
        "Tüm yönetim kaynaklarını oku",
        len(fields),
        sum(req("manage/" + t).status_code == 200 for t in fields),
    )
    x = manage("categories", dict(name="Yeni", icon="tags")).json()
    case(
        "Ekleme",
        "Yeni kategoriyi listede ara",
        1,
        req("manage/categories?q=Yeni").json()["total"],
    )
    case(
        "Güncelleme",
        "Kategorinin adını değiştir",
        200,
        manage("categories", dict(**x, name="Yeni 2", icon="tags"), "PUT").status_code,
    )
    case(
        "Silme",
        "Deneme kategorisini sil",
        200,
        manage("categories", x, "DELETE").status_code,
    )
    case(
        "Bağlı kayıt",
        "Telefon kategorisini silmeyi dene",
        400,
        manage("categories", dict(id=1), "DELETE").status_code,
    )
    h = dict(listing_id=1, price=1000, shipping=15, stock=8, observed_at="")
    case(
        "Ölçüm tarihi",
        "Gelecek güne fiyat yaz",
        400,
        manage(
            "price_history", {**h, "observed_at": str(date.today() + timedelta(days=2))}
        ).status_code,
    )
    case(
        "Fiyat kontrolü",
        "Sıfır fiyat kaydet",
        400,
        manage("price_history", {**h, "price": 0}).status_code,
    )
    case(
        "Stok",
        "Negatif stok kaydet",
        400,
        manage("price_history", {**h, "stock": -1}).status_code,
    )
    case(
        "Kargo",
        "Negatif kargo gir",
        400,
        manage("price_history", {**h, "shipping": -1}).status_code,
    )
    data = manage("price_history", h).json()
    case(
        "Yeni ölçüm",
        "Yeni teklifin kargo dahil toplamını oku",
        1015,
        int(req("product/1").json()["offers"][0]["total"]),
    )
    manage("price_history", {**data, **h, "stock": 0}, "PUT")
    case(
        "Stok tükenmesi",
        "Stoksuz ilanın eski fiyatı geri dönmesin",
        False,
        any(o["listing_id"] == 1 for o in req("product/1").json()["offers"]),
    )
    csv = req(
        "import", dict(name="prices.csv", text=(root / "Data/prices.csv").read_text())
    ).json()
    case(
        "CSV aktarımı",
        "Geçerli, tekrarlı ve hatalı fiyatları ayrıştır",
        [2, 2],
        [csv["accepted"], csv["rejected"]],
    )
    case(
        "Geçmiş",
        "Başlangıç ölçümlerini ve üç ek satırı say",
        13323,
        req("dashboard").json()["19"][0]["measurements"],
    )
    (root / "Docs/tests.json").write_text(
        json.dumps(results, indent=1, ensure_ascii=False)
    )


if __name__ == "__main__":
    test_project()
