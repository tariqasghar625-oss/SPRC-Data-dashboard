# -*- coding: utf-8 -*-
"""
auto_update_all.py
SPRC Pakistan Data Portal & Weekly Review — Unified Automated Pipeline
----------------------------------------------------------------------
Runs completely automatically (no manual steps needed):
  1. Fetches live USD/PKR exchange rate.
  2. Builds all 52 verified official time-series with:
       - Proper plain-English names (no cryptic ticker symbols displayed in UI)
       - Explicit formatted values WITH UNITS (e.g., "Rs 276.29", "$16.0 Bn", "63.3%")
       - Dedicated Karandaaz/SBP-style Sector categories (separate views)
       - Plain-English public summaries ("What it measures" + "Why it matters")
  3. Scans 13 reliable Pakistani press, ministry circular, official, geo-strategic &
     security feeds (strictly excluding unreliable aggregators like Mettis Global)
     to auto-populate the Weekly Review (Swiss Gallery Grid #7) & compact live wire.
  4. Caches SPRC's official logo locally as base64 for crisp PNG exports.
  5. Outputs data/portal_data.json, data/portal_data.js, and data/sprc_logo_b64.js.
"""

import os
import re
import csv
import json
import base64
import html as html_lib
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)
MANUAL_CSV = os.path.join(BASE_DIR, "sprc_manual_updates.csv")

# Import base 52 verified series from update_data.py so zero verified numbers are lost
import sys
sys.path.insert(0, BASE_DIR)
import update_data as base_ud


SECTORS = [
    {
        "slug": "external-sector",
        "name": "External Sector & Exchange Rate",
        "old_cat": "External & FX",
        "desc": "Foreign exchange reserves, Real Effective Exchange Rate (REER), USD/PKR, remittances, current account, FDI, and external debt servicing."
    },
    {
        "slug": "trade-tariffs",
        "name": "International Trade, Tariffs & Customs",
        "old_cat": "Trade & Tariffs",
        "desc": "Merchandise exports, imports, trade balance, textile/petroleum/machinery groups, services trade, FBR customs duties, import-stage sales tax, and statutory tariff schedules."
    },
    {
        "slug": "sme-export-finance",
        "name": "SME & Export Financing",
        "old_cat": "SME & Export Finance",
        "desc": "Outstanding SME financing, fixed investment, working capital, trade finance loans, borrower counts, NPLs, and Export Finance Scheme (EFS) allocation."
    },
    {
        "slug": "banking-loans",
        "name": "Banking Sector & Loan Portfolios",
        "old_cat": "Banking & Loans",
        "desc": "Policy rate, commercial bank investments vs. advances (Net ADR/IDR), private credit to GDP, OMO liquidity injections, deposits, profits, and loan-type breakdown."
    },
    {
        "slug": "public-finance",
        "name": "Public Finance & Sovereign Debt",
        "old_cat": "Fiscal & Debt",
        "desc": "Consolidated fiscal and primary balances, federal debt mark-up vs. FBR tax collections, total public debt, domestic debt, and power-sector circular debt."
    },
    {
        "slug": "prices-markets",
        "name": "Inflation, Markets & IT Exports",
        "old_cat": "Prices & New Services",
        "desc": "Consumer Price Index (CPI) inflation, food imports, IT and freelancer export receipts, and PSX retail investor accounts."
    },
    {
        "slug": "global-outlook",
        "name": "Global Economic Outlook & Shocks",
        "old_cat": "Global Shocks",
        "desc": "Global Brent crude oil, U.S. Federal Reserve interest rates, and UN FAO global food price index transmitting into Pakistan's economy."
    }
]


