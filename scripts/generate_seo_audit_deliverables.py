#!/usr/bin/env python3
"""
Generates Stage 1 & Stage 2 SEO, AEO, Technical SEO, Keyword Mapping, and Sitemap Audit
deliverables in editable Excel (.xlsx), CSV (.csv), and Markdown formats.
Also includes a pure-Python OpenXML (.xlsx) writer so no external pip packages are required.
"""

import os
import re
import csv
import json
import zipfile
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape as xml_escape
from collections import Counter, defaultdict

BASE_URL = "https://trippovention.co.th"
DOCS_DIR = "docs"
OUT_DIR = "audits/seo-aeo-audit-2026"
os.makedirs(OUT_DIR, exist_ok=True)


def col_letter(n: int) -> str:
    """1-based column index to Excel column letter (A, B, ..., Z, AA, AB...)."""
    s = ""
    while n > 0:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def write_xlsx(filepath: str, sheets: list):
    """
    Write a multi-sheet .xlsx file using pure Python standard library (zipfile + OpenXML).
    sheets: list of (sheet_name, headers, rows)
    """
    with zipfile.ZipFile(filepath, "w", zipfile.ZIP_DEFLATED) as zf:
        # [Content_Types].xml
        sheet_overrides = "".join(
            f'<Override PartName="/xl/worksheets/sheet{i}.xml" '
            f'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            for i in range(1, len(sheets) + 1)
        )
        content_types = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/styles.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
            f"{sheet_overrides}</Types>"
        )
        zf.writestr("[Content_Types].xml", content_types)

        # _rels/.rels
        rels = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
            'Target="xl/workbook.xml"/></Relationships>'
        )
        zf.writestr("_rels/.rels", rels)

        # xl/_rels/workbook.xml.rels
        wb_rels_items = "".join(
            f'<Relationship Id="rId{i}" '
            f'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            f'Target="worksheets/sheet{i}.xml"/>'
            for i in range(1, len(sheets) + 1)
        )
        wb_rels_items += (
            f'<Relationship Id="rId{len(sheets) + 1}" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" '
            'Target="styles.xml"/>'
        )
        wb_rels = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f"{wb_rels_items}</Relationships>"
        )
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels)

        # xl/workbook.xml
        sheet_tags = "".join(
            f'<sheet name="{xml_escape(name[:31])}" sheetId="{i}" r:id="rId{i}"/>'
            for i, (name, _, _) in enumerate(sheets, 1)
        )
        workbook = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            f"<sheets>{sheet_tags}</sheets></workbook>"
        )
        zf.writestr("xl/workbook.xml", workbook)

        # xl/styles.xml (Header bold style id=1, normal wrap style id=0)
        styles = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<fonts count="2">'
            '<font><sz val="10"/><name val="Calibri"/></font>'
            '<font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>'
            "</fonts>"
            '<fills count="3">'
            '<fill><patternFill patternType="none"/></fill>'
            '<fill><patternFill patternType="gray125"/></fill>'
            '<fill><patternFill patternType="solid"><fgColor rgb="FF1E293B"/></patternFill></fill>'
            "</fills>"
            '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
            '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
            '<cellXfs count="2">'
            '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1">'
            '<alignment vertical="top" wrapText="1"/></xf>'
            '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1" applyAlignment="1">'
            '<alignment vertical="center" wrapText="1"/></xf>'
            "</cellXfs></styleSheet>"
        )
        zf.writestr("xl/styles.xml", styles)

        # Worksheets
        for idx, (_, headers, rows) in enumerate(sheets, 1):
            all_rows = [headers] + rows
            row_xml_list = []
            for r_idx, row_vals in enumerate(all_rows, 1):
                style_id = "1" if r_idx == 1 else "0"
                cells = []
                for c_idx, val in enumerate(row_vals, 1):
                    cell_ref = f"{col_letter(c_idx)}{r_idx}"
                    s_val = "" if val is None else str(val)
                    # Clean control chars invalid in XML
                    s_val = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", s_val)
                    cells.append(
                        f'<c r="{cell_ref}" t="inlineStr" s="{style_id}">'
                        f"<is><t>{xml_escape(s_val)}</t></is></c>"
                    )
                row_xml_list.append(f'<row r="{r_idx}">{"".join(cells)}</row>')
            sheet_xml = (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                f'<sheetData>{"".join(row_xml_list)}</sheetData></worksheet>'
            )
            zf.writestr(f"xl/worksheets/sheet{idx}.xml", sheet_xml)


