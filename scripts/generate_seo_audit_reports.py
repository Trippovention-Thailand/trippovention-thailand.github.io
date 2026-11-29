#!/usr/bin/env python3
"""
Generates Deliverable 2 (Complete SEO & AEO Audit Report) and Deliverable 4 (Sitemap Audit Report)
in editable Excel (.xlsx), CSV (.csv), Markdown (.md), and print-ready HTML/PDF formats.
"""

import os
import csv
import subprocess
from generate_seo_audit_deliverables import write_xlsx, OUT_DIR

AUDIT_FINDINGS = [
    [
        "ISS-01",
        "On-Page SEO",
        "Critical",
        "Truncated Meta Descriptions Due to Unescaped Apostrophe inside Single-Quoted Attribute (content='Experience Bangkok's...')",
        "3 Bangkok Sightseeing Pages: packages/thailand/bangkok/bangkok_temples_and_heritage_tour.html, calypso_cabaret_show_bangkok.html, safari_world_open_zoo_drive_tour.html",
        "Browsers and search engine crawlers parse the meta description as only 'Experience Bangkok' (18 chars), creating duplicate truncated meta descriptions across 3 commercial sightseeing pages.",
        "Convert the <meta name='description' content='...'> attribute wrapper to double quotes (content=\"...\") so the full 150-char description is preserved intact.",
        "Priority 1 (Immediate)",
        "Yes (HTML update)",
    ],
    [
        "ISS-02",
        "AEO & Structured Data",
        "High",
        "Inconsistent Organization / TravelAgency Entity Name & Locality Across Inline JSON-LD and AI Discovery Files",
        "14 Core HTML Pages (index.html, contact.html, land-packages.html, sightseeing.html, transfers.html, day-trips.html, destinations*.html, policy pages) + docs/llms.txt, docs/llms-full.txt, docs/auth.md",
        "AI Answer Engines (ChatGPT Search, Perplexity, Google AI Overviews, Gemini) rely on exact entity reconciliation. Inline JSON-LD on 14 core pages lists name as 'Trippovention' and addressLocality as 'Chonburi' without DBD (0205564011731), TAT (11/13359), or TTAA (2052) identifiers, while llms.txt / llms-full.txt also omit the official credentials.",
        "Standardize Organization/TravelAgency JSON-LD across all core pages and update llms.txt, llms-full.txt, and auth.md with legalName 'Trippovention Co., Ltd.', addressLocality 'Pattaya', DBD Registration No. 0205564011731, TAT Affiliation / Recognition Ref. 11/13359, and TTAA Membership No. 2052.",
        "Priority 1 (Immediate)",
        "Yes (JSON-LD & AI discovery file update)",
    ],
    [
        "ISS-03",
        "AEO & Content Quality",
        "High",
        "About Us Page (services.html) Missing Direct 10-Point AEO Q&A Coverage & B2B/B2C Service Distinction",
        "docs/services.html",
        "Section 6B requires the About Us page to directly answer 10 core entity questions (what Trippovention is, where it is based, Thailand registration, services provided, Thailand ground operations, destinations covered, FIT & group handling, corporate & MICE, contact channels, differentiators) for AI answer engines and B2B/B2C buyers.",
        "Enhance the FAQ & AEO section on docs/services.html (and its FAQPage JSON-LD) to answer the 10 key corporate & operational questions clearly and factually.",
        "Priority 1 (Immediate)",
        "Yes (Content & FAQPage JSON-LD update)",
    ],
    [
        "ISS-04",
        "Technical SEO & Indexing",
        "High",
        "Utility Pages (search.html, thank-you.html) Disallowed in robots.txt Without Explicit <meta name='robots' content='noindex, nofollow'>",
        "docs/search.html, docs/thank-you.html (also verify docs/404.html, docs/offline.html)",
        "When a page is blocked via Disallow in robots.txt, Googlebot cannot read the page but can still index the URL as 'Indexed, though blocked by robots.txt' if linked externally or discovered. Adding an explicit noindex meta tag ensures utility pages are never indexed.",
        "Add <meta name=\"robots\" content=\"noindex, nofollow\" /> to docs/search.html, docs/thank-you.html, docs/404.html, and docs/offline.html.",
        "Priority 1 (Immediate)",
        "Yes (HTML head update)",
    ],
    [
        "ISS-05",
        "On-Page SEO",
        "High",
        "Meta Titles Exceeding Optimal 60-65 Character SERP Display Limit on Core & Destination Hub Pages",
        "130 pages total (including index.html at 97 chars, destinations-themes.html at 86 chars, day-trips.html at 79 chars, land-packages.html at 78 chars, sightseeing.html at 74 chars)",
        "Overlong titles are truncated with ellipses in Google/Bing SERPs, reducing click-through rate (CTR) and diluting primary keyword prominence.",
        "Optimise meta titles on core business pages and primary destination hubs (Homepage, About Us, Contact Us, Bangkok, Pattaya, Phuket, Land Packages, Sightseeing, Transfers, Day Trips) to concise, high-intent titles (e.g., 'Thailand Travel Company & Ground Operations | Trippovention').",
        "Priority 1 & 2",
        "Yes (HTML head update)",
    ],
    [
        "ISS-06",
        "On-Page SEO",
        "Medium",
        "Meta Descriptions Exceeding 160-Character SERP Snippet Limit",
        "125 package and destination pages (ranging from 166 to 311 characters)",
        "Google truncates meta descriptions longer than ~155-160 characters in search snippets, cutting off calls-to-action and value propositions.",
        "Refine meta descriptions on core pages, destination hubs, and overlong package pages to concise 135-160 character summaries with clear CTAs.",
        "Priority 2 & 3",
        "Yes (HTML head update)",
    ],
    [
        "ISS-07",
        "On-Page SEO & Accessibility",
        "Medium",
        "Heading Hierarchy Skips (H1 -> H3 or H2 -> H4) on Phuket Sightseeing Pages",
        "6 Phuket pages (carnival_magic_show.html, elephant_sanctuary.html, james_bond_island_speedboat_tour.html, phi_phi_island_and_khai_island_tour.html, phuket_fantasea_show.html, phuket/sightseeing.html) + offline.html",
        "Skipping heading levels (H1 directly to H3 in quick-info cards, or H2 directly to H4) weakens semantic outline parsing for search engines, AI answer extractors, and screen readers.",
        "Maintain proper semantic heading hierarchy or ensure section H2 precedes H3 card headings.",
        "Priority 2",
        "Yes (HTML heading tag update)",
    ],
    [
        "ISS-08",
        "AEO & Question-Based Content",
        "Medium",
        "Destination Hub FAQs (Thailand, Bangkok, Pattaya, Phuket) Need Complete Question Coverage per AEO Strategy",
        "docs/index.html, docs/packages/thailand/index.html, docs/packages/thailand/bangkok/index.html, docs/packages/thailand/pattaya/index.html, docs/packages/thailand/phuket/index.html",
        "AI engines frequently surface direct answers for queries such as B2B ground handling for travel agents, private Bangkok city tours, private speedboats to Coral Island from Pattaya, and Phuket island tours/transfers.",
        "Ensure destination-specific FAQs and matching FAQPage JSON-LD on Thailand, Bangkok, Pattaya, and Phuket hub pages cover all targeted customer and travel-partner questions.",
        "Priority 2",
        "Yes (HTML & FAQPage JSON-LD update)",
    ],
    [
        "ISS-09",
        "Internal Linking",
        "Medium",
        "74 Nested Package & Sightseeing Pages Have Only 1 Inbound Internal Link",
        "74 package/sightseeing pages across Ayutthaya, Chiang Mai, Chiang Rai, Hua Hin, Koh Larn, Koh Mook, Koh Phangan, Koh Samet, Koh Chang, etc.",
        "Pages with only a single inbound link receive less crawl frequency and internal PageRank equity.",
        "Strengthen cross-linking between destination hubs, main service hubs (land-packages.html, sightseeing.html, day-trips.html, transfers.html), and regional destination directories.",
        "Priority 3",
        "Yes (Internal link enhancement)",
    ],
    [
        "ISS-10",
        "Sitemap & Indexing",
        "Medium",
        "XML Sitemap lastmod Dates & Image Sitemap Synchronisation with Credential / SEO Updates",
        "docs/sitemap.xml (244 URLs), docs/image-sitemap.xml (244 URLs), docs/robots.txt",
        "docs/sitemap.xml currently has static lastmod dates from Oct/Nov (225 URLs at 2026-10-28, 18 at 2026-11-02) and must reflect actual meaningful page updates while keeping all 244 canonical indexable URLs validated and excluding the 4 utility pages.",
        "Update docs/sitemap.xml and docs/image-sitemap.xml with accurate lastmod dates for modified pages, validate XML against Sitemap 0.9 schema, and verify robots.txt Sitemap directives.",
        "Priority 1 (Mandatory Deliverable)",
        "Yes (Sitemap & robots.txt update)",
    ],
]

