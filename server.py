import hashlib
import hmac
import json
import math
import os
import re
import secrets
import sqlite3
from contextlib import closing
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATABASE = os.environ.get("SUWON_DB", ROOT / "places.sqlite3")
PASSWORD = os.environ.get("SUWON_ADMIN_PASSWORD", "")
ADMIN_TOKEN = hmac.new(PASSWORD.encode(), b"suwon-admin-cookie", hashlib.sha256).hexdigest()
SECURE = os.environ.get("SUWON_HTTPS") == "1"

ADMIN_PAGE = """<!doctype html><html lang="ko"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>제작자 로그인</title>
<h1>제작자 로그인</h1>
<form id="login"><label>제작자 비밀번호
<input type="password" name="password" autocomplete="current-password" required></label>
<button>로그인</button><p id="status" role="status"></p></form>
<a href="/">지도로 돌아가기</a>
<script>
document.querySelector('#login').onsubmit = async (event) => {
  event.preventDefault();
  const status = document.querySelector('#status');
  try {
    const response = await fetch('/api/admin', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({password: new FormData(event.target).get('password')})
    });
    if (response.ok) location.assign('/');
    else status.textContent = (await response.json()).error;
  } catch {
    status.textContent = '서버에 연결할 수 없습니다.';
  }
};
</script>"""


def connect():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    return db


def initialize():
    with closing(connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS places (
            no INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
            addr TEXT NOT NULL, desc TEXT NOT NULL, lat REAL NOT NULL,
            lng REAL NOT NULL, approx INTEGER NOT NULL DEFAULT 0, owner TEXT
        )""")
        if db.execute("PRAGMA user_version").fetchone()[0] == 0:
            seeds = json.loads((ROOT / "places.json").read_text(encoding="utf-8"))
            db.executemany(
                "INSERT INTO places (no,name,addr,desc,lat,lng,approx) "
                "VALUES (:no,:name,:addr,:desc,:lat,:lng,:approx)",
                [{"approx": False, **place} for place in seeds],
            )
            db.execute("UPDATE sqlite_sequence SET seq = 86 WHERE name = 'places'")
            db.execute("PRAGMA user_version = 1")


def parse_place(data):
    if not isinstance(data, dict):
        raise ValueError
    fields = {}
    for key, limit in (("name", 80), ("addr", 160), ("desc", 500)):
        value = data.get(key, "")
        if not isinstance(value, str) or len(value.strip()) > limit:
            raise ValueError
        fields[key] = value.strip()
    if not fields["name"]:
        raise ValueError
    for key, limit in (("lat", 90), ("lng", 180)):
        value = data.get(key)
        if type(value) not in (int, float) or not -limit <= value <= limit or not math.isfinite(value):
            raise ValueError
        fields[key] = value
    return fields


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body=b"", mime="application/json; charset=utf-8", cookie=None):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        if cookie:
            key, value, age = cookie
            self.send_header("Set-Cookie", f"{key}={value}; Max-Age={age}; Path=/; "
                             f"HttpOnly; SameSite=Strict{'; Secure' if SECURE else ''}")
        self.end_headers()
        if body:
            self.wfile.write(body)

    def json(self, status, payload, cookie=None):
        self.reply(status, json.dumps(payload, ensure_ascii=False).encode(), cookie=cookie)

    def cookie(self, key):
        jar = SimpleCookie()
        try:
            jar.load(self.headers.get("Cookie", ""))
        except CookieError:
            return ""
        value = jar[key].value if key in jar else ""
        return value if re.fullmatch(r"[0-9a-f]{64}", value) else ""

    def admin(self):
        return bool(PASSWORD) and hmac.compare_digest(self.cookie("suwon_admin"), ADMIN_TOKEN)

    def read_json(self):
        if self.headers.get_content_type() != "application/json":
            raise ValueError
        length = int(self.headers.get("Content-Length", "0"))
        if not 0 < length <= 8192:
            raise ValueError
        return json.loads(self.rfile.read(length))

    def do_GET(self):
        if self.path == "/":
            self.reply(200, (ROOT / "index.html").read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/admin":
            self.reply(200, ADMIN_PAGE.encode(), "text/html; charset=utf-8")
        elif self.path == "/api/places":
            owner = self.cookie("suwon_owner")
            admin = self.admin()
            with closing(connect()) as db:
                rows = db.execute("SELECT * FROM places ORDER BY no").fetchall()
            places = []
            for row in rows:
                place = dict(row)
                registered_owner = place.pop("owner")
                place["canDelete"] = admin or bool(owner and owner == registered_owner)
                places.append(place)
            self.json(200, {"places": places, "admin": admin})
        else:
            self.json(404, {"error": "페이지를 찾을 수 없습니다."})

    def do_POST(self):
        if self.path not in ("/api/places", "/api/admin"):
            self.json(404, {"error": "페이지를 찾을 수 없습니다."})
            return
        try:
            data = self.read_json()
            if self.path == "/api/places":
                place = parse_place(data)
        except (ValueError, UnicodeError):
            self.json(400, {"error": "입력 내용을 확인해 주세요."})
            return

        if self.path == "/api/admin":
            password = data.get("password", "") if isinstance(data, dict) else ""
            if not PASSWORD or not isinstance(password, str) or not hmac.compare_digest(
                password.encode(), PASSWORD.encode()
            ):
                self.json(403, {"error": "제작자 비밀번호를 확인해 주세요."})
                return
            self.json(200, {}, cookie=("suwon_admin", ADMIN_TOKEN, 3600))
            return

        owner = self.cookie("suwon_owner") or secrets.token_hex(32)
        with closing(connect()) as db, db:
            cursor = db.execute(
                "INSERT INTO places (name,addr,desc,lat,lng,owner) "
                "VALUES (:name,:addr,:desc,:lat,:lng,:owner)", {**place, "owner": owner},
            )
            number = cursor.lastrowid
        self.json(201, {**place, "no": number, "canDelete": True},
                  cookie=("suwon_owner", owner, 31536000))

    def do_DELETE(self):
        if self.path == "/api/admin":
            self.reply(204, cookie=("suwon_admin", "", 0))
            return
        match = re.fullmatch(r"/api/places/([1-9][0-9]{0,17})", self.path)
        if not match:
            self.json(404, {"error": "장소를 찾을 수 없습니다."})
            return
        number = int(match[1])
        owner = self.cookie("suwon_owner")
        admin = self.admin()
        with closing(connect()) as db, db:
            if admin:
                cursor = db.execute("DELETE FROM places WHERE no = ?", (number,))
            else:
                cursor = db.execute("DELETE FROM places WHERE no = ? AND owner = ?", (number, owner))
            deleted = cursor.rowcount
        if deleted:
            self.reply(204)
        else:
            self.json(403, {"error": "삭제 권한이 없거나 이미 삭제된 장소입니다."})


if __name__ == "__main__":
    initialize()
    port = int(os.environ.get("PORT", "8000"))
    host = os.environ.get("SUWON_HOST", "127.0.0.1")
    with ThreadingHTTPServer((host, port), Handler) as server:
        print(f"http://{host}:{port}", flush=True)
        server.serve_forever()
