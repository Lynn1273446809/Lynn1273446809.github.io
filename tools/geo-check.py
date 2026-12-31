#!/usr/bin/env python3
"""GEO / AI-readiness health check for the ANJI ZHUOFAN static site.

No third-party dependencies. Runs locally or in GitHub Actions.
"""
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

SITE = Path(os.environ["SITE_DIR"]).resolve() if os.environ.get("SITE_DIR") else None
if SITE is None:
    parent = Path(__file__).resolve().parent.parent
    candidate = parent / "site"
    SITE = candidate if candidate.is_dir() else parent

AI_BOTS = ["OAI-SearchBot", "ChatGPT-User", "PerplexityBot", "Claude-SearchBot", "Google-Extended"]
RED_LINES = [
    "our factory",
    "we are a manufacturer",
    "our 4 production lines",
    "23 years",
    "FEC certification",
    "paperchoice.en.alibaba.com",
]
DOMAIN = "https://zfanpaper.com/"

passed, failed = [], []


def check(ok, label, detail=""):
    (passed if ok else failed).append(f"{label}" + (f" — {detail}" if detail else ""))


class RefParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        for key in ("src", "href"):
            val = a.get(key)
            if val and not val.startswith(("http://", "https://", "mailto:", "#", "tel:", "javascript:")):
                self.refs.append(val.split("#")[0].split("?")[0])


# 1. robots.txt: explicit allowance for AI search crawlers
robots = (SITE / "robots.txt").read_text(encoding="utf-8") if (SITE / "robots.txt").exists() else ""
blocks = re.findall(r"User-agent:\s*([^\r\n]+)(.*?)(?=\n\s*User-agent:|\n\s*Sitemap:|\Z)", robots, re.S | re.I)
for bot in AI_BOTS:
    found = False
    for ua, body in blocks:
        if ua.strip().lower() == bot.lower() and re.search(r"Allow:\s*/", body, re.I):
            found = True
            break
    check(found, f"robots.txt allows {bot}")
check("Allow: /" in robots, "robots.txt wildcard allows all")
check("Sitemap: https://zfanpaper.com/sitemap.xml" in robots, "robots.txt declares sitemap")

# 2. JSON-LD validity
pages = sorted(SITE.glob("*.html"))
check(len(pages) >= 8, "HTML page count", f"{len(pages)} pages")
jsonld_count = 0
for p in pages:
    s = p.read_text(encoding="utf-8")
    for idx, m in enumerate(re.finditer(r'<script type="application/ld\+json">(.*?)</script>', s, re.S)):
        jsonld_count += 1
        try:
            json.loads(m.group(1))
            check(True, f"JSON-LD valid: {p.name}#{idx + 1}")
        except Exception as exc:
            check(False, f"JSON-LD invalid: {p.name}#{idx + 1}", str(exc))
check(jsonld_count >= 4, "JSON-LD blocks present", f"{jsonld_count} blocks")
check('"@type": "Organization"' in (SITE / "index.html").read_text(encoding="utf-8")
      and '"sameAs"' in (SITE / "index.html").read_text(encoding="utf-8"),
      "Organization JSON-LD has sameAs anchors")
check('"@type": "FAQPage"' in (SITE / "faq.html").read_text(encoding="utf-8"),
      "faq.html has FAQPage schema")

# 3. sitemap.xml validity and noindex check
sitemap_path = SITE / "sitemap.xml"
try:
    root = ET.parse(sitemap_path).getroot()
    locs = [x.text.strip() for x in root.iter() if x.tag.endswith("loc") and x.text]
    check(len(locs) >= 8, "sitemap URL count", f"{len(locs)} URLs")
    check(any(u.endswith("/specs.html") for u in locs), "sitemap includes specs.html")
    bad_locs = []
    noindex_in_sitemap = []
    for u in locs:
        if not u.startswith(DOMAIN):
            bad_locs.append(u)
            continue
        rel = u[len(DOMAIN):] or "index.html"
        f = SITE / rel
        if not f.exists():
            bad_locs.append(u)
        elif "noindex" in f.read_text(encoding="utf-8").lower():
            noindex_in_sitemap.append(u)
    check(not bad_locs, "sitemap URLs all map to local files", ", ".join(bad_locs))
    check(not noindex_in_sitemap, "sitemap excludes noindex pages", ", ".join(noindex_in_sitemap))