SITEMAP_AUDIT_ROWS = [
    ["Previous Sitemap Location", "https://trippovention.co.th/sitemap.xml (and https://trippovention.co.th/image-sitemap.xml)"],
    ["Proposed / Final Sitemap Location", "https://trippovention.co.th/sitemap.xml (Single clean XML sitemap is optimal for 244 URLs, well below the 50,000 URL / 50MB sitemap index threshold) + https://trippovention.co.th/image-sitemap.xml"],
    ["Total HTML Files Discovered on Website", "248 HTML files in docs/"],
    ["Total Indexable Canonical Pages", "244 pages"],
    ["Total Non-Indexable Utility Pages Excluded", "4 pages: /404.html, /offline.html, /search.html, /thank-you.html (all intentionally excluded)"],
    ["Total URLs in Existing sitemap.xml", "244 URLs"],
    ["Duplicate URLs in Existing sitemap.xml", "0 duplicate URLs"],
    ["Broken (404) URLs in Existing sitemap.xml", "0 broken URLs (all 244 URLs resolve to HTTP 200 existing files)"],
    ["Non-Canonical URLs in Existing sitemap.xml", "0 non-canonical URLs (all 244 <loc> tags match each page's <link rel='canonical'> exactly)"],
    ["Important Indexable Pages Missing from sitemap.xml", "0 missing pages (all 244 indexable pages are included)"],
    ["Robots.txt Sitemap Reference Status", "Present: Sitemap: https://trippovention.co.th/sitemap.xml and Sitemap: https://trippovention.co.th/image-sitemap.xml"],
    ["Planned Sitemap Updates in Stage 3", "1. Update <lastmod> dates selectively for pages modified during Corporate Credentials & SEO/AEO implementation. 2. Re-validate XML syntax and namespace. 3. Synchronize image-sitemap.xml. 4. Verify robots.txt compatibility."],
]