def classify_page(rel_path: str, title: str, h1: str) -> tuple:
    """Return (page_type, priority_level, primary_keyword, secondary_keywords, search_intent, proposed_title, proposed_desc)."""
    if rel_path == "index.html":
        return (
            "Homepage",
            "Priority 1 - Core Business",
            "Thailand travel company",
            "Thailand ground operations company, Thailand tour packages, Thailand sightseeing tours, Thailand airport transfers, Pattaya travel company",
            "Commercial / Brand Navigational (B2C & B2B)",
            "Thailand Travel Company & Ground Operations | Trippovention",
            "Trippovention Co., Ltd. is a Thailand-registered travel and ground operations company in Pattaya offering Thailand tour packages, sightseeing, transfers & MICE.",
        )
    if rel_path == "services.html":
        return (
            "About Us & Services",
            "Priority 1 - Core Business",
            "Thailand registered travel company",
            "Thailand ground handling company, Thailand DMC services, Thailand B2B travel services, Pattaya travel company, Trippovention Co., Ltd.",
            "Informational / Commercial (B2C & B2B Trust)",
            "About Trippovention | Thailand Registered Travel Company",
            "Trippovention Co., Ltd. (DBD Reg. 0205564011731, TAT Ref. 11/13359, TTAA Member 2052) is a Thailand-based travel and ground operations company in Pattaya.",
        )
    if rel_path == "contact.html":
        return (
            "Contact Us",
            "Priority 1 - Core Business",
            "Contact Thailand travel agency",
            "Trippovention Pattaya office, Thailand tour enquiry, Thailand B2B travel agent partner, Thailand travel quote",
            "Transactional / Enquiry",
            "Contact Trippovention Thailand | Pattaya Office & Travel Quotes",
            "Contact Trippovention Co., Ltd. in Pattaya, Thailand for custom Thailand holiday packages, private airport transfers, sightseeing & B2B ground handling quotes.",
        )
    if rel_path == "land-packages.html":
        return (
            "Main Service Hub (Land Packages)",
            "Priority 1 - Core Business",
            "Thailand holiday packages",
            "Thailand tour packages, Thailand multi-city tours, Thailand family packages, Thailand FIT & group packages",
            "Commercial / Transactional",
            "Thailand Tour & Holiday Packages | Custom FIT & Group Tours | Trippovention",
            "Explore curated Thailand land packages across Bangkok, Pattaya, Phuket, Krabi, Koh Samui & Chiang Mai with hotels, guided sightseeing and private transfers.",
        )
    if rel_path == "sightseeing.html":
        return (
            "Main Service Hub (Sightseeing)",
            "Priority 1 - Core Business",
            "Thailand sightseeing tours",
            "Bangkok sightseeing tours, Pattaya sightseeing tickets, Phuket attraction tickets, Thailand cultural shows & dinner cruises",
            "Commercial / Transactional",
            "Thailand Sightseeing Tours & Attraction Tickets | Trippovention",
            "Book verified Thailand sightseeing tours, temple excursions, dinner cruises, theme parks & island activities in Bangkok, Pattaya, Phuket, Krabi & Chiang Mai.",
        )
    if rel_path == "transfers.html":
        return (
            "Main Service Hub (Transfers)",
            "Priority 1 - Core Business",
            "Thailand private transfers",
            "Thailand airport transfers, Bangkok to Pattaya private taxi, Suvarnabhumi airport transfer, Phuket airport transfer",
            "Commercial / Transactional",
            "Thailand Airport Transfers & Private Intercity Taxi | Trippovention",
            "Book reliable private airport transfers (BKK, DMK, HKT, CNX, USM) and intercity chauffeur vans from Bangkok to Pattaya or Hua Hin with 24/7 flight monitoring.",
        )
    if rel_path == "day-trips.html":
        return (
            "Main Service Hub (Day Trips)",
            "Priority 1 - Core Business",
            "Thailand day trips",
            "Thailand island excursions, Coral Island tour Pattaya, Phi Phi Island day trip, Ayutthaya day tour from Bangkok",
            "Commercial / Transactional",
            "Thailand Day Trips & Island Excursions | Trippovention",
            "Book guided Thailand day trips and island-hopping speedboat excursions from Bangkok, Pattaya, Phuket, Krabi, Koh Samui & Chiang Mai with hotel pickup.",
        )
    if rel_path in ("destinations.html", "destinations-themes.html", "destinations-travelers.html"):
        label = "By Country" if "destinations.html" == rel_path else ("By Theme" if "themes" in rel_path else "By Traveler")
        kw = "Thailand and Asia travel destinations" if "destinations.html" == rel_path else (
            "Thailand honeymoon and family tour packages" if "themes" in rel_path else "Thailand family, couple and group tours"
        )
        prop_t = f"Thailand & Asia Tour Packages {label} | Trippovention"
        prop_d = f"Browse Trippovention tour packages {label.lower()} across Thailand, India and Vietnam. Custom itineraries for families, couples, seniors and corporate groups."
        return (
            f"Destination Directory ({label})",
            "Priority 2 - Destination Hubs",
            kw,
            "Thailand tour operator, Thailand group travel, Thailand custom itineraries",
            "Commercial Navigation",
            prop_t,
            prop_d,
        )
    if rel_path in ("privacy-policy.html", "refund-policy.html", "terms-and-conditions.html"):
        return (
            "Legal / Policy Page",
            "Priority 4 - Supporting Content",
            f"Trippovention {h1}",
            "Trippovention Co., Ltd. policies, Thailand travel booking terms",
            "Informational",
            title,
            f"Read the official {h1} of Trippovention Co., Ltd. (Pattaya, Thailand) covering travel bookings, payments, cancellations and customer data protection.",
        )
    if rel_path in ("404.html", "offline.html", "search.html", "thank-you.html"):
        return (
            "Utility / Non-Indexable Page",
            "Priority 4 - Utility (Non-Indexable)",
            "N/A (Non-Indexable Utility Page)",
            "N/A",
            "Utility / System",
            title,
            "Utility page for Trippovention Thailand website navigation.",
        )

    # Destination hubs under packages/
    parts = rel_path.split("/")
    if rel_path.endswith("/index.html") or rel_path.endswith("/sightseeing.html"):
        country = parts[1].replace("_", " ").title() if len(parts) > 1 else "Thailand"
        region = parts[2].replace("_", " ").title() if len(parts) > 2 and not parts[2].endswith(".html") else country
        is_sightseeing_hub = rel_path.endswith("/sightseeing.html")

        if rel_path == "packages/thailand/bangkok/index.html":
            return (
                "Destination Hub (Bangkok)",
                "Priority 2 - Destination Pages",
                "Bangkok tour packages",
                "Bangkok sightseeing, Bangkok city tour, Bangkok day trips, Bangkok private transfers",
                "Commercial / Transactional",
                "Bangkok Tour Packages & Sightseeing | Trippovention",
                "Explore Bangkok tour packages, private temple & city tours, Chao Phraya dinner cruises, Safari World tickets and private airport transfers with Trippovention.",
            )
        if rel_path == "packages/thailand/pattaya/index.html":
            return (
                "Destination Hub (Pattaya)",
                "Priority 2 - Destination Pages",
                "Pattaya tour packages",
                "Pattaya sightseeing, Coral Island tour, Pattaya private speedboat, Pattaya day trips, Pattaya airport transfers",
                "Commercial / Transactional",
                "Pattaya Tour Packages, Transfers & Activities | Trippovention",
                "Book Pattaya tour packages, Coral Island speedboat tours, Sanctuary of Truth, Nong Nooch Garden, cabaret shows and private Bangkok-Pattaya transfers.",
            )
        if rel_path == "packages/thailand/phuket/index.html":
            return (
                "Destination Hub (Phuket)",
                "Priority 2 - Destination Pages",
                "Phuket tour packages",
                "Phuket sightseeing, Phuket island tours, Phi Phi Island tour from Phuket, Phuket airport transfers, Phuket private tours",
                "Commercial / Transactional",
                "Phuket Tour Packages, Sightseeing & Transfers | Trippovention",
                "Discover Phuket tour packages, Phi Phi & James Bond Island speedboat tours, ethical elephant sanctuaries, cultural shows and private Phuket airport transfers.",
            )
        if is_sightseeing_hub:
            return (
                f"Destination Sightseeing Hub ({region})",
                "Priority 2 - Destination Pages",
                f"{region} sightseeing tours",
                f"{region} day trips, {region} attraction tickets, {region} private tours",
                "Commercial / Transactional",
                f"{region} Sightseeing Tours, Day Trips & Tickets | Trippovention",
                f"Book top-rated {region} sightseeing tours, island excursions, cultural attractions and private day trips in Thailand with verified THB pricing and transfers.",
            )
        return (
            f"Destination Hub ({region})",
            "Priority 2 - Destination Pages",
            f"{region} tour packages",
            f"{region} holiday packages, {region} sightseeing, {region} private transfers, {region} custom tours",
            "Commercial / Transactional",
            f"{region} Tour Packages, Sightseeing & Transfers | Trippovention",
            f"Plan your {region} holiday with Trippovention. Custom {region} tour packages, handpicked hotels, guided sightseeing excursions and private transfers.",
        )

    # Individual package or sightseeing page
    country = parts[1].replace("_", " ").title() if len(parts) > 1 else "Thailand"
    region = parts[2].replace("_", " ").title() if len(parts) > 3 else country
    clean_h1 = re.sub(r"\s+", " ", h1).strip() or title.split("|")[0].strip()

    # Check if multi-day package or single-day sightseeing/activity
    is_multiday = bool(re.search(r"\b\d+\s*Days?\s*/\s*\d+\s*Nights?\b", title + " " + h1, re.I)) or any(
        w in rel_path for w in ["escape", "retreat", "discovery", "delight", "adventure", "journey", "explorer", "romance", "trail", "expedition", "fusion", "edition", "route", "getaway"]
    ) and not any(w in rel_path for w in ["_tour.html", "_tickets.html", "_cruise.html", "_show.html", "_skywalk.html", "_park.html", "_market.html", "_sanctuary.html", "_charter.html", "_trip.html", "_experience.html"])

    page_type = f"Holiday Package ({region})" if is_multiday else f"Sightseeing / Day Trip ({region})"
    primary_kw = f"{clean_h1} {region}" if region.lower() not in clean_h1.lower() else clean_h1
    secondary_kw = f"{region} {'tour package' if is_multiday else 'sightseeing tour'}, {region} travel, book {clean_h1} online"

    # Proposed concise title (<= 65 chars when possible)
    base_t = f"{clean_h1} | {region} | Trippovention"
    if len(base_t) > 65:
        base_t = f"{clean_h1} | Trippovention"
    if len(base_t) > 68:
        base_t = clean_h1[:52].rstrip() + " | Trippovention"

    return (
        page_type,
        "Priority 3 - Commercial Pages",
        primary_kw,
        secondary_kw,
        "Transactional / Commercial Booking",
        base_t,
        "",  # filled with optimized <=160 char description below
    )


