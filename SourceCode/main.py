from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlsplit
import bcrypt, hashlib, secrets, re, os, csv, io
import psycopg
from psycopg.rows import dict_row
from fastapi import FastAPI, Request, Response, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from .queries import queries, defaults
from .resources import fields, refs, names, labels, op

root = Path(__file__).parent


def db():
    return psycopg.connect(
        user="radar",
        password=os.environ["DB_PASSWORD"],
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", 55489)),
        dbname=os.getenv("DB_NAME", "fiyatradar"),
        row_factory=dict_row,
        options="-c timezone=Europe/Istanbul -c statement_timeout=12000",
    )


def fail(msg, code=400):
    raise HTTPException(code, msg)


def password(value):
    if not isinstance(value, str) or len(value) < 8 or len(value.encode()) > 72:
        fail("Şifre en az 8 karakter ve en fazla 72 bayt olmalı.")
    return bcrypt.hashpw(value.encode(), bcrypt.gensalt()).decode()


def email(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"[^\s@]+@[^\s@]+\.[^\s@]+", value.strip()
    ):
        fail("Geçerli bir e-posta gir.")
    return value.strip().lower()


def display(value):
    if not isinstance(value, str) or not value.strip():
        fail("Görünen ad boş olamaz.")
    return value.strip()


admin = "admin@radar.test"


@asynccontextmanager
async def lifespan(app):
    with db() as c:
        if not c.execute(
            "SELECT id FROM users WHERE email=%s AND role='admin'", (admin,)
        ).fetchone():
            uid = c.execute(
                "INSERT INTO users(email,password_hash,role) VALUES(%s,%s,'admin') RETURNING id",
                (admin, password(os.environ["ADMIN_PASSWORD"])),
            ).fetchone()["id"]
            c.execute("INSERT INTO profiles VALUES(%s,'Radar Yönetimi','TRY')", (uid,))
    yield


app = FastAPI(title="FiyatRadar", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=root / "static"))


@app.get("/")
def index():
    return FileResponse(root / "static/index.html")


@app.middleware("http")
async def check_request(r: Request, call_next):
    if r.method not in ("GET", "HEAD", "OPTIONS"):
        origin = r.headers.get("origin")
        if (
            origin and urlsplit(origin).netloc != r.headers.get("host")
        ) or r.headers.get("x-radar") != "1":
            return JSONResponse({"detail": "Geçersiz istek kaynağı."}, 403)
        if int(r.headers.get("content-length") or 0) > 1500000:
            return JSONResponse({"detail": "Dosya çok büyük."}, 413)
    response = await call_next(r)
    if r.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response


@app.exception_handler(psycopg.Error)
async def pg_error(r, e):
    msg = {
        "23505": "Bu kayıt zaten var. Benzersiz alanları kontrol et.",
        "23503": "İlişkili kayıtları kontrol et. Bağlı kayıtlar silinemez.",
        "23502": "Zorunlu alanları doldur.",
        "23514": "Değer aralıklarını ve tarihi kontrol et. Gelecekte ölçüm olamaz.",
        "22001": "Metin alan sınırını aşıyor.",
        "22003": "Sayı izin verilen aralığın dışında.",
        "22007": "Tarih geçersiz.",
        "22P02": "Alan türü geçersiz.",
    }.get(e.sqlstate)
    if not msg:
        print(type(e).__name__, e.sqlstate, flush=True)
    return JSONResponse(
        {"detail": msg or "Veritabanı işlemi tamamlanamadı."}, 400 if msg else 500
    )


def token(r):
    return hashlib.sha256(r.cookies.get("radar", "").encode()).hexdigest()


def user(c, r, need=True, staff=False):
    u = c.execute(
        """SELECT u.id,u.email,u.role,p.display_name FROM sessions s JOIN users u ON u.id=s.user_id
    JOIN profiles p ON p.user_id=u.id WHERE s.token_hash=%s AND s.expires_at>now()""",
        (token(r),),
    ).fetchone()
    if not u and need:
        fail("Önce giriş yap.", 401)
    if staff and u["role"] != "admin":
        fail("Yönetici erişimi gerekli.", 403)
    return u


