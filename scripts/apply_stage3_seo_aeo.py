#!/usr/bin/env python3
"""
Stage 3 Implementation Script for Trippovention Thailand SEO, AEO & Sitemap Optimisation:
1. Update meta titles & meta descriptions on core pages, destination hubs, and all pages with >165 char descriptions.
2. Standardize inline TravelAgency/Organization JSON-LD across all 14 core pages with Trippovention Co., Ltd., Pattaya, and DBD/TAT/TTAA credentials.
3. Expand AEO Question-Based Content & FAQPage JSON-LD on:
   - docs/services.html (10-point About Us AEO Q&A per Section 6B)
   - docs/index.html (Thailand Travel AEO questions per Section 6C + fix UTF-8 mojibake chevrons)
   - docs/packages/thailand/bangkok/index.html (Bangkok AEO questions per Section 6C)
   - docs/packages/thailand/pattaya/index.html (Pattaya AEO questions + FAQPage JSON-LD per Section 6C)
   - docs/packages/thailand/phuket/index.html (Phuket AEO questions per Section 6C)
4. Fix heading hierarchy skips (H1->H3 / H2->H4) on 6 Phuket pages & docs/offline.html.
5. Set explicit <meta name="robots" content="noindex, nofollow" /> on docs/search.html.
6. Update docs/llms.txt, docs/llms-full.txt, and docs/auth.md with consistent entity & credential details.
"""

import os
import re
import json
import xml.etree.ElementTree as ET
from generate_seo_audit_deliverables import classify_page, optimize_description

DOCS_DIR = "docs"
BASE_URL = "https://trippovention.co.th"

STANDARD_ORG_SCHEMA = {
    "@context": "https://schema.org",
    "@type": ["TravelAgency", "Organization"],
    "name": "Trippovention Co., Ltd.",
    "legalName": "Trippovention Co., Ltd.",
    "alternateName": ["Trippovention Thailand", "Trippovention"],
    "description": "Trippovention is a Thailand-based travel and ground operations company providing travel services, destination support, sightseeing, transfers, holiday packages, FIT and group handling, MICE and corporate travel movements.",
    "url": "https://www.trippovention.co.th",
    "logo": "https://trippovention.co.th/assets/images/logo.webp",
    "foundingDate": "2021",
    "foundingLocation": "Pattaya, Thailand",
    "telephone": "+66 61 194 1106",
    "email": "query@trippovention.co.th",
    "address": {
        "@type": "PostalAddress",
        "streetAddress": "23/13 M, 12 Nong Pure Subdistrict, Bang Lamung District",
        "addressLocality": "Pattaya",
        "addressRegion": "Chonburi Province",
        "postalCode": "20150",
        "addressCountry": "TH"
    },
    "identifier": [
        {
            "@type": "PropertyValue",
            "name": "Department of Business Development (DBD), Thailand Registration Number",
            "propertyID": "DBD Registration No.",
            "value": "0205564011731"
        },
        {
            "@type": "PropertyValue",
            "name": "Tourism Authority of Thailand (TAT) Affiliation / Recognition Reference",
            "propertyID": "TAT Affiliation / Recognition Ref.",
            "value": "11/13359"
        },
        {
            "@type": "PropertyValue",
            "name": "Thai Travel Agents Association (TTAA) Membership Number",
            "propertyID": "TTAA Membership No.",
            "value": "2052"
        }
    ],
    "memberOf": [
        {
            "@type": "Organization",
            "name": "Thai Travel Agents Association (TTAA)",
            "identifier": "2052"
        }
    ]
}