SOURCE_URLS = {
    "PKREER": "https://www.sbp.org.pk/ecodata/REER-Index.pdf",
    "PKSBPRES": "https://www.sbp.org.pk/ecodata/forex.pdf",
    "PKUSDPKR": "https://www.sbp.org.pk/ecodata/rates/m2m/m2m-current.asp",
    "PKTDREM": "https://www.pbs.gov.pk/trade-tables",
    "PKCADGDP": "https://www.sbp.org.pk/ecodata/Balancepayment_Summary.pdf",
    "PKREMIT": "https://www.sbp.org.pk/ecodata/Homeremit.pdf",
    "PKEXTSERV": "https://www.sbp.org.pk/ecodata/PakDebt.pdf",
    "PKGEXPORTS": "https://www.pbs.gov.pk/trade-tables",
    "PKGIMPORTS": "https://www.pbs.gov.pk/trade-tables",
    "PKCUSTOMS": "https://www.fbr.gov.pk/revenue-collection/131190",
    "PKTARIFF": "https://www.commerce.gov.pk/",
    "PKSMEFIN": "https://www.sbp.org.pk/smefd/quarterly-review/index.asp",
    "PKSMESHARE": "https://www.sbp.org.pk/smefd/quarterly-review/index.asp",
    "PKSMENPL": "https://www.sbp.org.pk/smefd/quarterly-review/index.asp",
    "PKSMEFIXED": "https://www.sbp.org.pk/smefd/quarterly-review/index.asp",
    "PKSMEWC": "https://www.sbp.org.pk/smefd/quarterly-review/index.asp",
    "PKSMETRADE": "https://www.sbp.org.pk/smefd/quarterly-review/index.asp",
    "PKSMEBORR": "https://www.sbp.org.pk/smefd/quarterly-review/index.asp",
    "PKSMEMFG": "https://www.sbp.org.pk/smefd/quarterly-review/index.asp",
    "PKEFSSME": "https://www.sbp.org.pk/smefd/index.asp",
    "PKPVTCRED": "https://data.worldbank.org/indicator/FD.AST.PRVT.GD.ZS?locations=PK",
    "PKLOANTYPES": "https://www.sbp.org.pk/publications/q_reviews/q_reviews.htm",
    "PKPOLRATE": "https://www.sbp.org.pk/m_policy/index.asp",
    "PKBANKINV": "https://www.sbp.org.pk/publications/q_reviews/q_reviews.htm",
    "PKNETADR": "https://www.sbp.org.pk/publications/q_reviews/q_reviews.htm",
    "PKNETIDR": "https://www.sbp.org.pk/publications/q_reviews/q_reviews.htm",
    "PKBANKASSETS": "https://www.sbp.org.pk/publications/q_reviews/q_reviews.htm",
    "PKBANKPAT": "https://www.sbp.org.pk/publications/q_reviews/q_reviews.htm",
    "PKBANKROE": "https://www.sbp.org.pk/publications/q_reviews/q_reviews.htm",
    "PKBANKCAR": "https://www.sbp.org.pk/publications/q_reviews/q_reviews.htm",
    "PKDEPOSITS": "https://www.sbp.org.pk/publications/q_reviews/q_reviews.htm",
    "PKADVANCES": "https://www.sbp.org.pk/publications/q_reviews/q_reviews.htm",
    "PKGROSSNPL": "https://www.sbp.org.pk/publications/q_reviews/q_reviews.htm",
    "PKMARKUPTAX": "https://www.finance.gov.pk/fiscal_main.html",
    "PKFISCDEF": "https://www.finance.gov.pk/fiscal_main.html",
    "PKPRIMBAL": "https://www.finance.gov.pk/fiscal_main.html",
    "PKPUBDEBT": "https://www.finance.gov.pk/dpco.html",
    "PKDEBTGDP": "https://www.finance.gov.pk/dpco.html",
    "PKFBRTAX": "https://www.fbr.gov.pk/revenue-collection/131190",
    "PKCIRCDEBT": "https://power.gov.pk/",
    "PKCPI": "https://www.pbs.gov.pk/cpi",
    "PKFOODIMP": "https://www.pbs.gov.pk/trade-tables",
    "PKPSXUIN": "https://www.nccpl.com.pk/",
    "PKITEXP": "https://www.sbp.org.pk/ecodata/Export_Receipts_by_Service.pdf",
    "PKGDPGROW": "https://www.pbs.gov.pk/national-accounts-tables",
    "PKFDI": "https://www.sbp.org.pk/ecodata/NIFP_Arch/index.asp",
    "PKPROFREP": "https://www.sbp.org.pk/ecodata/Repatriation.pdf",
    "PKM2RES": "https://easydata.sbp.org.pk/",
    "PKOMO": "https://www.sbp.org.pk/ecodata/OMO.pdf",
    "GLBRENT": "https://www.eia.gov/dnav/pet/hist/rbrteD.htm",
    "GLUSFED": "https://fred.stlouisfed.org/series/DFEDTARU",
    "GLFAOFOOD": "https://www.fao.org/worldfoodsituation/foodpricesindex/en/",
}