def main():
    # Write Deliverable 2 CSV & XLSX
    d2_headers = [
        "Issue ID",
        "Category",
        "Severity",
        "Issue Description",
        "Affected URL / Page Group",
        "Why It Matters",
        "Recommended Correction",
        "Implementation Priority",
        "Developer Intervention Required",
    ]
    with open(os.path.join(OUT_DIR, "Deliverable_2_SEO_AEO_Audit_Report.csv"), "w", newline="", encoding="utf-8") as fp:
        w = csv.writer(fp)
        w.writerow(d2_headers)
        w.writerows(AUDIT_FINDINGS)

    exec_summary_rows = [
        ["1. Total URLs Discovered", "248 HTML pages (plus 57 image sitemap assets & 7 AI/discovery files)"],
        ["2. Total Indexable URLs", "244 canonical commercial, destination, package, sightseeing, transfer & policy pages"],
        ["3. Total URLs Confirmed Indexed by Google", "Unverified locally (Requires live Google Search Console property access; 0 accidental indexing blocks found on the 244 indexable pages)"],
        ["4. Total URLs Not Indexed (Intentional)", "4 utility/system pages (/404.html, /offline.html, /search.html, /thank-you.html)"],
        ["5. Total URLs with Unknown Indexing Status", "244 indexable URLs marked 'Unverified (Requires GSC Access)' per Section 3 rules"],
        ["6. Total Broken URLs (Internal Links / Images / Sitemap)", "0 broken internal links, 0 broken images, 0 broken sitemap URLs"],
        ["7. Total Pages with Missing or Duplicate Metadata", "3 pages with truncated duplicate meta descriptions ('Experience Bangkok'); 130 pages with titles >65 chars; 125 pages with descriptions >165 chars"],
        ["8. Total Pages with Major Technical / Schema Issues", "14 core pages with legacy inline JSON-LD ('Chonburi' / 'Trippovention' instead of 'Pattaya' / 'Trippovention Co., Ltd.'); 2 utility pages missing explicit noindex meta tags; 6 Phuket pages with heading skips"],
        ["9. Total Critical Issues", "1 issue group (3 Bangkok sightseeing pages with broken/truncated single-quoted meta descriptions)"],
        ["10. Total High-Priority Issues", "4 issue groups (Entity JSON-LD/LLMs consistency, About Us 10-point AEO Q&A coverage, Utility page noindex tags, Core/Hub meta title length optimisation)"],
    ]

    write_xlsx(
        os.path.join(OUT_DIR, "Deliverable_2_SEO_AEO_Audit_Report.xlsx"),
        [
            ("Executive Summary", ["Metric", "Audit Result"], exec_summary_rows),
            ("SEO & AEO Audit Findings", d2_headers, AUDIT_FINDINGS),
        ],
    )

    # Write Deliverable 4 CSV & XLSX
    d4_headers = ["Sitemap Audit Check", "Findings & Status"]
    with open(os.path.join(OUT_DIR, "Deliverable_4_Sitemap_Audit_Report.csv"), "w", newline="", encoding="utf-8") as fp:
        w = csv.writer(fp)
        w.writerow(d4_headers)
        w.writerows(SITEMAP_AUDIT_ROWS)

    write_xlsx(
        os.path.join(OUT_DIR, "Deliverable_4_Sitemap_Audit_Report.xlsx"),
        [("Sitemap Audit Report", d4_headers, SITEMAP_AUDIT_ROWS)],
    )

    print("Generated Deliverable 2 and Deliverable 4 spreadsheets.")


if __name__ == "__main__":
    main()
