#!/usr/bin/env python3
"""Pull media + captions from the club's public Instagram posts (embed endpoint)."""
import json
import pathlib
import re
import urllib.request

ROOT = pathlib.Path("/home/user")
OUT = ROOT / "assets" / "ig"
OUT.mkdir(parents=True, exist_ok=True)

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
      "(KHTML, like Gecko) Version/17.0 Safari/605.1.15")

POSTS = {
    "Dcc2F5DzUNh": "2026-08-02-ravet-champions",
    "Dcc3i_7E-9Z": "2026-08-15-gd-premier-runnersup",
    "DgGZOl7AEA9": "2026-10-17-elite5s-champions",
    "DgGbcDtgcnX": "2026-10-25-chaos-cup-runnersup",
    "DgGcgdUANdh": "2026-11-22-future-six-u13-champions",
    "DgGmL8tABWE": "2026-11-23-gurpurab",
    "DPZN76RjHjQ": "2025-10-04-crusaders-champions",
    "DIhEGG5KLaJ": "2025-04-14-wakad-premier-runnersup",
    "DKwUoxOKgex": "2025-06-08-sunday-league-runnersup",
    "Db00ugSimsW": "2026-08-09-never-the-best",
    "DciYkVptuV9": "2026-08-27-composed-confident",
    "DdGWRdcOx6Q": "2026-09-10-decathlon",
}


def get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read()


def clean(u: str) -> str:
    u = u.replace("\\u0026", "&").replace("\\/", "/").replace("&amp;", "&")
    while "\\\\" in u:
        u = u.replace("\\\\", "\\")
    return u.replace("\\", "")


def media_ids(html: str, key: str):
    """All unique media URLs for a JSON key ('display_url' / 'video_url')."""
    found = []
    seen = set()
    for m in re.finditer(r'"%s":"(https:[^"]+?)"' % key, html):
        u = m.group(1)
        mid = re.search(r"/(\d+_[\d]+)_n\.", u)
        tag = mid.group(1) if mid else u[:90]
        if tag in seen:
            continue
        seen.add(tag)
        found.append((tag, u))
    return found


summary = {}
for code, slug in POSTS.items():
    try:
        html = get("https://www.instagram.com/p/%s/embed/captioned/" % code).decode("utf-8", "ignore")
    except Exception as exc:
        print("!! %s fetch failed: %s" % (slug, exc))
        continue

    html = clean(html)
    imgs = media_ids(html, "display_url")
    vids = media_ids(html, "video_url")
    saved = []

    for n, (tag, u) in enumerate(imgs):
        ext = "jpg"
        if "t51.2885-19" in u:   # profile/tiny thumbs, not post media
            continue
        path = OUT / ("%s__%d.%s" % (slug, n, ext))
        try:
            data = get(u)
            path.write_bytes(data)
            saved.append(path.name)
        except Exception as exc:
            print("   img fail", n, exc)

    for n, (tag, u) in enumerate(vids):
        path = OUT / ("%s__vid%d.mp4" % (slug, n))
        try:
            path.write_bytes(get(u))
            saved.append(path.name)
        except Exception as exc:
            print("   vid fail", n, exc)

    summary[slug] = saved
    print("%-38s imgs=%d vids=%d" % (slug, len(imgs), len(vids)))

(ROOT / "assets" / "ig" / "_manifest.json").write_text(json.dumps(summary, indent=2))

# ---- profile picture (club crest) at higher res ----
try:
    html = clean(get("https://www.instagram.com/__kaizenutd__/embed/").decode("utf-8", "ignore"))
    pfp = media_ids(html, "display_url")
    if pfp:
        u = pfp[0][1].replace("s150x150", "s640x640")
        (OUT / "profile.jpg").write_bytes(get(u))
        print("profile pic saved")
except Exception as exc:
    print("pfp fail:", exc)

print("\nfiles:", len(list(OUT.glob('*'))))
