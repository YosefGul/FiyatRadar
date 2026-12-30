"""Rebuild runnable psql booklet from the web application's query catalog."""

from pathlib import Path
import sys, re

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from SourceCode.queries import queries, defaults
from SourceCode.resources import names, fields, op

out = [
    """-- FiyatRadar • PostgreSQL 16 • psql -X -v ON_ERROR_STOP=1 -d postgres -f TumKodlar.sql
-- B00 • Yeni ders veritabanı oluştur. Mevcut bir veritabanını silmez.
\\set ON_ERROR_STOP on
CREATE DATABASE fiyatradar_ders;
\\connect fiyatradar_ders
SET TIME ZONE 'Europe/Istanbul';
"""
]
for file in ("01-schema", "02-seed"):
    out.append((root / f"SourceCode/sql/{file}.sql").read_text())
params = {
    k: ("'" + v + "'" if isinstance(v, str) else str(v)) for k, v in defaults().items()
}
params.update(start="(current_date-29)", end="current_date")
for q in queries:
    statement = re.sub(r"(?<!:):(\w+)", lambda m: params[m[1]], q["sql"])
    out.append(
        f"-- S{q['id']:02} • {q['title']}\n-- {q['purpose']}\n-- {q['tech']}\n{statement};\n"
    )
out.append("""-- M00 • Yönetimde yürütülen işlemler. Bağımsız örnekler geçici kayıtlarla sınanır.
-- Test kimlikleri negatif seçilir. İşlem sonunda başlangıç verisi korunur.
BEGIN;""")
examples = [
    ("categories", "'Deneme kategorisi','tags'", "name='Örnek'"),
    ("brands", "'Deneme markası'", "name='Deneme 2'"),
    ("products", "-1,-1,'Deneme modeli','Bluetooth'", "description='Wi-Fi'"),
    ("variants", "-1,'TEST-SKU','Mavi',NULL", "label='Kırmızı'"),
    (
        "platforms",
        "'Deneme','https://example.invalid/search?q='",
        "name='Deneme mağazası'",
    ),
    ("sellers", "-1,'Satıcı',4.5", "rating=4.8"),
    ("listings", "-1,-1,true", "active=false"),
    ("price_history", "-1,1499,50,3,now()", "stock=5"),
    ("users", "'test@example.invalid'", "email='test2@example.invalid'"),
    ("favorites", "-1,-1", "created_at=now()"),
    ("alerts", "-1,-1,1399,true", "target=1449"),
]
for i, (t, values, update) in enumerate(examples, 1):
    out.append(
        f"-- E{i:02} • {names[t]} için geçici bir kayıt ekle.\nINSERT INTO {t}(id,{','.join(fields[t])}) VALUES(-1,{values});"
    )
    out.append(
        f"-- G{i:02} • {names[t]} içinde yalnız deneme kaydını değiştir.\nUPDATE {t} SET {update} WHERE id=-1;"
    )
for i, (t, _, _) in enumerate(reversed(examples), 1):
    out.append(
        f"-- X{i:02} • {names[t]} denemesini bağımlılık sırasıyla kaldır.\nDELETE FROM {t} WHERE id=-1;"
    )
out.append("ROLLBACK;")
for i, (t, _, _) in enumerate(examples, 1):
    for action, label in [("POST", "ekle"), ("PUT", "düzenle"), ("DELETE", "sil")]:
        out.append(
            f"-- M{i:02}-{action} • Gerçek yönetim şablonu, {names[t]} için {label}. Parametreleri psycopg bağlar.\n-- "
            + op(t, action)
        )
(root / "TumKodlar.sql").write_text("\n\n".join(out) + "\n")
# Include parameterized internal operations as documentation, never expose sessions via the query API.
import ast

tree = ast.parse((root / "SourceCode/main.py").read_text())
extra = []
for fn in tree.body:
    if not isinstance(fn, ast.FunctionDef):
        continue
    for node in ast.walk(fn):
        if not isinstance(node, ast.Constant) or not isinstance(node.value, str):
            continue
        text = node.value.strip()
        if (
            not re.match("^(SELECT|INSERT INTO|UPDATE|DELETE FROM) .+", text)
            or text in ("SELECT id,", "SELECT count(*) AS n", "SELECT *")
            or text.endswith("FROM")
            or text.endswith("ORDER BY")
        ):
            continue
        purpose = {
            "lifespan": "İlk yönetici hesabını hazırla",
            "auth": "Oturum ve kayıt işlemlerini uygula",
            "profile": "Profil ve parola değişikliğini uygula",
            "me": "Üyeye ait kayıtları listele",
            "track": "Kişisel takip listesini güncelle",
            "user": "Oturumu ve rolü doğrula",
            "metadata": "Düzenleme formu seçeneklerini getir",
            "rows": "Yönetim listesini hazırla",
            "edit": "İlişkili hesap bilgilerini güncelle",
            "load_csv": "Aktarım sonucunu kaydet",
        }.get(fn.name, fn.name)
        extra.append(
            f"-- U{len(extra) + 1:02} • {purpose} ({fn.name})\n-- "
            + text.replace("\n", "\n-- ")
        )
with (root / "TumKodlar.sql").open("a") as f:
    f.write(
        "\n-- Yardımcı uygulama sorguları • Kullanıcı girdileri %s alanlarına bağlanır\n"
        + "\n".join(extra)
        + "\n"
    )

with (root / "TumKodlar.sql").open("a") as f:
    for i, (name, cols) in enumerate(fields.items(), 1):
        src = (
            "SELECT id,email,display_name,role FROM users JOIN profiles ON id=user_id"
            if name == "users"
            else f"SELECT id,{','.join(cols)} FROM {name}"
        )
        sort = "observed_at DESC,id DESC" if name == "price_history" else "id DESC"
        view = f"FROM ({src}) z WHERE row_to_json(z)::text ILIKE %s"
        f.write(
            f"\n-- L{i:02} • Yönetim ekranı, {names[name]} kayıt sayısı ve sayfalama\n-- SELECT count(*) AS n {view}\n-- SELECT * {view} ORDER BY {sort} LIMIT 15 OFFSET %s\n"
        )