except Exception as exc:
    check(False, "sitemap.xml parse", str(exc))

# 4. SEO basics and local references
for p in pages:
    s = p.read_text(encoding="utf-8")
    if p.name != "thanks.html":
        check(bool(re.search(r'<link rel="canonical"', s)), f"canonical present: {p.name}")
        check(bool(re.search(r"<title>.+</title>", s, re.I)), f"title present: {p.name}")
        check(bool(re.search(r'<meta name="description"', s, re.I)), f"meta description present: {p.name}")
    parser = RefParser()
    parser.feed(s)
    missing = sorted({r for r in parser.refs if r and not (SITE / r).exists()})
    check(not missing, f"local refs valid: {p.name}", ", ".join(missing))

# 5. Compliance red lines
texts = {p.name: p.read_text(encoding="utf-8").lower() for p in pages}
llms = SITE / "llms.txt"
if llms.exists():
    texts["llms.txt"] = llms.read_text(encoding="utf-8").lower()
hits = [f"{name}:{word}" for name, s in texts.items() for word in RED_LINES if word.lower() in s]
check(not hits, "compliance red lines clean", ", ".join(hits))

# 6. AI-extractable plain-text spec page
specs = (SITE / "specs.html").read_text(encoding="utf-8") if (SITE / "specs.html").exists() else ""
answers = re.findall(r'<p class="answer">(.*?)</p>', specs, re.S)
check(len(answers) >= 10, "specs.html direct answer blocks", f"{len(answers)} answers")
check('"@type": "FAQPage"' in specs and '"@type": "ItemList"' in specs,
      "specs.html has FAQPage + ItemList schema")
check(llms.exists() and "FSC" in llms.read_text(encoding="utf-8") and "MOQ" in llms.read_text(encoding="utf-8"),
      "llms.txt exists with key facts")

# 7. Enquiry funnel integrity (product prefill links, delivery, source tracking)
from urllib.parse import unquote
js = (SITE / "assets/site.js").read_text(encoding="utf-8") if (SITE / "assets/site.js").exists() else ""
contact = (SITE / "contact.html").read_text(encoding="utf-8")
sel = re.search(r'<select name="product">(.*?)</select>', contact, re.S)
options = set(re.findall(r'<option>([^<]+)</option>', sel.group(1))) if sel else set()
alias_block = re.search(r"var productAliases = \{(.*?)\};", js, re.S)
aliases = set(re.findall(r"'([^']+)':", alias_block.group(1))) if alias_block else set()
params_used = set()
for p in pages:
    for raw in re.findall(r'contact\.html\?product=([^"&\s]+)', p.read_text(encoding="utf-8")):
        params_used.add(unquote(raw))
unmapped = sorted(v for v in params_used if v not in options and v not in aliases)
check(bool(params_used) and not unmapped, "all ?product= links map to form options", ", ".join(unmapped))
check("formsubmit.co/ajax/lynn.lee@zfanpaper.com" in js, "form delivery endpoint intact")
check("landing_page" in js and "referrer" in js, "enquiry attribution fields present")
check('name="source"' in contact, "AI/discovery source select present")
check("quick-picks" in contact and "quick-picks" in (SITE / "index.html").read_text(encoding="utf-8"),
      "quick-start presets present")
for landing in ("samples.html", "80x80-thermal-roll.html", "direct-thermal-labels.html"):
    check((SITE / landing).exists(), f"landing page exists: {landing}")

# Report
lines = [
    "# GEO Health Check",
    "",
    f"Site: `{SITE}`",
    "",
    f"**Result: {'PASS' if not failed else 'FAIL'}** — {len(passed)} passed, {len(failed)} failed",
    "",
]
if failed:
    lines += ["## Failed", ""] + [f"- {x}" for x in failed] + [""]
lines += ["## Passed", ""] + [f"- {x}" for x in passed] + [""]
report = "\n".join(lines)
print(report)

summary_file = os.environ.get("GITHUB_STEP_SUMMARY")
if summary_file:
    with open(summary_file, "a", encoding="utf-8") as fh:
        fh.write(report)

sys.exit(1 if failed else 0)