def format_with_unit(val, units):
    u = (units or "").lower()
    sign = "-" if isinstance(val, (int, float)) and val < 0 else ""
    av = abs(val) if isinstance(val, (int, float)) else val
    if "usd billions" in u:
        return f"{sign}${av} Bn"
    if "usd per barrel" in u:
        return f"{sign}${av}/bbl"
    if "pkr trillions" in u:
        return f"{sign}Rs {av} Tn"
    if "pkr billions" in u:
        return f"{sign}Rs {av:,.1f} Bn" if isinstance(av, (int, float)) and av >= 100 else f"{sign}Rs {av} Bn"
    if "pkr per 1 usd" in u:
        return f"{sign}Rs {av} / USD"
    if "thousands of accounts" in u:
        return f"{val:,.1f}k Accounts"
    if "number of borrowers" in u:
        return f"{int(round(val)):,} Borrowers"
    if "ratio (x)" in u:
        return f"{val}x"
    if "percent" in u or "(%)" in u:
        return f"{val}%"
    if "index" in u:
        return f"{val} (Index)"
    return f"{val} {units}"


def short_ticker_text(title, val, units):
    short_name = title.split("(")[0].strip()
    repl = {
        "Real Effective Exchange Rate": "REER",
        "SBP Liquid Foreign Exchange Reserves": "SBP Reserves",
        "USD / PKR Interbank Exchange Rate": "USD / PKR",
        "Goods Trade Deficit to Remittances Ratio": "Trade / Remit",
        "Workers' Remittances": "Remittances",
        "Merchandise Goods Exports": "Goods Exports",
        "Merchandise Goods Imports": "Goods Imports",
        "Outstanding SME Financing": "SME Financing",
        "Domestic Credit to Private Sector by Banks": "Private Credit / GDP",
        "SBP Monetary Policy Rate": "Policy Rate",
        "Commercial Bank Net Investments to Total Assets": "Bank Investments",
        "Commercial Bank Net Advances-to-Deposit Ratio": "Bank Net ADR",
        "Federal Debt Mark-up Payments to FBR Tax Revenue": "Debt Mark-up / Tax",
        "Headline Consumer Price Index": "CPI Inflation",
        "PSX / CDC Total Retail Investor Accounts": "PSX Retail Accounts",
        "Real GDP Growth Rate": "Real GDP Growth",
        "SBP Open Market Operation": "SBP OMOs",
        "Global Brent Crude Oil Price": "Brent Crude",
        "US Federal Reserve Funds Rate": "US Fed Rate",
    }
    for k, v in repl.items():
        if short_name.startswith(k):
            short_name = v
            break
    return short_name, format_with_unit(val, units)


def build_public_summary(s):
    vals = [d[1] for d in s["data"]]
    first_p, first_v = s["data"][0]
    last_p, last_v = s["data"][-1]
    hi = max(s["data"], key=lambda x: x[1])
    lo = min(s["data"], key=lambda x: x[1])
    u = s["units"]
    return {
        "latest_formatted": format_with_unit(last_v, u),
        "earliest_formatted": f"{format_with_unit(first_v, u)} ({first_p})",
        "high_formatted": f"{format_with_unit(hi[1], u)} ({hi[0]})",
        "low_formatted": f"{format_with_unit(lo[1], u)} ({lo[0]})",
        "plain_english": s["note"],
    }


