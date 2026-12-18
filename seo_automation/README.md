# TrustWay Maintenance — Automated Google Search & Article Updater

Static HTML websites cannot rewrite their own files on a server without an automation runner.
This folder gives you **100% automated Google keyword analysis + article updating**:

## How It Works
1. `auto_seo_updater.py` fetches live Google Autocomplete search queries for Chicago plumbing (and optionally connects to Gemini via `GEMINI_API_KEY`).
2. It updates the `<!-- AUTO_SEO_ARTICLE_START -->` ... `<!-- AUTO_SEO_ARTICLE_END -->` article block in `index.html` with those trending Chicago search terms—strictly preserving your **zero prices, zero email, zero contact forms, call-only** rules.
3. It refreshes `<lastmod>` dates in `sitemap.xml` so Google re-crawls your updated pages automatically.

## Setup (2 Minutes on GitHub Pages / Netlify / Vercel / cPanel Cron)
- **GitHub Actions (Free):** Push this website folder to a GitHub repo, add `GEMINI_API_KEY` in **Settings → Secrets → Actions**, and `.github/workflows/auto_seo_cron.yml` runs automatically every Monday & Thursday.
- **VPS / cPanel Cron:** Run `python3 seo_automation/auto_seo_updater.py` on a cron schedule (`0 6 * * 1,4`).
