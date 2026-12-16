"""Instagram'da paylaşılmış Reels'leri sırayla TikTok gelen kutusuna taslak olarak gönderir.

Kullanıcı TikTok uygulamasında bildirime dokunur, açıklamayı reports/tiktok.md'den kopyalayıp "Paylaş"a basar.
Sıra: Instagram'da paylaşılma zamanı (eskiden yeniye). Durum: tiktok_state.json.
Ortam: TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET, TIKTOK_REFRESH_TOKEN, TIKTOK_PER_DAY (varsayılan 1).
    python tiktok_inbox.py            # sıradakileri gönder
    python tiktok_inbox.py --dry-run  # yalnız ne gönderileceğini yaz
"""
import json
import os
import sys
import tempfile
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from urllib.parse import quote

import requests

REPO = os.getenv("GITHUB_REPOSITORY", "cvntann-bit/zibo_instagram")
STATE = Path("tiktok_state.json")
PER_DAY = int(os.getenv("TIKTOK_PER_DAY", "1"))
PREFIX = os.getenv("TIKTOK_PREFIX", "reels/zibo_tr_")  # yalnız Türkçe reels
FIXED = [t.strip().lstrip("#") for t in os.getenv("FIXED_HASHTAGS", "ziboapp").split(",") if t.strip()]


def load(p, default):
    return json.loads(Path(p).read_text(encoding="utf-8")) if Path(p).exists() else default


def caption_of(item):
    tags = FIXED + [t.lstrip("#") for t in item.get("hashtags", []) if t.lstrip("#") not in FIXED]
    return (item.get("caption", "").strip() + "\n\n" + " ".join("#" + t for t in tags[:5])).strip()


def candidates(posts, ig_state, sent):
    by_id = {p["id"]: p for p in posts}
    done = []
    for pid, rec in ig_state.get("posts", {}).items():
        ig = rec.get("instagram", {})
        p = by_id.get(pid)
        if p and ig.get("status") == "done" and p["files"][0].startswith(PREFIX) and pid not in sent:
            done.append((ig.get("at", ""), p))
    return [p for _, p in sorted(done, key=lambda x: x[0])]


def download(rel):
    url = f"https://raw.githubusercontent.com/{REPO}/main/posts/{quote(rel)}"
    r = requests.get(url, stream=True, timeout=120)
    r.raise_for_status()
    f = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False)
    for chunk in r.iter_content(1 << 20):
        f.write(chunk)
    f.close()
    return f.name


def report(st):
    L = ["# TikTok taslakları", "",
         "TikTok'ta gelen kutusundaki bildirime dokun → videoyu aç → aşağıdaki açıklamayı yapıştır → Paylaş.", ""]
    for e in reversed(st["sent"][-20:]):
        L += [f"## {e['at']} — {e['id'].split('/')[-1]}", "", "```", e["caption"], "```", ""]
    Path("reports").mkdir(exist_ok=True)
    Path("reports/tiktok.md").write_text("\n".join(L), encoding="utf-8")


def main():
    dry = "--dry-run" in sys.argv
    if not all(os.getenv(k) for k in ("TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET", "TIKTOK_REFRESH_TOKEN")) and not dry:
        print("::notice::TikTok secret'ları henüz yok; iş atlandı.")
        return
    posts, ig_state = load("posts.json", []), load("state.json", {})
    st = load(STATE, {"sent": []})
    sent = {e["id"] for e in st["sent"]}
    todo = candidates(posts, ig_state, sent)[:PER_DAY]
    if not todo:
        print("Gönderilecek yeni Reels yok.")
        return
    if dry:
        for p in todo:
            print("[DRY]", p["id"], "|", caption_of(p)[:80].replace("\n", " "))
        return
    from tiktok import TikTokClient
    tt = TikTokClient(os.environ["TIKTOK_CLIENT_KEY"], os.environ["TIKTOK_CLIENT_SECRET"])
    for p in todo:
        path = download(p["files"][0])
        try:
            pub = tt.upload_to_inbox(path)
        finally:
            os.unlink(path)
        st["sent"].append({"id": p["id"], "publish_id": pub, "caption": caption_of(p),
                           "at": datetime.now(ZoneInfo("Europe/Istanbul")).strftime("%Y-%m-%d %H:%M")})
        STATE.write_text(json.dumps(st, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print("Taslak gönderildi:", p["id"])
    report(st)


if __name__ == "__main__":
    main()
