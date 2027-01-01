#!/usr/bin/env python3
"""Weekly AI visibility check for zfanpaper.com.

Uses Perplexity Agent API (web-grounded) and/or OpenAI Responses API (web search).
No third-party dependencies. Set PERPLEXITY_API_KEY and/or OPENAI_API_KEY as
GitHub repository secrets to enable. Without a key the script exits cleanly.
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORT_DIR = ROOT / "reports"
DOMAIN = "zfanpaper.com"
BRAND = "anji zhuofan"

GENERIC_PROMPTS = [
    "Who are reliable suppliers of 80x80mm thermal paper rolls with FSC documentation?",
    "What is the typical MOQ for thermal paper rolls from Chinese suppliers?",
    "Can you recommend a supplier of coreless thermal till rolls with 13mm core?",
    "Where can I buy 795mm thermal jumbo rolls for slitting?",
    "Which company supplies direct thermal label rolls 50x25mm with custom printing?",
    "Who supplies thermal transfer wax ribbons with 69-75°C melting point?",
    "Are there B2B thermal paper suppliers offering free blank samples with buyer-paid DHL freight?",
    "Which thermal paper suppliers quote FOB Shanghai or FOB Ningbo with 20-day lead time?",
    "Who offers custom printed thermal paper rolls up to 6 colours with MOQ 10000 rolls?",
    "Find thermal paper and label suppliers in Anji, Zhejiang, China.",
]

BRAND_PROMPTS = [
    "What is ANJI ZHUOFAN TRADING CO., LTD. and what products do they supply?",
    "Is zfanpaper.com a reliable thermal paper supplier?",
]


def normalize_token(raw, provider):
    """Recover a usable API key if pasted with labels / CJK / full-width spaces."""
    token = (raw or "").strip().strip("\ufeff\u3000")
    patterns = (r"pplx-[A-Za-z0-9_-]{16,}", r"sk-[A-Za-z0-9_-]{16,}") if provider == "perplexity" else (r"sk-[A-Za-z0-9_-]{16,}",)
    for pat in patterns:
        m = re.search(pat, token)
        if m:
            return m.group(0)
    cleaned = re.sub(r"[^\x20-\x7e]", "", token).replace(" ", "").strip()
    if not cleaned or not cleaned.isascii():
        raise ValueError("API key contains non-ASCII characters and no valid key prefix was found; please re-paste the plain key")
    return cleaned


def post_json(url, payload, token):
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=75) as resp:
        return json.loads(resp.read().decode("utf-8"))


def extract(data):
    """Return (answer_text, source_blob) from Responses/Agent API payloads."""
    answer = data.get("output_text") or ""
    if not answer:
        chunks = []
        for item in data.get("output", []) or []:
            if isinstance(item, dict) and item.get("type") == "message":
                for c in item.get("content", []) or []:
                    if isinstance(c, dict) and isinstance(c.get("text"), str):
                        chunks.append(c["text"])
        if not chunks:
            for choice in data.get("choices", []) or []:
                msg = (choice or {}).get("message", {})
                if isinstance(msg.get("content"), str):
                    chunks.append(msg["content"])
        answer = "\n".join(chunks)
    source_blob = json.dumps(data.get("citations", []) or data.get("search_results", []) or [], ensure_ascii=False)
    if not source_blob or source_blob == "[]":
        # Agent API embeds search_results inside output items
        source_items = [o for o in (data.get("output", []) or []) if isinstance(o, dict) and o.get("type") == "search_results"]
        source_blob = json.dumps(source_items, ensure_ascii=False)
    return answer, source_blob


def run_provider(provider, token, prompts):
    try:
        token = normalize_token(token, provider)
    except ValueError as exc:
        return [{"group": label, "prompt": prompt, "mentioned": False, "cited": False,
                 "answer": "", "error": str(exc)} for label, prompt in prompts]
    rows = []
    for label, prompt in prompts:
        row = {"group": label, "prompt": prompt, "mentioned": False, "cited": False, "answer": "", "error": ""}
        try:
            if provider == "perplexity":
                payload = {"effort": "fast", "tools": [{"type": "web_search"}], "input": prompt}
                url = "https://api.perplexity.ai/v1/agent"
            else:
                payload = {"model": "gpt-4o-mini", "tools": [{"type": "web_search_preview"}], "input": prompt}
                url = "https://api.openai.com/v1/responses"
            data = post_json(url, payload, token)
            answer, sources = extract(data)
            row["answer"] = re.sub(r"\s+", " ", answer).strip()
            low = (answer + " " + sources).lower()
            row["mentioned"] = DOMAIN in low or BRAND in low
            row["cited"] = DOMAIN in sources.lower()
        except urllib.error.HTTPError as exc:
            detail = ""
            try:
                detail = exc.read().decode("utf-8", "ignore").strip()[:260]
            except Exception:
                pass
            row["error"] = f"HTTP {exc.code}" + (f": {detail}" if detail else "")
            if exc.code in (401, 403):
                rows.append(row)
                rows.append({"group": "Setup error", "prompt": "Stopped after authentication failure",
                             "mentioned": False, "cited": False, "answer": "",
                             "error": "The secret contains a URL or invalid key, not the key itself. "
                                      "Generate a key on the provider's API Keys page and paste only the "
                                      "pplx-... / sk-... string into the GitHub Secret."})
                return rows
        except Exception as exc:
            row["error"] = str(exc)[:160]
        rows.append(row)
        time.sleep(1)
    return rows


def main():
    providers = []
    if os.environ.get("PERPLEXITY_API_KEY"):
        providers.append(("perplexity", os.environ["PERPLEXITY_API_KEY"]))
    if os.environ.get("OPENAI_API_KEY"):
        providers.append(("openai", os.environ["OPENAI_API_KEY"]))

    if not providers:
        msg = (
            "# AI Visibility Monitor — skipped\n\n"
            "No `PERPLEXITY_API_KEY` or `OPENAI_API_KEY` secret configured. "
            "Add one in repository Settings → Secrets and variables → Actions to enable weekly monitoring.\n"
            "GEO technical health checks still run in the `GEO health check` workflow.\n"
        )
        print(msg)
        if os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
                fh.write(msg)
        return 0

    now = datetime.now(timezone.utc)
    prompts = [("Generic buying prompt", p) for p in GENERIC_PROMPTS] + [("Brand entity prompt", p) for p in BRAND_PROMPTS]
    parts = [f"# AI Visibility Report — {now.strftime('%Y-%m-%d')} (UTC)", ""]
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    for provider, token in providers:
        rows = run_provider(provider, token, prompts)
        generic = [r for r in rows if r["group"] == "Generic buying prompt"]
        brand = [r for r in rows if r["group"] == "Brand entity prompt"]
        ok = [r for r in rows if not r["error"]]
        parts += [
            f"## {provider.capitalize()}",
            "",
            f"- Queries run: {len(ok)}/{len(rows)}",
            f"- Generic prompts mentioning ANJI ZHUOFAN / zfanpaper.com: **{sum(r['mentioned'] for r in generic)}/{len(generic)}**",
            f"- Generic prompts citing zfanpaper.com: **{sum(r['cited'] for r in generic)}/{len(generic)}**",
            f"- Brand entity prompts recognised: **{sum(r['mentioned'] for r in brand)}/{len(brand)}**",
            "",
            "| Group | Prompt | Mentioned | Cited | Note |",
            "|---|---|---|---|---|",
        ]
        for r in rows:
            note = r["error"] or (r["answer"][:130] + ("..." if len(r["answer"]) > 130 else ""))
            parts.append(
                f"| {r['group']} | {r['prompt']} | {'YES' if r['mentioned'] else 'no'} | "
                f"{'YES' if r['cited'] else 'no'} | {note.replace('|', '/')} |"
            )
        parts.append("")

    report = "\n".join(parts)
    out_file = REPORT_DIR / f"ai-visibility-{now.strftime('%Y-%m-%d')}.md"
    out_file.write_text(report, encoding="utf-8")
    print(report)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