@app.post("/api/auth/{action}")
def auth(action: str, r: Request, response: Response, data: dict):
    with db() as c:
        if action == "logout":
            c.execute("DELETE FROM sessions WHERE token_hash=%s", (token(r),))
            response.delete_cookie("radar")
            return True
        addr = email(data.get("email"))
        pwd = data.get("password")
        if action == "register":
            uid = c.execute(
                "INSERT INTO users(email,password_hash) VALUES(%s,%s) RETURNING id",
                (addr, password(pwd)),
            ).fetchone()["id"]
            c.execute(
                "INSERT INTO profiles(user_id,display_name) VALUES(%s,%s)",
                (uid, display(data.get("name"))),
            )
        elif action == "login":
            u = c.execute(
                "SELECT id,password_hash FROM users WHERE email=%s", (addr,)
            ).fetchone()
            if (
                not u
                or not u["password_hash"]
                or not isinstance(pwd, str)
                or len(pwd.encode()) > 72
                or not bcrypt.checkpw(pwd.encode(), u["password_hash"].encode())
            ):
                fail("E-posta veya şifre yanlış.", 401)
            uid = u["id"]
        else:
            fail("İşlem bulunamadı.", 404)
        raw = secrets.token_urlsafe(36)
        c.execute(
            "DELETE FROM sessions WHERE expires_at<=now() OR token_hash=%s", (token(r),)
        )
        c.execute(
            "INSERT INTO sessions VALUES(%s,%s,now()+interval '7 days')",
            (hashlib.sha256(raw.encode()).hexdigest(), uid),
        )
        response.set_cookie(
            "radar",
            raw,
            max_age=604800,
            httponly=True,
            samesite="lax",
            secure=r.url.scheme == "https",
        )
        return True


@app.put("/api/profile")
def profile(r: Request, data: dict):
    with db() as c:
        uid = user(c, r)["id"]
        c.execute(
            "UPDATE profiles SET display_name=%s WHERE user_id=%s",
            (display(data.get("name")), uid),
        )
        if data.get("new_password"):
            old = c.execute(
                "SELECT password_hash FROM users WHERE id=%s", (uid,)
            ).fetchone()["password_hash"]
            if not bcrypt.checkpw(
                str(data.get("old_password", "")).encode()[:72], old.encode()
            ):
                fail("Mevcut şifre hatalı.")
            c.execute(
                "UPDATE users SET password_hash=%s WHERE id=%s",
                (password(data["new_password"]), uid),
            )
            c.execute(
                "DELETE FROM sessions WHERE user_id=%s AND token_hash<>%s",
                (uid, token(r)),
            )
        return True


@app.get("/api/me")
def me(r: Request):
    with db() as c:
        u = user(c, r, False)
        if not u:
            return dict(user=None, favorites=[], alerts=[])
        return dict(
            user=u,
            favorites=[
                x["variant_id"]
                for x in c.execute(
                    "SELECT variant_id FROM favorites WHERE user_id=%s", (u["id"],)
                )
            ],
            alerts=c.execute(
                """SELECT a.variant_id,a.target,t.price FROM alerts a LEFT JOIN v_triggered t ON a.id=t.id WHERE a.user_id=%s AND a.active ORDER BY a.id DESC""",
                (u["id"],),
            ).fetchall(),
        )


@app.post("/api/track/{kind}/{vid}")
def track(kind: str, vid: int, data: dict, r: Request):
    with db() as c:
        uid = user(c, r)["id"]
        if kind == "favorites":
            if data.get("on") is True:
                c.execute(
                    "INSERT INTO favorites(user_id,variant_id) VALUES(%s,%s) ON CONFLICT DO NOTHING",
                    (uid, vid),
                )
            else:
                c.execute(
                    "DELETE FROM favorites WHERE user_id=%s AND variant_id=%s",
                    (uid, vid),
                )
        elif kind == "alerts":
            if data.get("target") is None:
                c.execute(
                    "DELETE FROM alerts WHERE user_id=%s AND variant_id=%s", (uid, vid)
                )
            else:
                c.execute(
                    "INSERT INTO alerts(user_id,variant_id,target) VALUES(%s,%s,%s) ON CONFLICT(user_id,variant_id) DO UPDATE SET target=EXCLUDED.target,active=true",
                    (uid, vid, data["target"]),
                )
        else:
            fail("İşlem bulunamadı.")
        return True


