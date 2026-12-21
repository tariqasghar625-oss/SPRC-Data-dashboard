# -*- coding: utf-8 -*-
"""
intelligence_scanner.py
SPRC Multi-Source Policy, Ministry Circulars, Official Statements & Global Intelligence Engine
----------------------------------------------------------------------------------------------
Scans 10 live sources across 4 distinct layers:
  1. Pakistani Business & Financial Press (Dawn, Express Tribune, Profit/Pakistan Today, Business Recorder)
  2. Official Ministries, Regulators & Circulars (SBP Circulars/Press, FBR SROs, Ministry of Finance,
     Ministry of Commerce, SECP, PBS, PID official announcements)
  3. Government Officials & X/Twitter Watch (SBP Governor Jameel Ahmad, Finance Minister Muhammad Aurangzeb,
     @FinDivPak, @StateBank_Pak, Planning Ministry, PM Office economic statements)
  4. Global Developments Affecting Pakistan (Brent Crude Oil, US Federal Reserve, IMF Emerging Markets,
     Global Food / Palm Oil / Wheat, Red Sea / Middle East / GCC Remittance corridors)

Each item is automatically classified by:
  - Intelligence Layer (Press / Ministry Circular / Official Statement / Global Shock)
  - Topic Cluster (FX & Reserves, Tax/Tariffs & Circulars, Banking & Credit, Food & Social Health, Speculation & New Services, Global Spillover)
  - Pakistan Transmission Channel (for Global items: Import Bill, Eurobond/Rates, Food Inflation, IMF/Rollovers, Remittances)
"""

import os
import json
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

FEEDS = [
    # Layer 1: Pakistani Business & Financial Press
    ("Dawn Business", "Press", "https://www.dawn.com/feeds/business"),
    ("Express Tribune Business", "Press", "https://tribune.com.pk/feed/business"),
    ("Profit (Pakistan Today)", "Press", "https://profit.pakistantoday.com.pk/feed/"),
    ("Business Recorder", "Press", "https://news.google.com/rss/search?q=site:brecorder.com+Pakistan+economy+OR+SBP+OR+FBR&hl=en-PK&gl=PK&ceid=PK:en"),

    # Layer 2: Government Ministries, Regulators & Circulars
    ("SBP Announcements & Policy", "Ministry / Circular", "https://news.google.com/rss/search?q=State+Bank+Pakistan+reserves+OR+policy+OR+circular&hl=en-PK&gl=PK&ceid=PK:en"),
    ("FBR, MoF & Commerce SROs", "Ministry / Circular", "https://news.google.com/rss/search?q=FBR+OR+%22Ministry+of+Finance%22+OR+%22Ministry+of+Commerce%22+Pakistan&hl=en-PK&gl=PK&ceid=PK:en"),

    # Layer 3: Officials & X/Twitter Statements Watch
    ("Govt Officials & Policy Watch", "Official Statement", "https://news.google.com/rss/search?q=%22Muhammad+Aurangzeb%22+OR+%22Jameel+Ahmad%22+OR+%22Ahsan+Iqbal%22+Pakistan&hl=en-PK&gl=PK&ceid=PK:en"),
    ("IMF & Multilateral Pakistan", "Official Statement", "https://news.google.com/rss/search?q=IMF+OR+%22World+Bank%22+Pakistan+economy+review&hl=en-PK&gl=PK&ceid=PK:en"),

    # Layer 4: Global Developments Affecting Pakistan
    ("Global Oil & Energy", "Global Shock", "https://news.google.com/rss/search?q=(%22Brent+crude%22+OR+%22oil+prices%22+OR+LNG+OR+OPEC)+global+markets&hl=en-US&gl=US&ceid=US:en"),
    ("US Fed, IMF & EM Debt", "Global Shock", "https://news.google.com/rss/search?q=(%22Federal+Reserve%22+interest+rate+OR+%22IMF%22+emerging+markets+debt+OR+Eurobond)&hl=en-US&gl=US&ceid=US:en"),
    ("Global Food, Shipping & GCC", "Global Shock", "https://news.google.com/rss/search?q=(%22palm+oil%22+price+OR+%22global+wheat%22+OR+%22Red+Sea%22+shipping+OR+Saudi+economy+remittances)&hl=en-US&gl=US&ceid=US:en"),
]