def cache_sprc_logo():
    b64_js = os.path.join(DATA_DIR, "sprc_logo_b64.js")
    png_path = os.path.join(DATA_DIR, "sprc-logo.png")
    if os.path.exists(b64_js) and os.path.exists(png_path):
        return
    try:
        req = urllib.request.Request(
            "https://www.sprc.org.pk/wp-content/uploads/2020/06/sprc-logo-icon.png",
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36", "Accept": "image/*,*/*"},
        )
        raw = urllib.request.urlopen(req, timeout=10).read()
        with open(png_path, "wb") as f:
            f.write(raw)
        b64 = base64.b64encode(raw).decode("ascii")
        with open(b64_js, "w", encoding="utf-8") as f:
            f.write(f'window.SPRC_LOGO_DATA_URI = "data:image/png;base64,{b64}";\n')
    except Exception as e:
        print(f"[Info] Logo cache skipped: {e}")


# ── RELIABLE-SOURCES WEEKLY REVIEW SCANNER (NO METTIS GLOBAL / CLICKBAIT) ──
RELIABLE_FEEDS = [
    ("Dawn", "Press", "https://www.dawn.com/feeds/business"),
    ("Dawn National", "Press", "https://www.dawn.com/feeds/home"),
    ("Business Recorder", "Press", "https://news.google.com/rss/search?q=site:brecorder.com+Pakistan+economy+OR+SBP+OR+FBR+OR+trade&hl=en-PK&gl=PK&ceid=PK:en"),
    ("Express Tribune", "Press", "https://tribune.com.pk/feed/business"),
    ("Profit (Pakistan Today)", "Press", "https://profit.pakistantoday.com.pk/feed/"),
    ("The News International", "Press", "https://news.google.com/rss/search?q=site:thenews.com.pk+Pakistan+economy+OR+IMF+OR+SBP+OR+security&hl=en-PK&gl=PK&ceid=PK:en"),
    ("Arab News Pakistan", "Press", "https://news.google.com/rss/search?q=site:arabnews.pk+Pakistan&hl=en-PK&gl=PK&ceid=PK:en"),
    ("SBP & Monetary Policy", "Ministry / Circular", "https://news.google.com/rss/search?q=%22State+Bank+of+Pakistan%22+(circular+OR+reserves+OR+%22policy+rate%22+OR+remittances)&hl=en-PK&gl=PK&ceid=PK:en"),
    ("MoF, FBR & Commerce SROs", "Ministry / Circular", "https://news.google.com/rss/search?q=(FBR+SRO+OR+%22Ministry+of+Finance%22+OR+%22Ministry+of+Commerce%22+OR+NEPRA+OR+SECP)+Pakistan&hl=en-PK&gl=PK&ceid=PK:en"),
    ("Officials & Multilaterals", "Official Statement", "https://news.google.com/rss/search?q=(%22Muhammad+Aurangzeb%22+OR+%22Jameel+Ahmad%22+OR+IMF+OR+%22World+Bank%22)+Pakistan+economy&hl=en-PK&gl=PK&ceid=PK:en"),
    ("Geo-Strategic Wire", "Geo-Strategic", "https://news.google.com/rss/search?q=Pakistan+(China+OR+CPEC+OR+Saudi+OR+UAE+OR+Iran+OR+US+OR+India+OR+%22Middle+East%22)+(site:dawn.com+OR+site:reuters.com+OR+site:aljazeera.com+OR+site:arabnews.pk)&hl=en-PK&gl=PK&ceid=PK:en"),
    ("Security & Borders Watch", "Security", "https://news.google.com/rss/search?q=Pakistan+(Balochistan+OR+%22Reko+Diq%22+OR+KP+OR+ISPR+OR+border+OR+security)+(site:dawn.com+OR+site:reuters.com+OR+site:aljazeera.com+OR+site:thenews.com.pk)&hl=en-PK&gl=PK&ceid=PK:en"),
]

