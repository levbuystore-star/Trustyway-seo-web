#!/usr/bin/env python3
"""
TrustWay Maintenance — Chicago Plumbing Website Python Automation & SEO Manager
Zero external dependencies (Python 3.8+ standard library only).

Features:
  1. Update phone number across all 21 HTML pages, JSON-LD schema & llms.txt (--phone)
  2. Update canonical domain across all HTML pages, sitemap.xml, robots.txt & llms.txt (--domain)
  3. Add a fresh completed Chicago job entry to index.html & bump sitemap lastmod (--add-job)
  4. Run full SEO, Brand/Logo & Call-Only (no price/email/form) audit (--audit)
  5. Launch local preview web server (--serve)

Usage examples:
  python3 trustway_chicago_seo_automator.py --site-dir ./chicago-plumber-website --audit
  python3 trustway_chicago_seo_automator.py --site-dir ./chicago-plumber-website --phone "(312) 555-0194"
  python3 trustway_chicago_seo_automator.py --site-dir ./chicago-plumber-website --domain "https://www.trustwaymaintenance.com"
  python3 trustway_chicago_seo_automator.py --site-dir ./chicago-plumber-website --add-job --area "Lincoln Park (60614)" --title "Frozen Copper Main Thawed" --summary "Restored full water flow in 45 mins."
  python3 trustway_chicago_seo_automator.py --site-dir ./chicago-plumber-website --serve --port 8000
"""

import argparse
import datetime
import functools
import http.server
import os
import re
import socketserver
import sys


def get_html_files(site_dir):
    return sorted(
        f for f in os.listdir(site_dir)
        if f.endswith(".html") and os.path.isfile(os.path.join(site_dir, f))
    )


def normalize_phone(phone_str):
    digits = re.sub(r"\D", "", phone_str)
    if len(digits) == 10:
        digits = "1" + digits
    if len(digits) != 11 or not digits.startswith("1"):
        raise ValueError(f"Please provide a valid 10-digit US Chicago phone number, got: {phone_str!r}")
    area, mid, last = digits[1:4], digits[4:7], digits[7:11]
    return {
        "display": f"({area}) {mid}-{last}",
        "tel": f"tel:+{digits}",
        "schema": f"+1-{area}-{mid}-{last}",
    }


def update_phone(site_dir, new_phone):
    p = normalize_phone(new_phone)
    changed = 0
    for fname in get_html_files(site_dir) + ["llms.txt"]:
        fpath = os.path.join(site_dir, fname)
        if not os.path.exists(fpath):
            continue
        txt = open(fpath, "r", encoding="utf-8").read()
        orig = txt
        txt = re.sub(r"tel:\+1\d{10}", p["tel"], txt)
        txt = re.sub(r"\+1-\d{3}-\d{3}-\d{4}", p["schema"], txt)
        txt = re.sub(r"\(\d{3}\)\s*\d{3}-\d{4}", p["display"], txt)
        if txt != orig:
            open(fpath, "w", encoding="utf-8").write(txt)
            changed += 1
    print(f"[OK] Updated phone to {p['display']} ({p['tel']}) across {changed} files.")


def update_domain(site_dir, new_domain):
    dom = new_domain.rstrip("/")
    if not dom.startswith(("http://", "https://")):
        dom = "https://" + dom
    changed = 0
    targets = get_html_files(site_dir) + ["sitemap.xml", "robots.txt", "llms.txt"]
    for fname in targets:
        fpath = os.path.join(site_dir, fname)
        if not os.path.exists(fpath):
            continue
        txt = open(fpath, "r", encoding="utf-8").read()
        orig = txt
        txt = re.sub(r"https?://(www\.)?trustwaymaintenance\.com", dom, txt)
        if txt != orig:
            open(fpath, "w", encoding="utf-8").write(txt)
            changed += 1
    print(f"[OK] Updated domain to {dom} across {changed} files.")


