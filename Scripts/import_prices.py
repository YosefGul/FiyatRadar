"""UTF-8 SQL data import through the local admin API. Can be scheduled externally."""

import urllib.request, urllib.error, http.cookiejar, json, sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
conf = dict(line.split("=", 1) for line in (root / ".env").read_text().splitlines())
api = urllib.request.build_opener(
    urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
)


def post(route, data):
    req = urllib.request.Request(
        "http://127.0.0.1:" + conf["WEB_PORT"] + "/api/" + route,
        json.dumps(data, ensure_ascii=False).encode(),
        {"Content-Type": "application/json", "X-Radar": "1"},
    )
    try:
        return json.load(api.open(req, timeout=60))
    except urllib.error.HTTPError as e:
        raise SystemExit(e.read().decode())


if len(sys.argv) != 2:
    raise SystemExit("python Scripts/import_prices.py Data/prices.csv")
path = Path(sys.argv[1])
post("auth/login", dict(email="admin@radar.test", password=conf["ADMIN_PASSWORD"]))
try:
    print(
        post("import", dict(name=path.name, text=path.read_text(encoding="utf-8-sig")))
    )
finally:
    post("auth/logout", {})