WEEKLY_DOMAINS = [
    {"id": "fiscal_external", "title": "FISCAL, MONETARY & EXTERNAL", "kws": ["sbp", "state bank", "reserves", "rupee", "pkr", "dollar", "remittance", "imf", "fiscal", "budget", "debt", "eurobond", "policy rate", "fbr", "tax", "customs", "world bank", "adb", "aurangzeb"]},
    {"id": "trade_industry", "title": "TRADE, INDUSTRY & ENERGY", "kws": ["export", "import", "trade", "tariff", "cotton", "wheat", "sugar", "petrol", "diesel", "oil", "gas", "lng", "electricity", "power", "solar", "sme", "industry", "psx", "bank", "it ", "freelance", "grid"]},
    {"id": "geostrategic", "title": "GEO-STRATEGIC & FOREIGN AFFAIRS", "kws": ["china", "cpec", "saudi", "uae", "gulf", "iran", "afghanistan", "india", "united states", "washington", "central asia", "middle east", "red sea", "diplomacy", "foreign office", "corridor", "bilateral"]},
    {"id": "security", "title": "INTERNAL & REGIONAL SECURITY", "kws": ["security", "ispr", "military", "army", "terror", "militant", "attack", "balochistan", "reko diq", "khyber", "border", "ttp", "bla", "drone", "defence", "counterterrorism", "parliament"]},
]


def clean_headline(raw_title):
    t = html_lib.unescape(raw_title or "").strip()
    t = re.sub(r"\s+[-|–—]\s+[A-Za-z0-9 .&'()]+$", "", t).strip()
    t = re.sub(r"\s+[-|–—]\s+[A-Za-z0-9 .&'()]+$", "", t).strip()
    t = re.sub(r"\s+", " ", t).strip()
    if t and t[-1] not in ".?!":
        t += "."
    return t


def scan_weekly_review():
    items, seen = [], set()
    layer_counts = {"Press": 0, "Ministry / Circular": 0, "Official Statement": 0, "Geo-Strategic": 0, "Security": 0}
    bad = ["cricket", "psl", "ipl", "football", "nba", "bucks", "movie", "drama", "actor", "wedding", "festival", "scammer", "celebrity"]

    for src, layer, url in RELIABLE_FEEDS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36"})
            root = ET.fromstring(urllib.request.urlopen(req, timeout=9).read())
            for idx, it in enumerate(root.findall(".//item")[:10]):
                txt = clean_headline(it.findtext("title") or "")
                low = txt.lower()
                if len(txt) < 24 or any(b in low for b in bad):
                    continue
                if not any(any(k in low for k in d["kws"]) for d in WEEKLY_DOMAINS):
                    continue
                sig = re.sub(r"[^a-z0-9]", "", low)[:46]
                if sig in seen:
                    continue
                seen.add(sig)

                if layer == "Security":
                    dom = "security"
                elif layer == "Geo-Strategic":
                    dom = "geostrategic"
                else:
                    dom = max(WEEKLY_DOMAINS, key=lambda d: sum(1 for k in d["kws"] if k in low))["id"]

                sal = 1.0 + (2.0 if re.search(r"(\$|rs\.?|pkr|%|bn|billion|trillion|million)", low) else 0.0) + (1.0 if layer != "Press" else 0.0) - idx * 0.05
                items.append({
                    "id": f"w_{len(items)+1}",
                    "text": txt,
                    "source": src,
                    "layer": layer,
                    "domain": dom,
                    "date": (it.findtext("pubDate") or "")[:22] or datetime.now().strftime("%a, %d %b %Y"),
                    "link": (it.findtext("link") or "").strip(),
                    "salience": round(sal, 2),
                })
                layer_counts[layer] += 1
        except Exception:
            pass

    auto_review = {}
    for d in WEEKLY_DOMAINS:
        cand = sorted([x for x in items if x["domain"] == d["id"]], key=lambda x: x["salience"], reverse=True)
        auto_review[d["id"]] = [x["id"] for x in cand[:3]]

    return {
        "scanned_at": datetime.now().strftime("%b %d, %Y • %I:%M %p PKT"),
        "week_label": f"Week of {datetime.now().strftime('%B %d, %Y')}",
        "total_items": len(items),
        "layer_counts": layer_counts,
        "domains": [{"id": d["id"], "title": d["title"]} for d in WEEKLY_DOMAINS],
        "auto_review": auto_review,
        "items": items[:90],
    }