SERVICES_10_FAQS = [
    (
        "What is Trippovention?",
        "Trippovention (registered as Trippovention Co., Ltd.) is a Thailand-based travel and ground operations company providing travel services, destination support, sightseeing, transfers, holiday packages, FIT and group handling, MICE and corporate travel movements."
    ),
    (
        "Where is the company based?",
        "Trippovention Co., Ltd. is headquartered in Pattaya, Chonburi Province, Thailand (23/13 M, 12 Nong Pure Subdistrict, Bang Lamung District, Chonburi Province - 20150), with an established operational support base in India."
    ),
    (
        "Is Trippovention registered in Thailand?",
        "Yes. Trippovention Co., Ltd. was established in Thailand in 2021 and is registered with the Department of Business Development (DBD), Thailand under Registration No. 0205564011731, holds Tourism Authority of Thailand (TAT) Affiliation / Recognition Ref. 11/13359, and is a member of the Thai Travel Agents Association (TTAA) under Membership No. 2052."
    ),
    (
        "What travel services does Trippovention provide?",
        "We provide end-to-end Thailand travel services including custom holiday and land packages, curated sightseeing tours and attraction tickets, private airport and intercity transfers, island day trips, hotel bookings, B2B ground handling, and M.I.C.E. corporate event logistics."
    ),
    (
        "Does Trippovention provide Thailand ground operations?",
        "Yes. We operate direct on-ground coordination across Thailand for both direct travellers (B2C) and international travel trade partners (B2B), managing airport meet-and-greet services, private vehicle fleets, licensed local guides, and 24/7 on-trip traveler assistance."
    ),
    (
        "Which destinations does Trippovention cover?",
        "In Thailand, we cover Bangkok, Pattaya, Phuket, Krabi, Koh Samui, Chiang Mai, Chiang Rai, Ayutthaya, Hua Hin, Kanchanaburi, Khao Lak, Phi Phi Island, Koh Phangan, Koh Larn, Koh Chang, and Koh Mook. We also operate specialized packages in India (Buddha Circuit, Bodh Gaya, Andaman) and Vietnam."
    ),
    (
        "Does Trippovention handle FIT and group travellers?",
        "Yes. We handle both Free Independent Travellers (FIT)—such as couples, families, and solo travellers seeking customized itineraries—and large leisure, student, pilgrimage, or affinity groups requiring coordinated coaches, guides, and group accommodation."
    ),
    (
        "Does Trippovention provide corporate and MICE travel services?",
        "Yes. Our corporate division manages Meetings, Incentives, Conferences, and Exhibitions (M.I.C.E.) in Thailand, delivering venue and resort sourcing, executive coach and limousine transfers, gala dinners, team-building excursions, and on-site hospitality desks."
    ),
    (
        "How can customers and travel partners contact Trippovention?",
        "You can reach our Thailand operations and reservations team 7 days a week by phone or WhatsApp at +66 61 194 1106, by email at query@trippovention.co.th, via LINE (trippovention), or by submitting an inquiry through our online contact page at https://trippovention.co.th/contact.html."
    ),
    (
        "What makes Trippovention different?",
        "Trippovention combines an official Thailand-registered corporate presence (DBD, TAT affiliation, TTAA membership) and local on-ground execution in Pattaya and across Thailand with transparent Thai Baht (THB) pricing, zero hidden middleman markups, and responsive multilingual support."
    ),
]


def build_faq_accordion_html(faqs):
    items = []
    for idx, (q, a) in enumerate(faqs):
        open_attr = " open" if idx == 0 else ""
        items.append(
            f'            <details class="faq-item"{open_attr}>\n'
            f'              <summary class="faq-question"><span>{q}</span><span class="faq-chevron" aria-hidden="true">▾</span></summary>\n'
            f'              <div class="faq-answer"><p>{a}</p></div>\n'
            f'            </details>'
        )
    return "\n".join(items)


def build_faq_schema_json(faqs):
    return json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": q,
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": a
                    }
                }
                for q, a in faqs
            ]
        },
        indent=6,
        ensure_ascii=False,
    )


