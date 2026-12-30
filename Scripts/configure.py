from pathlib import Path
import secrets
import os

os.chdir(Path(__file__).resolve().parents[1])
if not Path(".env").exists():
    with open(".env", "x", opener=lambda p, f: os.open(p, f, 0o600)) as f:
        f.write(
            f"DB_PASSWORD={secrets.token_hex(24)}\nADMIN_PASSWORD={secrets.token_urlsafe(15)}\nWEB_PORT=8217\nDB_PORT=55489\n"
        )