TOPIC_KEYWORDS = {
    "FX & Reserves": ["dollar", "rupee", "pkr", "nostro", "reer", "remittance", "trade deficit", "reserves", "exchange rate", "forex", "imf", "rollover"],
    "Circulars, Tax & Tariffs": ["circular", "sro", "fbr", "customs", "tariff", "super tax", "ministry", "secp", "notification", "budget", "fiscal", "duty"],
    "Banking & Credit": ["bank", "sbp", "policy rate", "kibor", "omo", "sme", "export finance", "efs", "loan", "credit", "deposit", "eurobond", "sukuk"],
    "Food & Social Health": ["atta", "wheat", "flour", "sugar", "palm oil", "food", "inflation", "cpi", "spi", "poverty", "electricity", "tariff", "bisp", "health"],
    "Speculation & New Services": ["psx", "kse", "stock", "freelance", "it export", "gambling", "betting", "crypto", "wallet", "reit", "digital", "app"],
    "Global Spillover": ["brent", "crude", "opec", "federal reserve", "fed ", "us rate", "red sea", "shipping", "saudi", "china", "global", "lng"],
}


def detect_transmission(title_low, layer):
    if layer != "Global Shock":
        return None
    if any(k in title_low for k in ["oil", "brent", "crude", "opec", "lng", "energy"]):
        return "Pakistan Channel: Oil/LNG Import Bill & Circular Debt"
    if any(k in title_low for k in ["fed", "federal reserve", "interest rate", "dollar", "treasury", "eurobond", "imf"]):
        return "Pakistan Channel: External Debt Servicing & Eurobond Spreads"
    if any(k in title_low for k in ["palm", "wheat", "food", "grain", "sugar"]):
        return "Pakistan Channel: $8.1B Food Import Bill & Domestic Atta/Edible Oil"
    if any(k in title_low for k in ["shipping", "red sea", "freight", "trade"]):
        return "Pakistan Channel: Export Freight Costs & Supply-Chain Delays"
    if any(k in title_low for k in ["saudi", "uae", "gcc", "gulf", "remittance"]):
        return "Pakistan Channel: $41B Remittance Corridor & Bilateral Rollovers"
    return "Pakistan Channel: Global Risk Appetite & Capital Flows"


def scan_all_intelligence():
    items = []
    seen_titles = set()
    layer_counts = {"Press": 0, "Ministry / Circular": 0, "Official Statement": 0, "Global Shock": 0}
    topic_counts = {k: 0 for k in TOPIC_KEYWORDS}
    feed_status = []

    for src_name, layer, url in FEEDS:
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36"
            })
            with urllib.request.urlopen(req, timeout=9) as resp:
                raw = resp.read()
            root = ET.fromstring(raw)
            rss_items = root.findall(".//item")[:10]
            added = 0
            for it in rss_items:
                title = (it.findtext("title") or "").strip()
                link = (it.findtext("link") or "").strip()
                pub = (it.findtext("pubDate") or "").strip()
                key = title.lower()[:65]
                if not title or key in seen_titles:
                    continue
                seen_titles.add(key)

                low = title.lower()
                matched_topics = [t for t, kws in TOPIC_KEYWORDS.items() if any(kw in low for kw in kws)]
                if not matched_topics:
                    matched_topics = ["Global Spillover" if layer == "Global Shock" else "FX & Reserves"]
                for t in matched_topics:
                    topic_counts[t] += 1
                layer_counts[layer] += 1

                items.append({
                    "source": src_name,
                    "layer": layer,
                    "title": title,
                    "link": link,
                    "date": pub[:25] if pub else datetime.now().strftime("%a, %d %b %Y"),
                    "topics": matched_topics[:2],
                    "transmission": detect_transmission(low, layer),
                })
                added += 1
            feed_status.append({"source": src_name, "layer": layer, "count": added, "ok": True})
        except Exception as e:
            feed_status.append({"source": src_name, "layer": layer, "count": 0, "ok": False, "error": str(e)[:60]})

    result = {
        "scanned_at": datetime.now().strftime("%b %d, %Y • %I:%M %p PKT"),
        "total_items": len(items),
        "layer_counts": layer_counts,
        "topic_counts": topic_counts,
        "feed_status": feed_status,
        "items": items[:75],
    }

    with open(os.path.join(DATA_DIR, "intelligence_feed.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    with open(os.path.join(DATA_DIR, "intelligence_feed.js"), "w", encoding="utf-8") as f:
        f.write("window.SPRC_INTELLIGENCE = " + json.dumps(result, indent=2, ensure_ascii=False) + ";\n")

    print(f"Intelligence Scan Complete: {len(items)} live items across {sum(1 for s in feed_status if s['ok'])}/{len(FEEDS)} feeds")
    print("Layers:", layer_counts)
    print("Topics:", topic_counts)
    return result


if __name__ == "__main__":
    scan_all_intelligence()
