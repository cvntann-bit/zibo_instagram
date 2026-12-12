"""Reels performans raporu: her Reels için görüntülenme, erişim, ortalama izleme süresi ve etkileşim.

Çıktı: reports/insights.md (okunur özet) + reports/insights.csv (ham veri).
Gerekli izin: instagram_business_manage_insights (Instagram girişi) / instagram_manage_insights (Facebook girişi).
İzin yoksa rapora hata yazılır, iş başarısız sayılmaz.
"""
import csv
import os
import statistics
from datetime import datetime, timezone
from pathlib import Path

import requests

from instagram import InstagramClient, InstagramError

OUT = Path("reports")
METRICS = ["views", "reach", "likes", "comments", "shares", "saved",
           "ig_reels_avg_watch_time", "ig_reels_video_view_total_time"]
LIMIT = int(os.getenv("INSIGHTS_LIMIT", "60"))


def media_list(c: InstagramClient):
    url = f"{c.graph}/{c.ig_user_id}/media"
    params = {"fields": "id,caption,media_type,media_product_type,timestamp,permalink",
              "limit": 50, "access_token": c.token}
    out = []
    while url and len(out) < LIMIT:
        data = c._check(requests.get(url, params=params, timeout=30))
        out += data.get("data", [])
        url, params = data.get("paging", {}).get("next"), None
    return out[:LIMIT]


def insights(c: InstagramClient, mid: str, metrics):
    data = c._check(requests.get(f"{c.graph}/{mid}/insights",
                                 params={"metric": ",".join(metrics), "access_token": c.token}, timeout=30))
    return {d["name"]: (d.get("values") or [{}])[0].get("value", d.get("total_value", {}).get("value"))
            for d in data.get("data", [])}


def account(c: InstagramClient):
    try:
        d = c._check(requests.get(f"{c.graph}/{c.ig_user_id}",
                                  params={"fields": "username,followers_count,media_count", "access_token": c.token},
                                  timeout=30))
        return d
    except InstagramError as e:
        return {"error": str(e)}


def main():
    OUT.mkdir(exist_ok=True)
    c = InstagramClient(os.getenv("IG_USER_ID", ""), os.environ["IG_ACCESS_TOKEN"])
    now = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M")
    acc = account(c)
    rows, errors = [], []
    for m in media_list(c):
        if m.get("media_product_type") != "REELS":
            continue
        try:
            v = insights(c, m["id"], METRICS)
        except InstagramError as e:
            # bazı metrikler eski Reels'te yoksa tek tek dene
            v = {}
            for k in METRICS:
                try:
                    v.update(insights(c, m["id"], [k]))
                except InstagramError as e2:
                    if not errors:
                        errors.append(f"{k}: {e2}")
            if not v:
                errors.append(f"{m['id']}: {e}")
                continue
        rows.append({
            "tarih": m["timestamp"][:16].replace("T", " "),
            "ilk_satir": (m.get("caption") or "").split("\n")[0][:60],
            "link": m.get("permalink", ""),
            "goruntulenme": v.get("views"), "erisim": v.get("reach"),
            "ort_izleme_sn": round((v.get("ig_reels_avg_watch_time") or 0) / 1000, 1),
            "begeni": v.get("likes"), "yorum": v.get("comments"),
            "paylasim": v.get("shares"), "kaydetme": v.get("saved"),
        })
    with open(OUT / "insights.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["tarih"])
        w.writeheader()
        w.writerows(rows)

    L = [f"# Reels performans raporu — {now}", ""]
    if "error" in acc:
        L.append(f"Hesap bilgisi alınamadı: {acc['error']}")
    else:
        L.append(f"Hesap: @{acc.get('username')} · takipçi {acc.get('followers_count')} · gönderi {acc.get('media_count')}")
    if errors:
        L += ["", "**Hatalar** (izin eksikse token yeniden alınmalı: instagram_business_manage_insights):", ""]
        L += [f"- {e}" for e in errors[:5]]
    if rows:
        vw = [r["goruntulenme"] or 0 for r in rows]
        wt = [r["ort_izleme_sn"] for r in rows if r["ort_izleme_sn"]]
        L += ["", f"Son {len(rows)} Reels: medyan görüntülenme **{statistics.median(vw):.0f}**, "
                  f"en yüksek {max(vw)}, medyan ort. izleme **{statistics.median(wt) if wt else 0:.1f} sn**", "",
              "| Tarih | İlk satır | Görüntülenme | Erişim | Ort. izleme (sn) | Beğeni | Yorum | Paylaşım | Kaydetme |",
              "|---|---|---|---|---|---|---|---|---|"]
        for r in rows:
            L.append(f"| {r['tarih']} | [{r['ilk_satir'].replace('|', '/')}]({r['link']}) | {r['goruntulenme']} | "
                     f"{r['erisim']} | {r['ort_izleme_sn']} | {r['begeni']} | {r['yorum']} | {r['paylasim']} | {r['kaydetme']} |")
    (OUT / "insights.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:8]))


if __name__ == "__main__":
    main()
