#!/usr/bin/env python3
"""Submit site URLs to IndexNow (Bing, Yandex, Seznam, Naver, Yep).

Authorization model: possession of the key file hosted at
https://zfanpaper.com/9405cd6af84a41a2a1f34a6613f1e926.txt — no account,
no OAuth, no password. This is the official IndexNow protocol
(https://www.indexnow.org), adopted by Microsoft Bing.

Note: Google does NOT participate in IndexNow. Google indexing is handled
via Google Search Console (already verified + sitemap submitted).

Zero dependencies. Runs locally or in GitHub Actions.
"""
import json
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

BASE_URL = "https://zfanpaper.com"
HOST = "zfanpaper.com"
KEY = "9405cd6af84a41a2a1f34a6613f1e926"
ENDPOINT = "https://api.indexnow.org/IndexNow"

ROOT = Path(__file__).resolve().parent.parent
SITEMAP = ROOT / "sitemap.xml"


def urls_from_sitemap(path: Path) -> list:
    tree = ET.parse(path)
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    return [loc.text.strip() for loc in tree.findall(".//sm:loc", ns)]


def main() -> int:
    if not SITEMAP.is_file():
        print(f"FAIL: sitemap not found at {SITEMAP}")
        return 1
    urls = urls_from_sitemap(SITEMAP)
    if not urls:
        print("FAIL: sitemap has no URLs")
        return 1

    payload = {
        "host": HOST,
        "key": KEY,
        "keyLocation": f"{BASE_URL}/{KEY}.txt",
        "urlList": urls,
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        ENDPOINT,
        data=data,
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "Host": "api.indexnow.org",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode("utf-8", "replace").strip()
            print(f"HTTP {resp.status} — IndexNow accepted" if resp.status in (200, 202)
                  else f"HTTP {resp.status} — unexpected")
            if body:
                print(body)
    except urllib.error.HTTPError as exc:
        print(f"HTTP {exc.code} — IndexNow rejected the submission")
        print(exc.read().decode("utf-8", "replace").strip())
        return 1
    except Exception as exc:  # network failure — Actions run will retry
        print(f"NETWORK ERROR: {exc}")
        return 1

    print(f"Submitted {len(urls)} URLs:")
    for u in urls:
        print(f"  {u}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