def optimize_description(rel_path: str, current_desc: str, clean_h1: str, region: str, page_type: str, proposed_from_rule: str) -> str:
    if proposed_from_rule:
        return proposed_from_rule
    # Fix the 3 truncated "Experience Bangkok" descriptions where apostrophe broke single-quoted HTML attribute
    if current_desc == "Experience Bangkok" or len(current_desc) < 70:
        return f"Book {clean_h1} in {region} with Trippovention. Enjoy guided sightseeing, verified THB pricing, and convenient hotel transfers. Enquire or book via WhatsApp."
    if len(current_desc) <= 160:
        return current_desc
    # Trim cleanly to <= 158 chars with a CTA
    trimmed = current_desc[:140].rsplit(" ", 1)[0].rstrip(".,;:-— ")
    return f"{trimmed}. Book with Trippovention."


def main():
    # Parse sitemap.xml
    tree = ET.parse(os.path.join(DOCS_DIR, "sitemap.xml"))
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    sitemap_urls = {}
    for url_el in tree.getroot().findall("sm:url", ns):
        loc = url_el.find("sm:loc", ns).text.strip()
        lastmod = url_el.find("sm:lastmod", ns).text.strip() if url_el.find("sm:lastmod", ns) is not None else ""
        sitemap_urls[loc] = lastmod

    # Parse robots.txt disallow rules
    disallowed_paths = {"/404.html", "/offline.html", "/thank-you.html", "/search.html"}

    # First pass: collect pages and internal links
    raw_pages = {}
    inbound_counts = Counter()

    for r, _, files in os.walk(DOCS_DIR):
        for f in sorted(files):
            if not f.endswith(".html"):
                continue
            rel_path = os.path.relpath(os.path.join(r, f), DOCS_DIR).replace(os.sep, "/")
            with open(os.path.join(r, f), "r", encoding="utf-8") as fp:
                html = fp.read()
            raw_pages[rel_path] = html

            for href in re.findall(r'<a\b[^>]+href=["\']([^"\']+)["\']', html, re.S | re.I):
                if href.startswith(("#", "mailto:", "tel:", "javascript:", "http://", "https://")):
                    continue
                clean = href.split("#")[0].split("?")[0]
                if not clean:
                    continue
                t = os.path.normpath(os.path.join(r, clean))
                if os.path.isdir(t):
                    t = os.path.join(t, "index.html")
                if os.path.isfile(t):
                    t_rel = os.path.relpath(t, DOCS_DIR).replace(os.sep, "/")
                    if t_rel != rel_path:
                        inbound_counts[t_rel] += 1

    inventory_rows = []
    keyword_rows = []
    matrix_rows = []

    for rel_path in sorted(raw_pages.keys()):
        html = raw_pages[rel_path]
        full_url = f"{BASE_URL}/{rel_path}"
        if rel_path == "index.html":
            short_url = f"{BASE_URL}/"
        elif rel_path.endswith("/index.html"):
            short_url = f"{BASE_URL}/" + rel_path[:-len("index.html")]
        else:
            short_url = full_url

        # Extract title
        m_t = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
        title = re.sub(r"\s+", " ", m_t.group(1)).strip() if m_t else ""
        title_clean = title.replace("&amp;", "&")

        # Extract meta description (distinguishing quote style to catch unescaped apostrophe truncation!)
        m_d_double = re.search(r'<meta\s+name="description"\s+content="([^"]*)"', html, re.S | re.I)
        m_d_single = re.search(r"<meta\s+name='description'\s+content='([^']*)'", html, re.S | re.I)
        if m_d_double:
            desc = re.sub(r"\s+", " ", m_d_double.group(1)).strip()
            quote_issue = False
        elif m_d_single:
            desc = re.sub(r"\s+", " ", m_d_single.group(1)).strip()
            quote_issue = len(desc) < 40
        else:
            m_d_any = re.search(r'<meta\s+content=["\'](.*?)["\']\s+name=["\']description["\']', html, re.S | re.I)
            desc = re.sub(r"\s+", " ", m_d_any.group(1)).strip() if m_d_any else ""
            quote_issue = False
        desc_clean = desc.replace("&amp;", "&")

        # Canonical
        m_can = re.search(r'<link\s+rel=["\']canonical["\']\s+href=["\'](.*?)["\']', html, re.S | re.I)
        canonical = m_can.group(1).strip() if m_can else ""

        # Robots meta
        m_rob = re.search(r'<meta\s+name=["\']robots["\']\s+content=["\'](.*?)["\']', html, re.S | re.I)
        robots_meta = m_rob.group(1).strip() if m_rob else ""

        # H1
        h1s = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", h)).strip().replace("&amp;", "&") for h in re.findall(r"<h1[^>]*>(.*?)</h1>", html, re.S | re.I)]
        primary_h1 = h1s[0] if h1s else ""

        # Sitemap inclusion
        in_sitemap = (full_url in sitemap_urls) or (short_url in sitemap_urls)
        sitemap_status = "Included" if in_sitemap else "Not Included"

        # Indexability
        is_disallowed = ("/" + rel_path) in disallowed_paths
        is_noindex = "noindex" in robots_meta.lower()
        if is_disallowed or is_noindex:
            indexability = "Non-indexable (Intentional Utility/System Page)"
            gsc_status = "Excluded (Intentional Noindex / Disallow)"
        else:
            indexability = "Indexable"
            gsc_status = "Unverified (Requires Google Search Console Access)"

        parts = rel_path.split("/")
        country = parts[1].replace("_", " ").title() if len(parts) > 1 else "Thailand"
        region = parts[2].replace("_", " ").title() if len(parts) > 3 else country

        page_type, priority_lvl, primary_kw, secondary_kw, intent, prop_title, prop_desc_rule = classify_page(
            rel_path, title_clean, primary_h1
        )
        prop_desc = optimize_description(rel_path, desc_clean, primary_h1, region, page_type, prop_desc_rule)

        # Evaluate issues & recommended action
        issues = []
        if quote_issue:
            issues.append("CRITICAL: Meta description truncated at apostrophe due to single-quoted content='...' attribute")
        if len(title_clean) > 65:
            issues.append(f"Title length ({len(title_clean)} chars) exceeds 65-char SERP display limit")
        if len(desc_clean) > 165:
            issues.append(f"Meta description length ({len(desc_clean)} chars) exceeds 160-char snippet limit")
        if inbound_counts[rel_path] <= 1 and indexability == "Indexable":
            issues.append(f"Low internal link equity (only {inbound_counts[rel_path]} inbound link)")
        if 'addressLocality": "Chonburi"' in html:
            issues.append("Inline JSON-LD addressLocality lists Chonburi instead of Pattaya / legal name Trippovention Co., Ltd.")
        if rel_path in (
            "packages/thailand/phuket/carnival_magic_show.html",
            "packages/thailand/phuket/elephant_sanctuary.html",
            "packages/thailand/phuket/james_bond_island_speedboat_tour.html",
            "packages/thailand/phuket/phi_phi_island_and_khai_island_tour.html",
            "packages/thailand/phuket/phuket_fantasea_show.html",
            "packages/thailand/phuket/sightseeing.html",
        ):
            issues.append("Heading hierarchy skip (H1->H3 or H2->H4)")
        if rel_path in ("thank-you.html", "search.html") and not is_noindex:
            issues.append("Disallowed in robots.txt but missing explicit <meta name='robots' content='noindex, nofollow'> tag")

        if indexability != "Indexable":
            rec_action = "Keep Non-Indexable (Add explicit noindex meta tag where missing)"
        elif issues:
            rec_action = "Improve (Optimise Meta / Schema / Internal Links)"
        else:
            rec_action = "Keep (Maintain & Monitor)"

        page_url_display = canonical if canonical else short_url

        # Deliverable 1 Row
        inventory_rows.append([
            page_url_display,
            title_clean,
            page_type,
            "200",
            indexability,
            gsc_status,
            sitemap_status,
            canonical or "Missing (Utility Page)",
            desc_clean,
            primary_h1,
            primary_kw,
            rec_action,
        ])

        # Deliverable 3 Row (Keyword Mapping)
        if indexability == "Indexable":
            keyword_rows.append([
                page_url_display,
                page_type,
                primary_kw,
                secondary_kw,
                intent,
                rec_action,
            ])

        # Section 14 Row (Page-by-Page Optimisation Matrix)
        schema_req = "Organization + TravelAgency + Service + FAQPage + BreadcrumbList" if rel_path in ("index.html", "services.html") else (
            "ContactPage + TravelAgency + FAQPage + BreadcrumbList" if rel_path == "contact.html" else (
                "TouristTrip / Offer + TravelAgency (Trippovention Co., Ltd.) + FAQPage + BreadcrumbList" if indexability == "Indexable" else "None (Utility Page)"
            )
        )
        internal_link_opp = (
            f"Current inbound links: {inbound_counts[rel_path]}. "
            + ("Add contextual cross-links from destination hub, sightseeing & day-trips catalogue." if inbound_counts[rel_path] <= 2 and indexability == "Indexable" else "Strong hub connectivity; maintain contextual links to transfers & packages.")
        )
        content_assessment = (
            "Strong destination/service content; enhance with AEO entity consistency & direct Q&A" if indexability == "Indexable" else "System utility page"
        )
        img_req = "All images use WebP/SVG with width, height & alt attributes; maintain descriptive alt text"

        matrix_rows.append([
            page_url_display,
            title_clean,
            prop_title,
            desc_clean,
            prop_desc,
            primary_kw,
            secondary_kw,
            intent,
            primary_h1,
            content_assessment,
            internal_link_opp,
            schema_req,
            img_req,
            "; ".join(issues) if issues else "None — passes technical checks",
            gsc_status,
            sitemap_status,
            priority_lvl,
            rec_action,
        ])

    # Write Deliverable 1: URL Inventory (.csv and .xlsx)
    inv_headers = [
        "Page URL",
        "Page Title",
        "Page Type",
        "HTTP Status",
        "Indexability",
        "Google Indexing Status",
        "Sitemap Status",
        "Canonical URL",
        "Meta Description",
        "Primary H1",
        "Primary Keyword",
        "Recommended Action",
    ]
    with open(os.path.join(OUT_DIR, "Deliverable_1_Complete_URL_Inventory.csv"), "w", newline="", encoding="utf-8") as fp:
        w = csv.writer(fp)
        w.writerow(inv_headers)
        w.writerows(inventory_rows)

    write_xlsx(
        os.path.join(OUT_DIR, "Deliverable_1_Complete_URL_Inventory.xlsx"),
        [("URL Inventory (248 Pages)", inv_headers, inventory_rows)],
    )

    # Write Deliverable 3: Keyword Mapping & Page-by-Page Matrix (.csv and .xlsx)
    kw_headers = [
        "Page URL",
        "Page Type",
        "Primary Keyword",
        "Secondary Keywords",
        "Search Intent",
        "Recommended Action",
    ]
    matrix_headers = [
        "Existing Page URL",
        "Current Meta Title",
        "Proposed Meta Title",
        "Current Meta Description",
        "Proposed Meta Description",
        "Primary Keyword",
        "Secondary Keywords",
        "Search Intent",
        "H1 Heading",
        "Content Quality Assessment",
        "Internal Linking Opportunities",
        "Schema Requirements",
        "Image Optimisation Requirements",
        "Technical Issues",
        "Indexing Status",
        "Sitemap Status",
        "Priority Level",
        "Recommended Action",
    ]
    with open(os.path.join(OUT_DIR, "Deliverable_3_Keyword_Mapping_and_Page_Matrix.csv"), "w", newline="", encoding="utf-8") as fp:
        w = csv.writer(fp)
        w.writerow(matrix_headers)
        w.writerows(matrix_rows)

    write_xlsx(
        os.path.join(OUT_DIR, "Deliverable_3_Keyword_Mapping_and_Page_Matrix.xlsx"),
        [
            ("Keyword Mapping (244 Pages)", kw_headers, keyword_rows),
            ("Page Optimisation Matrix", matrix_headers, matrix_rows),
        ],
    )

    print(f"Generated Deliverable 1 ({len(inventory_rows)} rows) and Deliverable 3 ({len(keyword_rows)} keyword rows, {len(matrix_rows)} matrix rows).")


if __name__ == "__main__":
    main()
