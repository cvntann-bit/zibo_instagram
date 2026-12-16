"""TikTok'a bir kez giriş yapıp botun refresh_token'ını GitHub secret'ına yazar (KULLANICI kendi terminalinde çalıştırır).

    python tiktok_auth.py

Client key / secret gizli sorulur (ekranda görünmez), hiçbir anahtar dosyaya ya da ekrana yazılmaz.
Gerekli: gh CLI oturumu (bu repoya yazma izni) ve TikTok uygulamasında yönlendirme adresi = https://getzibo.com/
"""
import getpass
import secrets
import subprocess
import webbrowser
from urllib.parse import parse_qs, urlencode, urlparse

import requests

REDIRECT = "https://getzibo.com/"
REPO = "cvntann-bit/zibo_instagram"


def set_secret(name, value):
    subprocess.run(["gh", "secret", "set", name, "-R", REPO], input=value, text=True, check=True)


key = getpass.getpass("TikTok Client key: ").strip()
sec = getpass.getpass("TikTok Client secret: ").strip()
state = secrets.token_urlsafe(16)
url = "https://www.tiktok.com/v2/auth/authorize/?" + urlencode({
    "client_key": key, "scope": "user.info.basic,video.upload", "response_type": "code",
    "redirect_uri": REDIRECT, "state": state})
print("\nTarayıcıda TikTok girişi açılıyor. İzin verince getzibo.com açılacak.")
print("O sayfanın ADRES ÇUBUĞUNDAKİ tam adresi kopyalayıp buraya yapıştır.\n")
webbrowser.open(url)
back = urlparse(input("Adres: ").strip())
q = parse_qs(back.query)
if q.get("state", [""])[0] != state:
    raise SystemExit("Güvenlik kontrolü tutmadı (state). Baştan dene.")
if "code" not in q:
    raise SystemExit(f"Kod yok: {q.get('error_description', q)}")
r = requests.post("https://open.tiktokapis.com/v2/oauth/token/", data={
    "client_key": key, "client_secret": sec, "code": q["code"][0], "grant_type": "authorization_code",
    "redirect_uri": REDIRECT}, headers={"Content-Type": "application/x-www-form-urlencoded"}, timeout=30).json()
if "refresh_token" not in r:
    raise SystemExit(f"Token alınamadı: {r.get('error_description') or r.get('error') or r}")
if "video.upload" not in r.get("scope", ""):
    print("UYARI: video.upload izni verilmedi:", r.get("scope"))
set_secret("TIKTOK_CLIENT_KEY", key)
set_secret("TIKTOK_CLIENT_SECRET", sec)
set_secret("TIKTOK_REFRESH_TOKEN", r["refresh_token"])
print("Tamam: 3 secret GitHub'a yazıldı. İzinler:", r.get("scope"))