def main():
    modified_files = set()

    # 1. Fix heading hierarchy on 5 Phuket sightseeing detail pages & phuket/sightseeing.html & offline.html
    phuket_detail_pages = [
        "packages/thailand/phuket/carnival_magic_show.html",
        "packages/thailand/phuket/elephant_sanctuary.html",
        "packages/thailand/phuket/james_bond_island_speedboat_tour.html",
        "packages/thailand/phuket/phi_phi_island_and_khai_island_tour.html",
        "packages/thailand/phuket/phuket_fantasea_show.html",
    ]
    for rel in phuket_detail_pages:
        p = os.path.join(DOCS_DIR, rel)
        with open(p, "r", encoding="utf-8") as fp:
            c = fp.read()
        new_c = c.replace("<h3>Duration</h3>", "<h2>Duration</h2>", 1)
        if new_c != c:
            with open(p, "w", encoding="utf-8") as fp:
                fp.write(new_c)
            modified_files.add(rel)

    p_ps = os.path.join(DOCS_DIR, "packages/thailand/phuket/sightseeing.html")
    with open(p_ps, "r", encoding="utf-8") as fp:
        c = fp.read()
    new_c = c.replace(
        '<h4 style="margin-top: 0; margin-bottom: 8px;">Trip Planning &amp; Booking Advisory</h4>',
        '<h3 style="margin-top: 0; margin-bottom: 8px;">Trip Planning &amp; Booking Advisory</h3>',
    )
    if new_c != c:
        with open(p_ps, "w", encoding="utf-8") as fp:
            fp.write(new_c)
        modified_files.add("packages/thailand/phuket/sightseeing.html")

    p_off = os.path.join(DOCS_DIR, "offline.html")
    with open(p_off, "r", encoding="utf-8") as fp:
        c = fp.read()
    new_c = c.replace("<h3>Quick Tips</h3>", "<h2>Quick Tips</h2>")
    if new_c != c:
        with open(p_off, "w", encoding="utf-8") as fp:
            fp.write(new_c)
        modified_files.add("offline.html")

    # 2. Update search.html robots meta tag to noindex, nofollow
    p_search = os.path.join(DOCS_DIR, "search.html")
    with open(p_search, "r", encoding="utf-8") as fp:
        c = fp.read()
    new_c = c.replace('<meta name="robots" content="noindex, follow" />', '<meta name="robots" content="noindex, nofollow" />')
    if new_c != c:
        with open(p_search, "w", encoding="utf-8") as fp:
            fp.write(new_c)
        modified_files.add("search.html")

    # 3. Update About Us (docs/services.html) with 10-point AEO FAQ & FAQPage JSON-LD
    p_srv = os.path.join(DOCS_DIR, "services.html")
    with open(p_srv, "r", encoding="utf-8") as fp:
        c = fp.read()
    srv_faq_html = build_faq_accordion_html(SERVICES_10_FAQS)
    c = re.sub(
        r'(<div class="faq-container">\s*).*?(\s*</div>\s*</div>\s*</section>\s*<section class="section cta">)',
        r"\1" + srv_faq_html + r"\2",
        c,
        flags=re.S,
    )
    srv_faq_json = build_faq_schema_json(SERVICES_10_FAQS)
    c = re.sub(
        r'<script type="application/ld\+json">\s*\{\s*"@context":\s*"https://schema\.org",\s*"@type":\s*"FAQPage".*?</script>',
        f'<script type="application/ld+json">\n{srv_faq_json}\n    </script>',
        c,
        flags=re.S,
    )
    with open(p_srv, "w", encoding="utf-8") as fp:
        fp.write(c)
    modified_files.add("services.html")

    # 4. Update Homepage (docs/index.html) mojibake chevrons + B2B ground handling AEO FAQ
    p_idx = os.path.join(DOCS_DIR, "index.html")
    with open(p_idx, "r", encoding="utf-8") as fp:
        c = fp.read()
    c = c.replace("â–¾", "▾")
    # Add Section 6C B2B ground handling question to homepage FAQ if not already present
    b2b_q = "Does Trippovention provide ground handling for travel agents?"
    b2b_a = "Yes. Trippovention Co., Ltd. (DBD Reg. 0205564011731, TAT Affiliation / Recognition Ref. 11/13359, TTAA Member 2052) provides B2B Thailand ground handling and destination management support for international travel agents, tour operators, and corporate planners, including net-rate land arrangements, FIT and group handling, private fleet coordination, and MICE execution."
    if b2b_q not in c:
        b2b_detail = (
            f'            <details class="faq-item">\n'
            f'              <summary class="faq-question"><span>{b2b_q}</span><span class="faq-chevron" aria-hidden="true">▾</span></summary>\n'
            f'              <div class="faq-answer"><p>{b2b_a}</p></div>\n'
            f'            </details>\n          </div>\n        </div>\n      </section>'
        )
        c = c.replace("          </div>\n        </div>\n      </section>\n\n      <!-- 13. Plan Your Thailand Trip", b2b_detail + "\n\n      <!-- 13. Plan Your Thailand Trip")
        # Also append to FAQPage JSON-LD in index.html
        m_faq_ld = re.search(r'(<script type="application/ld\+json">\s*)(\{\s*"@context":\s*"https://schema\.org",\s*"@type":\s*"FAQPage".*?\})(\s*</script>)', c, re.S)
        if m_faq_ld:
            faq_obj = json.loads(m_faq_ld.group(2))
            faq_obj["mainEntity"].append({
                "@type": "Question",
                "name": b2b_q,
                "acceptedAnswer": {"@type": "Answer", "text": b2b_a}
            })
            c = c[:m_faq_ld.start()] + m_faq_ld.group(1) + json.dumps(faq_obj, indent=6, ensure_ascii=False) + m_faq_ld.group(3) + c[m_faq_ld.end():]
    with open(p_idx, "w", encoding="utf-8") as fp:
        fp.write(c)
    modified_files.add("index.html")

    # 5. Update Bangkok Hub (docs/packages/thailand/bangkok/index.html) with Section 6C AEO questions
    p_bkk = os.path.join(DOCS_DIR, "packages/thailand/bangkok/index.html")
    with open(p_bkk, "r", encoding="utf-8") as fp:
        c = fp.read()
    bkk_faqs = [
        (
            "What are the best sightseeing places in Bangkok?",
            "Top sightseeing places in Bangkok include the Grand Palace & Emerald Buddha (Wat Phra Kaew), Wat Pho (Reclining Buddha), Wat Arun (Temple of Dawn), Wat Traimit (Golden Buddha), Mahanakhon SkyWalk (314m observation deck), Chao Phraya River Dinner Cruises, and Safari World & Marine Park."
        ),
        (
            "What are the best day trips from Bangkok?",
            "The most popular day trips from Bangkok are the Ayutthaya UNESCO Historical Park full-day tour, the Damnoen Saduak Floating Market & Maeklong Railway Market excursion, the Ancient City (Muang Boran) & Erawan Museum tour, and Kanchanaburi River Kwai bridge day trips."
        ),
        (
            "Can I book a private Bangkok city tour?",
            "Yes. Our Full Day Bangkok City Tour and Temple & Heritage Tours are available with a private air-conditioned vehicle, professional driver, and customizable pickup from your Bangkok hotel."
        ),
        (
            "What are the airport transfer options in Bangkok?",
            "We provide 24/7 private airport transfers from both Suvarnabhumi Airport (BKK) and Don Mueang Airport (DMK) to any Bangkok hotel, as well as direct private intercity transfers from Bangkok airports to Pattaya and Hua Hin, complete with flight tracking and arrival gate meet-and-greet."
        ),
        (
            "Can I combine Bangkok with Pattaya or Phuket?",
            "Yes. Combined itineraries such as Bangkok & Pattaya (2-hour private road transfer) or Bangkok & Phuket (short domestic flight) are our bestselling holiday packages, tailored to your travel dates and group size."
        ),
    ]
    c = re.sub(
        r'(<div class="faq-container">\s*).*?(\s*</div>\s*</div>\s*</section>)',
        r"\1" + build_faq_accordion_html(bkk_faqs) + r"\2",
        c,
        flags=re.S,
    )
    c = re.sub(
        r'<script type="application/ld\+json">\s*\{\s*"@context":\s*"https://schema\.org",\s*"@type":\s*"FAQPage".*?</script>',
        f'<script type="application/ld+json">\n{build_faq_schema_json(bkk_faqs)}\n    </script>',
        c,
        flags=re.S,
    )
    with open(p_bkk, "w", encoding="utf-8") as fp:
        fp.write(c)
    modified_files.add("packages/thailand/bangkok/index.html")

    # 6. Update Pattaya Hub (docs/packages/thailand/pattaya/index.html) with Section 6C AEO questions + FAQPage JSON-LD
    p_pty = os.path.join(DOCS_DIR, "packages/thailand/pattaya/index.html")
    with open(p_pty, "r", encoding="utf-8") as fp:
        c = fp.read()
    pty_faqs = [
        (
            "What are the best places to visit in Pattaya?",
            "The best places to visit in Pattaya include Coral Island (Koh Larn), the wooden Sanctuary of Truth Museum, Nong Nooch Tropical Botanical Garden, Alcazar and Tiffany's Cabaret Shows, Columbia Pictures Aquaverse, Ramayana Water Park, Khao Phra Tamnak Viewpoint, and Big Buddha Temple."
        ),
        (
            "How can I book a private speedboat to Coral Island?",
            "You can book either a shared Coral Island speedboat day trip with lunch or a Koh Larn Private Speedboat Charter directly with Trippovention via our website or WhatsApp (+66 61 194 1106), including round-trip hotel pickup in Pattaya and flexible island departure times."
        ),
        (
            "What are the best day trips from Pattaya?",
            "Top day trips from Pattaya include Coral Island (Koh Larn) snorkeling and water-sports excursions, Nong Nooch Tropical Garden cultural and botanical tours, Khao Kheow Open Zoo family safaris, and full-day water park adventures at Ramayana or Aquaverse."
        ),
        (
            "Can I arrange private airport transfers from Pattaya?",
            "Yes. We operate private air-conditioned sedan, SUV, and commuter van transfers between Pattaya hotels and Bangkok Suvarnabhumi Airport (BKK), Don Mueang Airport (DMK), U-Tapao Airport (UTP), and downtown Bangkok hotels."
        ),
        (
            "Is Nong Nooch Tropical Garden suitable for families and senior travelers?",
            "Yes, Nong Nooch Tropical Garden is ideal for all ages. Our tour includes sightseeing bus transport across the 600-acre botanical grounds along with reserved seating for the Thai Cultural Show and Elephant Show."
        ),
    ]
    c = re.sub(
        r'(<div class="faq-container">\s*).*?(\s*</div>\s*</div>\s*</section>)',
        r"\1" + build_faq_accordion_html(pty_faqs) + r"\2",
        c,
        flags=re.S,
    )
    pty_faq_script = f'    <script type="application/ld+json">\n{build_faq_schema_json(pty_faqs)}\n    </script>\n  </body>'
    if '"@type": "FAQPage"' not in c:
        c = c.replace("  </body>", pty_faq_script)
    with open(p_pty, "w", encoding="utf-8") as fp:
        fp.write(c)
    modified_files.add("packages/thailand/pattaya/index.html")

    # 7. Update Phuket Hub (docs/packages/thailand/phuket/index.html) with Section 6C AEO questions
    p_hkt = os.path.join(DOCS_DIR, "packages/thailand/phuket/index.html")
    with open(p_hkt, "r", encoding="utf-8") as fp:
        c = fp.read()
    # Replace the 2nd question in Phuket hub to explicitly cover private transfers in Phuket & island visits
    c = c.replace(
        "What are the top sightseeing tours in Phuket?",
        "What are the best islands to visit and top sightseeing tours from Phuket?",
    )
    c = c.replace(
        "Are hotel transfers included in Phuket sightseeing tours?",
        "Can I book private transfers and hotel pickup in Phuket?",
    )
    c = c.replace(
        "Yes, all our Phuket day tours and evening shows include round-trip SIC (Seat-in-Coach) hotel transfers from popular beach areas including Patong, Kata, Karon, and Phuket Town. Private transfers are also available upon request.",
        "Yes. We provide private Phuket International Airport (HKT) transfers, private intercity transfers to Krabi and Khao Lak, and round-trip hotel transfers from Patong, Kata, Karon, and Phuket Town for all sightseeing tours and island excursions.",
    )
    with open(p_hkt, "w", encoding="utf-8") as fp:
        fp.write(c)
    modified_files.add("packages/thailand/phuket/index.html")

    # 8. Walk all 248 HTML pages:
    #    - Apply optimised meta titles on Priority 1 & Priority 2 Core/Hub pages
    #    - Apply optimised meta descriptions on Core/Hub pages AND any page with >165 char description
    #    - Standardize inline TravelAgency JSON-LD on the 14 core pages
    core_and_hub_paths = {
        "index.html",
        "services.html",
        "contact.html",
        "land-packages.html",
        "sightseeing.html",
        "transfers.html",
        "day-trips.html",
        "destinations.html",
        "destinations-themes.html",
        "destinations-travelers.html",
        "packages/thailand/index.html",
        "packages/thailand/bangkok/index.html",
        "packages/thailand/pattaya/index.html",
        "packages/thailand/phuket/index.html",
    }

    for r, _, files in os.walk(DOCS_DIR):
        for f in sorted(files):
            if not f.endswith(".html"):
                continue
            rel_path = os.path.relpath(os.path.join(r, f), DOCS_DIR).replace(os.sep, "/")
            if rel_path in ("404.html", "offline.html", "search.html", "thank-you.html"):
                continue

            fpath = os.path.join(r, f)
            with open(fpath, "r", encoding="utf-8") as fp:
                html = fp.read()
            orig_html = html

            m_t = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
            cur_title = re.sub(r"\s+", " ", m_t.group(1)).strip().replace("&amp;", "&") if m_t else ""

            m_d = re.search(r'<meta\s+name="description"\s+content="([^"]*)"', html, re.S | re.I)
            if not m_d:
                m_d = re.search(r'<meta\s+content="([^"]*)"\s+name="description"', html, re.S | re.I)
            cur_desc = re.sub(r"\s+", " ", m_d.group(1)).strip().replace("&amp;", "&") if m_d else ""

            h1s = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", h)).strip().replace("&amp;", "&") for h in re.findall(r"<h1[^>]*>(.*?)</h1>", html, re.S | re.I)]
            primary_h1 = h1s[0] if h1s else ""

            parts = rel_path.split("/")
            country = parts[1].replace("_", " ").title() if len(parts) > 1 else "Thailand"
            region = parts[2].replace("_", " ").title() if len(parts) > 3 else country

            page_type, _, _, _, _, prop_title, prop_desc_rule = classify_page(rel_path, cur_title, primary_h1)
            prop_desc = optimize_description(rel_path, cur_desc, primary_h1, region, page_type, prop_desc_rule)

            # Update title on Priority 1 & Priority 2 Core/Hub pages or overlong titles (>65 chars)
            if rel_path in core_and_hub_paths or len(cur_title) > 65:
                safe_title = prop_title.replace("&", "&amp;")
                html = re.sub(r"<title[^>]*>.*?</title>", f"<title>{safe_title}</title>", html, count=1, flags=re.S | re.I)

            # Update meta description on Core/Hub pages or overlong descriptions (>165 chars)
            if rel_path in core_and_hub_paths or len(cur_desc) > 165:
                safe_desc = prop_desc.replace('"', "&quot;").replace("&", "&amp;")
                html = re.sub(
                    r'<meta\s+name=["\']description["\']\s+content=["\'].*?["\']\s*/?>',
                    f'<meta name="description" content="{safe_desc}" />',
                    html,
                    count=1,
                    flags=re.S | re.I,
                )

            # Standardize inline TravelAgency JSON-LD where present
            if '"addressLocality": "Chonburi"' in html:
                std_json = json.dumps(STANDARD_ORG_SCHEMA, indent=8, ensure_ascii=False)
                html = re.sub(
                    r'<script type="application/ld\+json">\s*\{\s*"@context":\s*"https://schema\.org",\s*"@type":\s*"TravelAgency"[^<]*?"addressLocality":\s*"Chonburi".*?\}\s*</script>',
                    f'<script type="application/ld+json">\n{std_json}\n    </script>',
                    html,
                    flags=re.S,
                )

            if html != orig_html:
                with open(fpath, "w", encoding="utf-8") as fp:
                    fp.write(html)
                modified_files.add(rel_path)

    print(f"Updated {len(modified_files)} HTML pages in Stage 3.")


if __name__ == "__main__":
    main()