def run(c, k, params=None):
    if not 1 <= k <= len(queries):
        fail("Sorgu bulunamadı.", 404)
    q = queries[k - 1]
    values = {**defaults(), **(params or {})}
    for key in q["params"]:
        v = values[key]
        try:
            if key in ("lo", "hi", "min_count", "variant_id"):
                if not 0 <= float(v) <= 1e10:
                    raise ValueError()
                values[key] = float(v)
            elif key in ("start", "end"):
                values[key] = date.fromisoformat(str(v))
            elif not isinstance(v, str) or len(v) > 160:
                raise ValueError()
        except (ValueError, TypeError):
            fail("Sorgu parametresini kontrol et.")
    if ("start" in q["params"] and values["start"] > values["end"]) or (
        "lo" in q["params"] and values["lo"] > values["hi"]
    ):
        fail("Alt sınır üst sınırı aşamaz.")
    sql = re.sub(r"(?<!:):(\w+)", r"%(\1)s", q["sql"].replace("%", "%%"))
    cur = c.execute(sql, values)
    return dict(columns=[d.name for d in cur.description], rows=cur.fetchall())


@app.get("/api/queries")
def query_list():
    return dict(queries=queries, defaults=defaults())


@app.post("/api/query/{k}")
def query(k: int, data: dict):
    with db() as c:
        c.execute("SET TRANSACTION READ ONLY")
        return run(c, k, data)


@app.get("/api/dashboard")
def dashboard():
    with db() as c:
        return {k: run(c, k)["rows"] for k in (19, 20, 10, 22, 23, 27, 2, 6)}


@app.get("/api/catalog")
def catalog():
    with db() as c:
        return dict(
            products=run(c, 24)["rows"],
            categories=run(c, 26)["rows"],
            daily=run(c, 29)["rows"],
            today=date.today(),
        )


@app.get("/api/product/{vid}")
def product(vid: int):
    with db() as c:
        v = next(iter(run(c, 30, {"variant_id": vid})["rows"]), None)
        if not v:
            fail("Ürün bulunamadı.", 404)
        return dict(
            offers=run(c, 25, v)["rows"],
            daily=run(c, 21, dict(**v, start=date.today() - timedelta(days=364)))[
                "rows"
            ],
        )


@app.get("/api/manage")
def metadata(r: Request):
    with db() as c:
        user(c, r, staff=True)
        options = {}
        for t in set(refs.values()):
            sql = {
                "variants": "SELECT v.id,concat(v.sku,' · ',p.name,' ',v.label) AS name FROM variants v JOIN products p ON p.id=v.product_id",
                "listings": "SELECT l.id,concat(v.sku,' · ',p.name,' / ',s.name) AS name FROM listings l JOIN variants v ON v.id=l.variant_id JOIN sellers s ON s.id=l.seller_id JOIN platforms p ON p.id=s.platform_id",
                "users": "SELECT id,email AS name FROM users",
                "sellers": "SELECT s.id,concat(p.name,' / ',s.name) AS name FROM sellers s JOIN platforms p ON p.id=s.platform_id",
            }.get(t, f"SELECT id,name FROM {t}")
            options[t] = c.execute(sql + " ORDER BY 1").fetchall()
        return dict(
            names=names,
            fields=fields,
            refs=refs,
            labels=labels,
            options=options,
            photos=photos(),
        )


def photos():
    with open(root.parent / "Data/photos.csv") as f:
        return [row["key"] for row in csv.DictReader(f)]


@app.get("/api/manage/{t}")
def rows(t: str, r: Request, q: str = "", page: int = Query(1, ge=1)):
    if t not in fields:
        fail("Kaynak bulunamadı.")
    with db() as c:
        user(c, r, staff=True)
        cols = ",".join(fields[t])
        src = f"SELECT id,{cols} FROM {t}"
        if t == "users":
            src = "SELECT id,email,display_name,role FROM users JOIN profiles ON id=user_id"
        if t == "price_history":
            src += " ORDER BY observed_at DESC,id DESC"
        cond = " WHERE row_to_json(z)::text ILIKE %s"
        args = ["%" + q + "%"]
        order = "observed_at DESC,id DESC" if t == "price_history" else "id DESC"
        sql = f" FROM ({src}) z" + cond
        return dict(
            total=c.execute("SELECT count(*) AS n" + sql, args).fetchone()["n"],
            rows=c.execute(
                "SELECT *" + sql + f" ORDER BY {order} LIMIT 15 OFFSET %s",
                args + [(page - 1) * 15],
            ).fetchall(),
        )


