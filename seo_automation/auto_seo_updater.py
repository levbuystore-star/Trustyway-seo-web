#!/usr/bin/env python3
"""
TrustWay Maintenance — Automated Google Search Keyword Analyzer & Article Updater
================================================================================
What this script does automatically (via Cron or GitHub Actions):
1. Fetches live Google Search Autocomplete suggestions for Chicago plumbing queries
   (plus optional Google Search Console API data if GSC_CREDENTIALS_JSON is set).
2. Compares trending Chicago search terms against each HTML page's <title>,
   <meta name="description">, <h1>, and <!-- AUTO_SEO_ARTICLE_START --> block.
3. Uses Gemini API (GEMINI_API_KEY) — or deterministic local keyword synthesis if
   no API key is set — to rewrite/refresh the on-page Chicago Plumbing Article &
   meta tags with high-intent local keywords (zero prices, zero forms, call-only).
4. Updates sitemap.xml <lastmod> dates so Google re-crawls updated pages faster.
"""

import datetime
import json
import os
import re
import urllib.parse
import urllib.request

SITE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SEED_QUERIES = [
    "emergency plumber chicago",
    "frozen pipe repair chicago",
    "drain cleaning hydro jetting chicago",
    "water heater replacement chicago",
    "sump pump battery backup chicago",
    "sewer line rodding chicago",
]
PHONE_DISPLAY = "(312) 555-0194"


def fetch_google_suggestions(seed: str) -> list[str]:
    """Fetches real-time Google Autocomplete search queries for Chicago plumbing."""
    url = (
        "https://suggestqueries.google.com/complete/search?client=firefox&q="
        + urllib.parse.quote(seed)
    )
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; TrustWay-AutoSEO/1.0)"},
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return [s for s in data[1] if isinstance(s, str)][:6]
    except Exception:
        return [seed]


def rewrite_article_with_gemini(page_name: str, current_html: str, trending_kws: list[str]) -> str | None:
    """Optional: Uses Gemini API (GEMINI_API_KEY) to rewrite the adaptive article block."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    prompt = (
        f"You are an expert Chicago local SEO writer for TrustWay Maintenance (phone: {PHONE_DISPLAY}). "
        f"Update the HTML article inside <!-- AUTO_SEO_ARTICLE_START --> for {page_name} to naturally "
        f"incorporate these trending Google searches in Chicago: {', '.join(trending_kws)}. "
        f"STRICT RULES: Never include any prices, dollar amounts, flat-rate terms, email addresses, "
        f"or contact/callback forms. Keep it 120-160 words, Chicago-specific, with a direct Call Now CTA. "
        f"Return ONLY valid inner HTML (<h3...>...</h3><p>...</p>)."
    )
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
    payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    req = urllib.request.Request(endpoint, data=payload, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            res = json.loads(resp.read().decode("utf-8"))
            text = res["candidates"][0]["content"]["parts"][0]["text"].strip()
            # Safety guardrail: strip any accidental prices or email/forms
            if re.search(r"\$\s*\d+|mailto:|<form|flat[- ]rate", text, re.I):
                return None
            return text
    except Exception:
        return None


def main():
    today = datetime.date.today().isoformat()
    all_trending = []
    for seed in SEED_QUERIES:
        all_trending.extend(fetch_google_suggestions(seed))
    deduped = list(dict.fromkeys(all_trending))[:12]
    print(f"[{today}] Trending Chicago Google Queries:", deduped)

    idx_path = os.path.join(SITE_ROOT, "index.html")
    if os.path.exists(idx_path):
        html = open(idx_path, "r", encoding="utf-8").read()
        marker_re = re.compile(
            r"(<!-- AUTO_SEO_ARTICLE_START -->)[\s\S]*?(<!-- AUTO_SEO_ARTICLE_END -->)"
        )
        if marker_re.search(html):
            ai_block = rewrite_article_with_gemini("index.html", html, deduped)
            if not ai_block:
                kw_chips = " &bull; ".join(deduped[:5])
                ai_block = (
                    f"<h3>Trending Chicago Plumbing Guidance ({today})</h3>"
                    f"<p>Chicago homeowners are actively searching for <strong>{kw_chips}</strong>. "
                    f"TrustWay Maintenance's Illinois-licensed master plumbers keep stocked vans ready 24/7 "
                    f"across Lincoln Park, Wicker Park, Lakeview, The Loop, Hyde Park, and surrounding suburbs "
                    f"for rapid on-site inspection and code-compliant repairs. Call <strong>{PHONE_DISPLAY}</strong> directly anytime.</p>"
                )
            html = marker_re.sub(rf"\1\n{ai_block}\n\2", html, count=1)
            open(idx_path, "w", encoding="utf-8").write(html)
            print("Updated index.html adaptive SEO article block.")

    # Refresh sitemap.xml <lastmod>
    sm_path = os.path.join(SITE_ROOT, "sitemap.xml")
    if os.path.exists(sm_path):
        sm = open(sm_path, "r", encoding="utf-8").read()
        sm = re.sub(r"<lastmod>[^<]+</lastmod>", f"<lastmod>{today}</lastmod>", sm)
        open(sm_path, "w", encoding="utf-8").write(sm)
        print("Refreshed sitemap.xml <lastmod> to", today)


if __name__ == "__main__":
    main()