def run_all():
    cache_sprc_logo()
    # Build base 52-series catalog cleanly
    base_ud.build_catalog()
    with open(os.path.join(DATA_DIR, "fred_catalog.json"), "r", encoding="utf-8") as f:
        cat = json.load(f)

    old_to_slug = {s["old_cat"]: s["slug"] for s in SECTORS}
    old_to_name = {s["old_cat"]: s["name"] for s in SECTORS}

    enriched_series = []
    ticker_items = []
    for s in cat["series"]:
        last_p, last_v = s["data"][-1]
        s["sector_slug"] = old_to_slug.get(s["category"], "external-sector")
        s["sector_name"] = old_to_name.get(s["category"], s["category"])
        s["source_url"] = SOURCE_URLS.get(s["id"], "https://easydata.sbp.org.pk/")
        s["latest_formatted"] = format_with_unit(last_v, s["units"])
        s["latest_period"] = last_p
        s["summary"] = build_public_summary(s)
        enriched_series.append(s)

        if s.get("ticker"):
            short_n, fmt_val = short_ticker_text(s["title"], last_v, s["units"])
            ticker_items.append({
                "id": s["id"],
                "name": short_n,
                "formatted_value": fmt_val,
                "period": last_p,
            })

    # Clean Neutral Prototypes ONLY (User's own research papers completely removed!)
    prototype_opinions = [
        {
            "id": "proto-1",
            "kind": "Prototype",
            "date": "Sample Template",
            "author": "SPRC Editorial Desk",
            "tag": "Macroeconomic Commentary",
            "title": "[Prototype Layout #1] Sample Opinion Piece — Replace With Your Published Op-Ed",
            "summary": "This is a neutral layout placeholder demonstrating how SPRC opinions and guest essays will appear alongside linked official indicators.",
            "linked_series": ["PKREER", "PKSBPRES"],
            "body": [
                "This placeholder demonstrates the editorial reading layout for SPRC Opinions & Research. None of your internal or unpublished research papers are included here.",
                "Use the '+ Write / Post New Piece' button above to compose, preview, and store new opinion articles or policy notes directly in this section."
            ]
        },
        {
            "id": "proto-2",
            "kind": "Prototype",
            "date": "Sample Template",
            "author": "SPRC Research Fellow",
            "tag": "Trade & Finance",
            "title": "[Prototype Layout #2] Sample Policy Note — Replace With Your Upcoming Brief",
            "summary": "A clean second card prototype showing how policy notes link directly to verified datasets across any of the seven portal sectors.",
            "linked_series": ["PKGEXPORTS", "PKSMEFIN"],
            "body": [
                "This second placeholder shows how published notes can reference one or more official datasets so readers can click straight from an article into the underlying numbers.",
                "Delete or replace these prototypes once your team posts its first official pieces."
            ]
        }
    ]

    weekly = scan_weekly_review()

    portal_payload = {
        "updated_at": cat["updated_at"],
        "live_fx_rate": cat["live_fx_rate"],
        "sectors": SECTORS,
        "ticker_items": ticker_items,
        "crisis_periods": cat["crisis_periods"],
        "series": enriched_series,
        "release_calendar": cat["release_calendar"],
        "peer_benchmarks": cat.get("peer_benchmarks", {}),
        "opinions": prototype_opinions,
        "weekly_review": weekly,
    }

    with open(os.path.join(DATA_DIR, "portal_data.json"), "w", encoding="utf-8") as f:
        json.dump(portal_payload, f, indent=2, ensure_ascii=False)
    with open(os.path.join(DATA_DIR, "portal_data.js"), "w", encoding="utf-8") as f:
        f.write("window.SPRC_PORTAL_DATA = " + json.dumps(portal_payload, indent=2, ensure_ascii=False) + ";\n")

    print(f"Unified Portal Built: {len(enriched_series)} series across {len(SECTORS)} sectors | {len(ticker_items)} unit-labeled ticker items | Weekly Review: {weekly['total_items']} reliable items")


if __name__ == "__main__":
    run_all()