@app.api_route("/api/manage/{t}", methods=["POST", "PUT", "DELETE"])
def edit(t: str, r: Request, data: dict):
    if t not in fields or t == "import_logs":
        fail("İşlem desteklenmiyor.")
    with db() as c:
        user(c, r, staff=True)
        method = r.method
        vals = {k: v.strip() if isinstance(v, str) else v for k, v in data.items()}
        if method != "POST" and "id" not in vals:
            fail("Kayıt seç.")
        if method != "DELETE" and not set(fields[t]) <= vals.keys():
            fail("Eksik alan.")
        if t == "users":
            if (
                method != "POST"
                and c.execute(
                    "SELECT 1 FROM users WHERE id=%s AND role='admin'", (vals["id"],)
                ).fetchone()
            ):
                fail("Yönetici hesabı korunuyor. Profil sayfasını kullan.")
            if method != "DELETE":
                vals["email"] = email(vals["email"])
        if t == "variants" and method != "DELETE":
            if vals["photo"] and vals["photo"] not in photos():
                fail("Görseli listeden seç.")
            vals["photo"] = vals["photo"] or None
        if t == "price_history" and method != "DELETE" and not vals["observed_at"]:
            vals["observed_at"] = datetime.now(timezone.utc)
        rec = c.execute(op(t, method), vals).fetchone()
        if not rec:
            fail("Kayıt bulunamadı.", 404)
        if t == "users" and method != "DELETE":
            c.execute(
                "INSERT INTO profiles(user_id,display_name) VALUES(%s,%s) ON CONFLICT(user_id) DO UPDATE SET display_name=EXCLUDED.display_name",
                (rec["id"], display(data.get("display_name"))),
            )
            if method == "POST" or data.get("password"):
                c.execute(
                    "UPDATE users SET password_hash=%s WHERE id=%s",
                    (password(data.get("password")), rec["id"]),
                )
                c.execute("DELETE FROM sessions WHERE user_id=%s", (rec["id"],))
        return rec


@app.post("/api/import")
def load_csv(r: Request, data: dict):
    text = data.get("text")
    if not isinstance(text, str) or len(text) > 900000:
        fail("En çok 900.000 karakter yüklenebilir.")
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    if reader.fieldnames != ["listing_id", "price", "shipping", "stock", "observed_at"]:
        fail("CSV sütunları şablona uymuyor.")
    with db() as c:
        user(c, r, staff=True)
        job = c.execute(
            "INSERT INTO import_logs(source) VALUES(%s) RETURNING id",
            (str(data.get("name", "CSV"))[:150],),
        ).fetchone()["id"]
        accepted = rejected = 0
        errors = []
        for i, row in enumerate(reader, 2):
            if i > 5001:
                fail("Tek seferde en çok 5.000 satır aktarılabilir.")
            try:
                with c.transaction():
                    price, ship = [
                        Decimal(row[k].strip().replace(",", "."))
                        for k in ("price", "shipping")
                    ]
                    if not price.is_finite() or not ship.is_finite() or None in row:
                        raise ValueError()
                    when = datetime.fromisoformat(row["observed_at"].strip())
                    c.execute(
                        "INSERT INTO price_history(listing_id,price,shipping,stock,observed_at,import_id) VALUES(%s,%s,%s,%s,%s,%s)",
                        (
                            int(row["listing_id"]),
                            price,
                            ship,
                            int(row["stock"]),
                            when,
                            job,
                        ),
                    )
                accepted += 1
            except (
                ValueError,
                TypeError,
                AttributeError,
                InvalidOperation,
                OverflowError,
                psycopg.IntegrityError,
                psycopg.DataError,
            ) as e:
                rejected += 1
                if len(errors) < 20:
                    errors.append(
                        f"{i}. satır · "
                        + {
                            "23503": "Bilinmeyen ilan",
                            "23505": "Tekrar",
                            "23514": "Değer veya tarih geçersiz",
                        }.get(getattr(e, "sqlstate", ""), "Biçim hatası")
                    )
        c.execute(
            "UPDATE import_logs SET accepted=%s,rejected=%s WHERE id=%s",
            (accepted, rejected, job),
        )
        return dict(accepted=accepted, rejected=rejected, errors=errors)


@app.get("/api/template")
def template():
    return FileResponse(root.parent / "Data/prices.csv", filename="prices.csv")
