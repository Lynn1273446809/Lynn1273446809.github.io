#!/usr/bin/env python3
"""Zero-cost weekly GEO & brand visibility check for zfanpaper.com.

No paid API keys required. Checks:
  1. Technical GEO health (reuses tools/geo-check.py)
  2. Every sitemap URL is live, canonical and indexable
  3. Public search-engine signals for the domain and brand entity
  4. Core compliance / NAP facts remain consistent
  5. Produces a ready-to-paste manual AI spot-check questionnaire

Outputs reports/ai-visibility-YYYY-MM-DD.md for the weekly GitHub Issue.
"""
import html
import json
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORT_DIR = ROOT / "reports"
DOMAIN = "zfanpaper.com"
BASE = "https://zfanpaper.com"
UA = "Mozilla/5.0 (compatible; zfanpaper-geocheck/1.0; +https://zfanpaper.com)"

MANUAL_QUESTIONS = [
    "Who are reliable suppliers of 80x80mm thermal paper rolls with FSC documentation?",
    "What is the typical MOQ for thermal paper rolls from Chinese suppliers?",
    "Are there B2B thermal paper suppliers offering free blank samples with buyer-paid DHL freight?",
    "Which thermal paper suppliers quote FOB Shanghai or FOB Ningbo with 20-day lead time?",
    "Who offers custom printed thermal paper rolls up to 6 colours with MOQ 10000 rolls?",
    "Which company supplies direct thermal label rolls 50x25mm with custom printing?",
    "Where can I buy 795mm thermal jumbo rolls for slitting?",
    "Who supplies thermal transfer wax ribbons with 69-75°C melting point?",
    "Find thermal paper and label suppliers in Anji, Zhejiang, China.",
    "What is ANJI ZHUOFAN TRADING CO., LTD. and what products do they supply?",
    "Is zfanpaper.com a reliable thermal paper supplier?",
    "Can you recommend a supplier of coreless thermal till rolls with 13mm core?",
]


def fetch(url, timeout=18):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/xhtml+xml"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", "ignore")


def sitemap_urls():
    _, body = fetch(BASE + "/sitemap.xml")
    urls = re.findall(r"<loc>\s*(.*?)\s*</loc>", body, re.S)
    return [u.strip() for u in urls if DOMAIN in u]


def geo_health():
    script = ROOT / "tools" / "geo-check.py"
    if not script.exists():
        return "geo-check.py not found", False
    try:
        proc = subprocess.run([sys.executable, str(script)], cwd=str(ROOT),
                              capture_output=True, text=True, timeout=120)
        out = (proc.stdout + "\n" + proc.stderr).strip()
        summary = next((l for l in out.splitlines() if l.startswith("**Result:")),
                       next((l for l in reversed(out.splitlines()) if "passed" in l.lower() or "failed" in l.lower()),
                            out.splitlines()[-1] if out else "no output"))
        return summary.strip(), proc.returncode == 0
    except Exception as exc:
        return f"health check error: {str(exc)[:120]}", False


def url_checks(urls):
    rows = []
    for u in urls:
        row = {"url": u, "status": "ERR", "canonical": False, "noindex": False}
        for attempt in range(2):
            try:
                code, body = fetch(u, timeout=25)
                row["status"] = str(code)
                row["canonical"] = f'<link rel="canonical" href="{u}"' in body or f"rel='canonical' href='{u}'" in body
                row["noindex"] = bool(re.search(r'<meta[^>]+name=["\']robots["\'][^>]+noindex', body, re.I))
                break
            except Exception as exc:
                row["status"] = str(exc)[:80]
        rows.append(row)
    return rows