def add_completed_job(site_dir, area, title, summary):
    index_path = os.path.join(site_dir, "index.html")
    if not os.path.exists(index_path):
        raise FileNotFoundError(f"index.html not found in {site_dir}")

    today = datetime.date.today().strftime("%b %d, %Y")
    iso_today = datetime.date.today().isoformat()
    html = open(index_path, "r", encoding="utf-8").read()

    card_html = (
        f'<div style="background:#ffffff;border:1px solid #e2e8f0;border-radius:14px;'
        f'padding:14px 18px;text-align:left;box-shadow:0 4px 12px rgba(15,23,42,0.05);">'
        f'<div style="font-size:0.75rem;font-weight:800;color:#0284c7;text-transform:uppercase;">'
        f'✓ {today} &bull; {area}</div>'
        f'<div style="font-size:0.98rem;font-weight:800;color:#0f172a;margin:4px 0;">{title}</div>'
        f'<div style="font-size:0.86rem;color:#475569;line-height:1.5;">{summary}</div>'
        f'</div>'
    )

    feed_id = 'id="twRecentChicagoJobsGrid"'
    if feed_id in html:
        html = html.replace(feed_id + ">", feed_id + ">\n                " + card_html, 1)
    else:
        section_html = f"""
    <section id="twRecentChicagoJobs" style="padding:36px 20px;background:#ffffff;border-top:1px solid #e2e8f0;">
        <div style="max-width:1280px;margin:0 auto;">
            <div style="text-align:center;margin-bottom:20px;">
                <span class="tw-est-badge">🚚 Live Chicago Work Log</span>
                <h2 style="font-size:1.55rem;font-weight:900;color:#0f172a;margin:6px 0 4px;">Recently Completed Chicago Plumbing Jobs</h2>
            </div>
            <div id="twRecentChicagoJobsGrid" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px;">
                {card_html}
            </div>
        </div>
    </section>"""
        anchor = "<!-- Local Chicago SEO FAQ"
        if anchor in html:
            html = html.replace(anchor, section_html + "\n\n    " + anchor, 1)
        else:
            html = html.replace('<footer id="twUnifiedFooter">', section_html + '\n<footer id="twUnifiedFooter">', 1)

    open(index_path, "w", encoding="utf-8").write(html)

    sm_path = os.path.join(site_dir, "sitemap.xml")
    if os.path.exists(sm_path):
        sm = open(sm_path, "r", encoding="utf-8").read()
        sm = re.sub(r"<lastmod>\d{4}-\d{2}-\d{2}</lastmod>", f"<lastmod>{iso_today}</lastmod>", sm)
        open(sm_path, "w", encoding="utf-8").write(sm)

    print(f"[OK] Added fresh job log '{title}' ({area}) to index.html and updated sitemap.xml lastmod to {iso_today}.")


def run_audit(site_dir):
    html_files = get_html_files(site_dir)
    if not html_files:
        print(f"[ERROR] No HTML files found in {site_dir}")
        return 1

    issues = 0
    for fname in html_files:
        txt = open(os.path.join(site_dir, fname), "r", encoding="utf-8").read()
        low = txt.lower()
        checks = {
            "title": bool(re.search(r"<title>.*?chicago.*?</title>", low)),
            "meta_desc": bool(re.search(r'<meta\s+name="description"\s+content="[^"]+chicago[^"]+"', low)),
            "h1": len(re.findall(r"<h1\b", low)) == 1,
            "schema": "application/ld+json" in low and '"plumber"' in low,
            "brand_logo": "trustway" in low and "image/logo2.png" in low,
            "no_forms": "<form" not in low,
            "no_email": "mailto:" not in low and "help@trustway.com" not in low,
            "no_prices": not re.search(r"\$\s*\d+", txt) and not re.search(r"flat[- ]rate|pricerange|aggregateoffer", low),
        }
        failed = [k for k, ok in checks.items() if not ok]
        if failed:
            issues += 1
            print(f"[FAIL] {fname}: failed {', '.join(failed)}")
        else:
            print(f"[PASS] {fname}")

    print(f"\nAudit complete: {len(html_files)} pages checked, {issues} issues found.")
    return 0 if issues == 0 else 1


def serve_site(site_dir, port):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=site_dir)
    with socketserver.TCPServer(("127.0.0.1", port), handler) as httpd:
        print(f"Serving TrustWay Maintenance Chicago site from {site_dir} at http://127.0.0.1:{port}")
        print("Press Ctrl+C to stop.")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")


def main():
    parser = argparse.ArgumentParser(description="TrustWay Maintenance Chicago Plumbing Python SEO & Site Manager")
    parser.add_argument("--site-dir", default=".", help="Path to extracted website folder (default: current directory)")
    parser.add_argument("--phone", help='New US phone number, e.g. "(312) 555-0194"')
    parser.add_argument("--domain", help='Live domain URL, e.g. "https://www.trustwaymaintenance.com"')
    parser.add_argument("--add-job", action="store_true", help="Add a completed Chicago job card to index.html & refresh sitemap.xml")
    parser.add_argument("--area", default="Lincoln Park (60614)", help="Chicago neighborhood for --add-job")
    parser.add_argument("--title", default="Emergency Copper Pipe Repair", help="Job title for --add-job")
    parser.add_argument("--summary", default="Licensed plumber restored full water flow cleanly on first visit.", help="Job summary for --add-job")
    parser.add_argument("--audit", action="store_true", help="Audit all HTML pages for SEO, brand, and call-only compliance")
    parser.add_argument("--serve", action="store_true", help="Start a local HTTP preview server")
    parser.add_argument("--port", type=int, default=8000, help="Port for --serve (default: 8000)")
    args = parser.parse_args()

    if not os.path.isdir(args.site_dir):
        print(f"[ERROR] Directory not found: {args.site_dir}", file=sys.stderr)
        sys.exit(1)

    did_action = False
    if args.phone:
        update_phone(args.site_dir, args.phone)
        did_action = True
    if args.domain:
        update_domain(args.site_dir, args.domain)
        did_action = True
    if args.add_job:
        add_completed_job(args.site_dir, args.area, args.title, args.summary)
        did_action = True
    if args.audit or not did_action:
        rc = run_audit(args.site_dir)
        if rc != 0:
            sys.exit(rc)
    if args.serve:
        serve_site(args.site_dir, args.port)


if __name__ == "__main__":
    main()