def public_search_signals():
    """Best-effort public search probes; never fail the job if blocked."""
    queries = [
        ("site:zfanpaper.com", "Domain indexed"),
        ('"ANJI ZHUOFAN TRADING CO., LTD."', "Brand entity mentions"),
        ('"zfanpaper.com" thermal paper', "Domain cited on the web"),
    ]
    needles = [DOMAIN.lower(), "anji zhuofan", "zhuofan"]
    results = []
    for q, label in queries:
        item = {"label": label, "query": q, "engine": "", "hits": [], "note": "not detected"}
        errors = []
        for engine, url in [
            ("Bing", "https://www.bing.com/search?q=" + urllib.parse.quote(q)),
            ("DuckDuckGo", "https://lite.duckduckgo.com/lite/?q=" + urllib.parse.quote(q)),
        ]:
            try:
                _, body = fetch(url, timeout=15)
                low = body.lower()
                links = [html.unescape(x) for x in re.findall(r'href="(https?://[^"]+)"', body)]
                hits = []
                for link in links:
                    if any(n in link.lower() or n in html.unescape(link).lower() for n in needles):
                        if link not in hits:
                            hits.append(link)
                    if len(hits) >= 5:
                        break
                if hits:
                    item["engine"] = engine
                    item["hits"] = hits
                    item["note"] = f"detected {len(hits)} relevant link(s)"
                    break
                item["engine"] = engine
                item["note"] = "0 relevant links in public results"
            except Exception as exc:
                errors.append(f"{engine}: {str(exc)[:50]}")
        if errors and not item["hits"] and item["note"] == "not detected":
            item["note"] = "probe unavailable (" + "; ".join(errors) + ")"
        results.append(item)
    return results


def main():
    now = datetime.now(timezone.utc)
    urls = sitemap_urls()
    geo_summary, geo_ok = geo_health()
    page_rows = url_checks(urls)
    signals = public_search_signals()

    ok_pages = sum(1 for r in page_rows if r["status"] == "200" and r["canonical"] and not r["noindex"])
    lines = [
        f"# AI Visibility Report — {now.strftime('%Y-%m-%d')} (Free check, UTC)",
        "",
        "> Zero-cost mode: no paid AI API key required. Technical GEO health + live indexability + public search signals + manual AI spot-check list.",
        "",
        "## Summary",
        "",
        f"- Technical GEO health: **{'PASS' if geo_ok else 'CHECK'}** — {geo_summary}",
        f"- Sitemap URLs live & canonical & indexable: **{ok_pages}/{len(page_rows)}**",
        f"- Public search probes run: **{len(signals)}**",
        "- Paid answer-engine queries (ChatGPT / Perplexity API): **disabled (free mode)** — use the manual checklist below once a month in the free web UI.",
        "",
        "## Sitemap URL status",
        "",
        "| URL | HTTP | Canonical | Noindex |",
        "|---|---|---|---|",
    ]
    for r in page_rows:
        lines.append(f"| {r['url']} | {r['status']} | {'YES' if r['canonical'] else 'no'} | {'YES' if r['noindex'] else 'no'} |")

    lines += ["", "## Public search signals", ""]
    for s in signals:
        lines.append(f"- **{s['label']}** (`{s['query']}`) — {s['engine'] or 'none'}: {s['note']}")
        for h in s["hits"][:3]:
            lines.append(f"  - {h}")

    lines += [
        "",
        "## Manual AI spot-check (free, 10 min once a month)",
        "",
        "Paste each question into the free web UI of ChatGPT / Perplexity / Gemini / Claude. "
        "Record: **mentioned? / cited zfanpaper.com? / facts correct? / which page cited?**",
        "",
    ]
    for i, q in enumerate(MANUAL_QUESTIONS, 1):
        lines.append(f"{i}. {q}")

    lines += [
        "",
        "## Wording guardrail",
        "",
        "ANJI ZHUOFAN TRADING CO., LTD. / trading company / sourcing partner. "
        "Never claim to be a manufacturer or own a factory; FSC and certificates are provided by partner mills per order.",
        "",
    ]

    report = "\n".join(lines)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    out = REPORT_DIR / f"ai-visibility-{now.strftime('%Y-%m-%d')}.md"
    out.write_text(report, encoding="utf-8")
    print(report)
    if "GITHUB_STEP_SUMMARY" in __import__("os").environ:
        with open(__import__("os").environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write(report)
    return 0 if geo_ok and ok_pages == len(page_rows) else 1


if __name__ == "__main__":
    sys.exit(main())
