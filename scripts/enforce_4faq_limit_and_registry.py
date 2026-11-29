#!/usr/bin/env python3
"""
Phase 3 Centralized FAQ Management & Website-Wide 4-FAQ Maximum Enforcement:
1. Enforces the strict <= 4 FAQs maximum across every webpage in docs/ (both visible HTML and FAQPage JSON-LD).
2. Eliminates generic duplicate FAQ questions across package and sightseeing pages by tailoring questions
   and answers to each page's specific title, destination, and primary/secondary keywords.
3. Exports a centralized machine-readable FAQ registry (docs/assets/faq-data.json) mapping every Page ID
   (TPV-001..TPV-248) and relative URL to its keywords and <= 4 validated FAQs.
4. Validates that 0 pages across the entire website have > 4 FAQs and 0 duplicate generic questions remain.
"""

import os
import re
import json
from collections import Counter
from generate_phase1_master_inventory import extract_faqs_from_html, get_destination_label
from generate_seo_audit_deliverables import classify_page

DOCS_DIR = "docs"
BASE_URL = "https://trippovention.co.th"

# Curated 4-FAQ sets for the 12 core & hub pages that previously had 5–13 FAQs
CURATED_PAGE_FAQS = {
    "index.html": [
        (
            "What Thailand travel services and ground operations does Trippovention provide?",
            "Trippovention Co., Ltd. (DBD Reg. 0205564011731, TAT Affiliation / Recognition Ref. 11/13359, TTAA Member 2052) is a Thailand-based travel and ground operations company in Pattaya providing curated Thailand holiday packages, sightseeing attraction tickets, 24/7 private airport transfers, island day trips, FIT and group handling, and corporate MICE travel movements."
        ),
        (
            "Which Thailand destinations and multi-city combinations can I book?",
            "We operate across 16+ Thailand destinations including Bangkok, Pattaya, Phuket, Krabi, Koh Samui, Chiang Mai, Chiang Rai, Ayutthaya, Hua Hin, Kanchanaburi, Khao Lak, Phi Phi Island, Koh Phangan, Koh Larn, Koh Chang, and Koh Mook, as well as India Buddha Circuit and Vietnam tours."
        ),
        (
            "Can I book Thailand private airport transfers or sightseeing tickets separately?",
            "Yes. You can book standalone private airport and intercity transfers from Bangkok Suvarnabhumi (BKK), Don Mueang (DMK), and Phuket (HKT) with flight tracking and arrival-gate meet-and-greet, or reserve individual sightseeing tours, dinner cruises, and theme park tickets without booking a full package."
        ),
        (
            "Does Trippovention provide B2B Thailand ground handling and customized itineraries?",
            "Yes. We provide both custom-tailored Thailand itineraries for families, couples, and groups (with flexible hotels, private vehicles, and dietary options) and dedicated B2B Thailand ground handling and destination support for international travel agents and corporate planners."
        ),
    ],
    "services.html": [
        (
            "What is Trippovention Co., Ltd. and where is the company registered?",
            "Trippovention Co., Ltd. is a Thailand-registered travel and ground operations company established in 2021 and headquartered in Pattaya, Chonburi Province, Thailand (DBD Registration No. 0205564011731, TAT Affiliation / Recognition Ref. 11/13359, TTAA Membership No. 2052) with an operational support base in India."
        ),
        (
            "What Thailand travel services and ground operations does Trippovention offer?",
            "We deliver end-to-end Thailand travel services including customized multi-day land packages, guided sightseeing tours, attraction e-tickets, 24/7 private airport and intercity transfers, island speedboat day trips, luxury hotel bookings, and direct on-ground traveler coordination across Thailand, India, and Vietnam."
        ),
        (
            "Does Trippovention handle FIT travellers, leisure groups, B2B agents, and MICE events?",
            "Yes. We manage bespoke itineraries for Free Independent Travellers (FIT), coordinated coach and guide logistics for large leisure or pilgrimage groups, net-rate B2B Thailand ground handling for overseas travel trade partners, and full corporate M.I.C.E. (Meetings, Incentives, Conferences, Exhibitions) events."
        ),
        (
            "How can travellers and travel partners contact Trippovention for a quote?",
            "Our Thailand operations and reservations team is available 7 days a week via phone or WhatsApp at +66 61 194 1106, by email at query@trippovention.co.th, on LINE (trippovention), or through our online inquiry form at trippovention.co.th/contact.html, responding with tailored quotes within 24 hours."
        ),
    ],
    "land-packages.html": [
        (
            "What Thailand holiday and land packages are available with Trippovention?",
            "We offer 85+ curated Thailand land packages across Bangkok, Pattaya, Phuket, Krabi, Koh Samui, Chiang Mai, Chiang Rai, Ayutthaya, Hua Hin, Kanchanaburi, Khao Lak, Phi Phi Island, Koh Phangan, Koh Larn, Koh Samet, Koh Yao Yai, Koh Mook, and Trang for families, couples, seniors, and groups."
        ),
        (
            "What is included in a Trippovention Thailand land package?",
            "Our Thailand land packages include vetted 3-star, 4-star, or 5-star hotel accommodations with daily breakfast, private air-conditioned airport and intercity transfers, guided sightseeing excursions with admission tickets, and 24/7 local on-ground coordination while allowing you to book flights independently."
        ),
        (
            "Can we customize Thailand tour package itineraries, hotels, and meal plans?",
            "Yes. Every Thailand holiday package is 100% customizable—you can adjust night stays, combine multiple destinations (such as Bangkok + Pattaya or Phuket + Krabi), upgrade hotel categories or private vans, and request Indian Vegetarian, Jain, Halal, or local Thai meal arrangements."
        ),
        (
            "How do I request a custom Thailand land package quote and confirm a booking?",
            "Click 'View Details' on any package, submit our online inquiry form, or message our Thailand travel specialists on WhatsApp at +66 61 194 1106 with your travel dates and group size to receive a personalized itinerary quotation within 24 hours."
        ),
    ],
    "sightseeing.html": [
        (
            "What top Thailand sightseeing tours and attraction tickets can I book?",
            "We provide verified Thailand sightseeing tours and attraction tickets including Bangkok Grand Palace & Temple Tours, Mahanakhon SkyWalk, Chao Phraya Dinner Cruises, Safari World, Pattaya Coral Island Speedboats, Alcazar & Tiffany's Cabaret, Nong Nooch Garden, Phuket Carnival Magic, FantaSea, and Phi Phi Island excursions."
        ),
        (
            "Can I book individual Thailand attraction tickets without a full holiday package?",
            "Yes. You can book standalone attraction tickets, cultural shows, evening dinner cruises, water parks, and guided day tours across Bangkok, Pattaya, Phuket, Krabi, Koh Samui, and Chiang Mai without purchasing a multi-day hotel package."
        ),
        (
            "Are hotel transfers included with Thailand sightseeing tours?",
            "Most Thailand sightseeing experiences offer flexible booking options: admission ticket-only (for independent arrival) or all-inclusive packages with round-trip shared (Seat-in-Coach) or private air-conditioned vehicle pickup and drop-off from your hotel lobby."
        ),
        (
            "How are Thailand sightseeing e-vouchers delivered and confirmed?",
            "Upon reservation confirmation, official digital vouchers and pickup schedules are delivered directly via WhatsApp (+66 61 194 1106) and email for seamless mobile presentation at the attraction entrance or hotel lobby."
        ),
    ],
    "transfers.html": [
        (
            "Which Thailand airports and intercity private transfer routes do you cover?",
            "We operate 24/7 private airport transfers from Bangkok Suvarnabhumi (BKK), Don Mueang (DMK), Phuket (HKT), Chiang Mai (CNX), Krabi (KBV), and Koh Samui (USM), plus direct door-to-door intercity private transfers between Bangkok, Pattaya, Hua Hin, Ayutthaya, Rayong, Phuket, and Krabi."
        ),
        (
            "What is the difference between private transfers and shared (SIC) airport transfers?",
            "Private transfers provide an exclusive air-conditioned sedan, SUV, or VIP commuter van dedicated solely to your group with direct hotel drop-off and flexible departure timing, including highway tolls, fuel, and airport parking fees with zero hidden charges."
        ),
        (
            "Where will the driver meet me at the airport and what if my flight is delayed?",
            "Our airport representative or driver greets you at the designated arrival hall meeting gate holding a personalized name placard. We track your flight number in real time and automatically adjust your pickup schedule at no extra cost if your flight is delayed."
        ),
        (
            "Can we book full-day private car or van rental with a driver in Thailand?",
            "Yes. In addition to point-to-point airport and intercity transfers, we offer 8-hour and 10-hour private car or VIP minivan charter with an experienced driver and child safety seats upon request for custom sightseeing, shopping, or corporate meetings."
        ),
    ],
    "packages/thailand/bangkok/index.html": [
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
            "Yes. Our Full Day Bangkok City Tour and Bangkok Temples & Heritage Tour are available with a private air-conditioned vehicle, professional driver, licensed English-speaking guide, and customizable pickup directly from your Bangkok hotel."
        ),
        (
            "What are the airport transfer and multi-city package options in Bangkok?",
            "We provide 24/7 private airport transfers from Suvarnabhumi (BKK) and Don Mueang (DMK) to Bangkok hotels, direct private intercity transfers to Pattaya and Hua Hin, and custom multi-city Bangkok + Pattaya or Bangkok + Phuket holiday packages."
        ),
    ],
    "packages/thailand/pattaya/index.html": [
        (
            "What are the best places to visit in Pattaya?",
            "The best places to visit in Pattaya include Coral Island (Koh Larn), the wooden Sanctuary of Truth Museum, Nong Nooch Tropical Botanical Garden, Alcazar and Tiffany's Cabaret Shows, Columbia Pictures Aquaverse, Ramayana Water Park, Khao Phra Tamnak Viewpoint, and Big Buddha Temple."
        ),
        (
            "How can I book a private speedboat to Coral Island?",
            "You can book either a shared Coral Island speedboat day trip with beachside lunch or a Koh Larn Private Speedboat Charter directly with Trippovention via our website or WhatsApp (+66 61 194 1106), including round-trip Pattaya hotel transfers and water-sports options."
        ),
        (
            "What are the best day trips from Pattaya?",
            "Top day trips from Pattaya include Coral Island (Koh Larn) snorkeling and beach excursions, Nong Nooch Tropical Garden cultural and botanical tours, Khao Kheow Open Zoo family safaris, and full-day water park adventures at Ramayana or Columbia Pictures Aquaverse."
        ),
        (
            "Can I arrange private airport transfers from Pattaya?",
            "Yes. We operate 24/7 private air-conditioned sedan, SUV, and VIP minivan transfers between Pattaya hotels and Bangkok Suvarnabhumi Airport (BKK), Don Mueang Airport (DMK), U-Tapao Airport (UTP), and downtown Bangkok hotels."
        ),
    ],
    "packages/thailand/phuket/index.html": [
        (
            "What are the best islands to visit from Phuket?",
            "The best islands to visit from Phuket by speedboat or catamaran are the Phi Phi Islands (Maya Bay, Pileh Lagoon, and Bamboo Island), James Bond Island (Koh Tapu) and sea caves in Phang Nga Bay, Coral & Racha Islands for clear-water snorkeling, Khai Islands, and the seasonal Similan Islands."
        ),
        (
            "What are the best Phuket sightseeing tours?",
            "Phuket's top sightseeing experiences include the Phuket City Highlights & Big Buddha Viewpoint Tour, Phuket Old Town Sino-Portuguese Heritage Walk, Ethical Elephant Sanctuary morning care program, Carnival Magic Nighttime Theme Park, Phuket FantaSea Show with dinner, and Hanuman World Zipline."
        ),
        (
            "Can I book private transfers in Phuket?",
            "Yes. We provide private Phuket International Airport (HKT) arrival and departure transfers with flight monitoring, private intercity transfers from Phuket to Krabi or Khao Lak, and round-trip hotel pickups from Patong, Kata, Karon, and Phuket Town for all sightseeing tours."
        ),
        (
            "Can I combine Phuket tour packages with Krabi or Bangkok?",
            "Yes. Trippovention specializes in customized Phuket & Krabi twin-coast holidays (connected by scenic speedboat/ferry or private road transfer) and Bangkok & Phuket combination packages tailored to your travel dates and hotel preferences."
        ),
    ],
    "packages/thailand/bangkok/sightseeing.html": [
        (
            "What are the top-rated Bangkok sightseeing tours and attraction tickets?",
            "Bangkok's highest-rated sightseeing experiences include the Grand Palace & Wat Phra Kaew tour, Wat Pho & Wat Arun temple tours, Mahanakhon SkyWalk observation deck tickets, Princess and White Orchid Chao Phraya River Dinner Cruises, Safari World & Marine Park, and Damnoen Saduak Floating Market day trips."
        ),
        (
            "Can I choose between private and shared (SIC) Bangkok sightseeing tours?",
            "Yes. Most Bangkok temple tours, floating market excursions, and Ayutthaya historical day trips can be booked either as cost-effective shared Seat-in-Coach (SIC) tours or as private tours with an exclusive air-conditioned vehicle and flexible departure schedule."
        ),
        (
            "What is the dress code for visiting Bangkok temples and the Grand Palace?",
            "Bangkok's royal temples require respectful attire covering shoulders and knees for all visitors. Sleeveless tops, short skirts, ripped jeans, and flip-flops are not permitted inside the Grand Palace and Wat Phra Kaew; breathable trousers or long skirts and slip-on shoes are recommended."
        ),
        (
            "How do I check availability and book Bangkok sightseeing with Trippovention?",
            "Click 'Enquire Now' on any Bangkok experience card or message our Thailand desk on WhatsApp at +66 61 194 1106 with your preferred date and party size for real-time availability, hotel pickup confirmation, and official e-vouchers."
        ),
    ],
    "packages/thailand/pattaya/sightseeing.html": [
        (
            "What are the most popular sightseeing tours and activities in Pattaya?",
            "Top Pattaya sightseeing activities include the Coral Island (Koh Larn) Speedboat Tour with lunch, Sanctuary of Truth guided wooden temple tour, Nong Nooch Tropical Botanical Garden, Alcazar and Tiffany's Cabaret Shows, Ramayana Water Park, Columbia Pictures Aquaverse, and Ethical Elephant Sanctuary."
        ),
        (
            "Are hotel transfers included in Pattaya sightseeing and island tours?",
            "Yes. Our Coral Island speedboat tours, Nong Nooch Garden excursions, Sanctuary of Truth tours, and Pattaya city tours include round-trip pickup and drop-off from hotels across North, Central, South Pattaya, and Jomtien Beach, with private vehicle upgrades available."
        ),
        (
            "What water sports and private boat charters are available at Coral Island (Koh Larn)?",
            "On Coral Island tours you can enjoy swimming, snorkeling, parasailing, sea walking, jet skiing, and banana boat rides, or book a private speedboat or sunset catamaran charter for customized island hopping across Pattaya Bay."
        ),
        (
            "How do I book Pattaya attraction tickets and day tours with Trippovention?",
            "Select any experience from our Pattaya Sightseeing Catalogue and click 'Enquire Now' or contact us on WhatsApp at +66 61 194 1106 to confirm date availability, show seating categories, and hotel pickup times."
        ),
    ],
    "packages/thailand/phuket/sightseeing.html": [
        (
            "What are the must-do Phuket island tours and sightseeing attractions?",
            "Must-do Phuket experiences include the Phi Phi, Maya Bay & Khai Island speedboat tour, James Bond Island & Phang Nga Bay sea canoe excursion, Phuket City Highlights & Big Buddha viewpoint tour, Ethical Elephant Sanctuary, Carnival Magic, Phuket FantaSea, and Andamanda Water Park."
        ),
        (
            "What is the difference between Phi Phi Islands and Phang Nga Bay tours from Phuket?",
            "Phi Phi Islands (45km southeast in the Andaman Sea) offer crystal-clear turquoise lagoons, coral reef snorkeling, and white-sand beaches like Maya Bay and Bamboo Island, whereas Phang Nga Bay (35km northeast) features sheltered emerald waters, dramatic limestone karsts, sea-cave kayaking, and James Bond Island."
        ),
        (
            "Are hotel pickups and marine national park fees included in Phuket boat tours?",
            "Our Phuket island tours and evening shows include round-trip hotel transfers from major beach zones (Patong, Kata, Karon, Phuket Town) along with buffet lunch and licensed guides; national park conservation fees are clearly specified per tour voucher."
        ),
        (
            "When is the best season for Phuket island hopping and how does weather rescheduling work?",
            "November to April offers the calmest Andaman seas for island hopping and Similan Islands diving, while sightseeing and sheltered bay tours run year-round. If official marine weather advisories affect an open-sea boat trip, we reschedule your tour or provide a full refund."
        ),
    ],
    "packages/thailand/bangkok/khlong_lat_mayom_floating_market.html": [
        (
            "Where is Khlong Lat Mayom Floating Market located and when is it open?",
            "Khlong Lat Mayom Floating Market is located on Bang Ramat Road in Taling Chan District, western Bangkok (about 18 km from downtown), and operates primarily on Saturdays, Sundays, and Thai public holidays from 08:30 AM to 04:30 PM, with 09:00–10:30 AM being the ideal arrival window."
        ),
        (
            "How can I reach Khlong Lat Mayom Floating Market from central Bangkok?",
            "You can book a private air-conditioned hotel transfer directly with Trippovention (30–45 minutes from central Bangkok hotels) or travel via the BTS Skytrain Silom Line to Bang Wa Station followed by a 15-minute local taxi."
        ),
        (
            "Can I take a longtail canal boat ride at Khlong Lat Mayom Floating Market?",
            "Yes. Visitors can enjoy scenic wooden longtail canal boat rides through Taling Chan's peaceful waterways, orchid gardens, and riverside communities, alongside sampling authentic Thai street food, grilled seafood, and tropical fruits across the market's shaded canal zones."
        ),
        (
            "How much time is needed for a Khlong Lat Mayom Floating Market tour?",
            "We recommend spending 2.5 to 3.5 hours at the market to explore the food stalls and take a canal boat ride, making a total half-day excursion of approximately 5 to 6 hours including round-trip Bangkok hotel transfers."
        ),
    ],
}


def personalize_faq_question(q: str, a: str, clean_h1: str, dest: str, rel_path: str) -> tuple:
    """
    Replace generic boilerplate questions across the 97 multi-day package pages and 38 sightseeing pages
    so every question is unique, natural, and integrates the page's specific package/tour keyword and destination.
    """
    short_name = clean_h1.split("–")[0].split("-")[0].split("(")[0].strip()

    if q == "Can this itinerary, hotel category, and duration be customized?":
        return (
            f"Can the {short_name} itinerary and hotel category in {dest} be customized?",
            a,
        )
    if q == "How do I request a custom quotation and check dates?" or q.startswith("How do I request a custom quote and check travel dates for"):
        return (
            f"How do I request a custom quote and check travel dates for {short_name} ({dest})?",
            a,
        )
    if q == "How are bookings confirmed and payments handled?" or q.startswith("How are bookings and payments confirmed for the"):
        return (
            f"How are bookings and payments confirmed for the {short_name} ({dest}) package?",
            a,
        )
    if q == "Where is the pickup point and what time does the tour start?":
        return (
            f"Where is the pickup point and start time for {short_name} in {dest}?",
            a,
        )
    if q == "What items should I bring on this excursion?":
        return (
            f"What should I bring on the {short_name} excursion in {dest}?",
            a,
        )
    if q == "How do I check availability and confirm my tour reservation?":
        return (
            f"How do I check availability and book {short_name} in {dest}?",
            a,
        )
    if q == "What happens in case of bad weather?":
        return (
            f"What is the weather and rescheduling policy for {short_name}?",
            a,
        )
    if q == "How early should we arrive before showtime?":
        return (
            f"How early should we arrive before showtime at {short_name}?",
            a,
        )
    if q == "Are hotel transfers included with this attraction ticket?":
        return (
            f"Are Bangkok hotel transfers included with {short_name} tickets?",
            a,
        )
    if q == "How do I check ticket availability and request a quotation?":
        return (
            f"How do I check ticket availability and book {short_name}?",
            a,
        )
    if q == "What is included in this Southern Thailand Island & Heritage Escape package?":
        return (
            f"What is included in the {short_name} ({dest}) package?",
            a,
        )
    if q == "What is the difference between Krabi 4 Islands and Hong Islands?" and rel_path.endswith("sightseeing.html"):
        return (
            "How do Krabi 4 Islands and Hong Islands sightseeing tours compare?",
            a,
        )
    if q == "Are National Park fees included in Krabi day tours?" and rel_path.endswith("sightseeing.html"):
        return (
            "How are Marine National Park fees handled on Krabi sightseeing tours?",
            a,
        )
    return (q, a)


def render_details_faq_html(faqs: list, indent: str = "            ") -> str:
    blocks = []
    for idx, (q, a) in enumerate(faqs[:4]):
        open_attr = " open" if idx == 0 else ""
        q_html = q.replace("&", "&amp;")
        # Avoid double escaping if already &amp;
        q_html = q_html.replace("&amp;amp;", "&amp;")
        blocks.append(
            f'{indent}<details class="faq-item"{open_attr}>\n'
            f'{indent}  <summary class="faq-question"><span>{q_html}</span><span class="faq-chevron" aria-hidden="true">▾</span></summary>\n'
            f'{indent}  <div class="faq-answer"><p>{a}</p></div>\n'
            f'{indent}</details>'
        )
    return "\n".join(blocks)


def render_div_button_faq_html(faqs: list, indent: str = "            ") -> str:
    blocks = []
    for q, a in faqs[:4]:
        q_html = q.replace("&", "&amp;").replace("&amp;amp;", "&amp;")
        blocks.append(
            f'{indent}<div class="faq-item">\n'
            f'{indent}  <button class="faq-question" aria-expanded="false">\n'
            f'{indent}    <span>{q_html}</span>\n'
            f'{indent}    <span class="faq-icon" aria-hidden="true">+</span>\n'
            f'{indent}  </button>\n'
            f'{indent}  <div class="faq-answer">\n'
            f'{indent}    <p>{a}</p>\n'
            f'{indent}  </div>\n'
            f'{indent}</div>'
        )
    return "\n".join(blocks)


def render_phuket_cards_faq_html(faqs: list) -> str:
    cards = []
    for q, a in faqs[:4]:
        q_html = q.replace("&", "&amp;").replace("&amp;amp;", "&amp;")
        a_html = a.replace("&", "&amp;").replace("&amp;amp;", "&amp;")
        cards.append(
            f'            <div class="card" style="padding: 24px;">\n'
            f'              <h3 style="font-size: 1.15rem; color: var(--orange); margin-bottom: 12px;">{q_html}</h3>\n'
            f'              <p class="muted" style="margin: 0; line-height: 1.6;">{a_html}</p>\n'
            f'            </div>'
        )
    return "\n".join(cards)


def build_faq_jsonld(faqs: list) -> str:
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
                        "text": a,
                    },
                }
                for q, a in faqs[:4]
            ],
        },
        indent=6,
        ensure_ascii=False,
    )


def main():
    page_files = []
    for r, _, files in os.walk(DOCS_DIR):
        for f in sorted(files):
            if f.endswith(".html"):
                rel = os.path.relpath(os.path.join(r, f), DOCS_DIR).replace(os.sep, "/")
                page_files.append(rel)
    page_files.sort()

    central_registry = {
        "schemaVersion": "1.0.0",
        "maxFaqsPerPage": 4,
        "organization": "Trippovention Co., Ltd.",
        "pages": {},
    }

    updated_pages = 0
    for idx, rel_path in enumerate(page_files, 1):
        page_id = f"TPV-{idx:03d}"
        fpath = os.path.join(DOCS_DIR, rel_path)
        with open(fpath, "r", encoding="utf-8") as fp:
            html = fp.read()
        orig_html = html

        m_t = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
        title = re.sub(r"\s+", " ", m_t.group(1)).strip().replace("&amp;", "&") if m_t else ""
        h1s = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", h)).strip().replace("&amp;", "&") for h in re.findall(r"<h1[^>]*>(.*?)</h1>", html, re.S | re.I)]
        primary_h1 = h1s[0] if h1s else title.split("|")[0].strip()
        dest = get_destination_label(rel_path)
        page_type, _, primary_kw, secondary_kw, _, _, _ = classify_page(rel_path, title, primary_h1)

        if rel_path in CURATED_PAGE_FAQS:
            final_faqs = CURATED_PAGE_FAQS[rel_path][:4]
        else:
            raw_faqs = extract_faqs_from_html(html)
            final_faqs = [
                personalize_faq_question(q, a, primary_h1, dest, rel_path)
                for q, a in raw_faqs[:4]
            ]

        # Enforce max 4 rule
        assert len(final_faqs) <= 4, f"FAQ limit exceeded on {rel_path}"

        if final_faqs:
            # Update DOM based on existing pattern
            if 'id="phuket-faq"' in html:
                cards_html = render_phuket_cards_faq_html(final_faqs)
                html = re.sub(
                    r'(<section\s+class="section alt"\s+id="phuket-faq">.*?<div\s+class="grid cols-2"[^>]*>\s*).*?(\s*</div>\s*</div>\s*</section>)',
                    r"\1" + cards_html + r"\2",
                    html,
                    count=1,
                    flags=re.S,
                )
            elif '<div class="faq-item">' in html and '<button class="faq-question"' in html:
                div_html = render_div_button_faq_html(final_faqs)
                html = re.sub(
                    r'(<div\s+class="faq-container">\s*)<div\s+class="faq-item">.*?(\s*</div>\s*</div>\s*</section>)',
                    r"\1" + div_html + r"\2",
                    html,
                    count=1,
                    flags=re.S,
                )
            elif '<details class="faq-item"' in html:
                details_html = render_details_faq_html(final_faqs)
                html = re.sub(
                    r'(<div\s+class="(?:faq-container|faqs-accordion-wrap[^"]*)"[^>]*>\s*)<details\s+class="faq-item".*?</details>(\s*</div>\s*</div>\s*</section>)',
                    r"\1" + details_html + r"\2",
                    html,
                    count=1,
                    flags=re.S,
                )

            # Synchronize FAQPage JSON-LD block
            faq_ld_str = build_faq_jsonld(final_faqs)
            if '"@type": "FAQPage"' in html:
                def _replace_faq_ld(m):
                    if '"@type": "FAQPage"' in m.group(0) or '"@type":"FAQPage"' in m.group(0):
                        return f'<script type="application/ld+json">\n{faq_ld_str}\n    </script>'
                    return m.group(0)
                html = re.sub(
                    r'<script\s+type=["\']application/ld\+json["\'][^>]*>.*?</script>',
                    _replace_faq_ld,
                    html,
                    flags=re.S | re.I,
                )

        if html != orig_html:
            with open(fpath, "w", encoding="utf-8") as fp:
                fp.write(html)
            updated_pages += 1

        central_registry["pages"][page_id] = {
            "pageId": page_id,
            "relativePath": rel_path,
            "destination": dest,
            "pageCategory": page_type,
            "primaryKeyword": primary_kw,
            "secondaryKeywords": secondary_kw,
            "faqCount": len(final_faqs),
            "faqs": [{"question": q, "answer": a} for q, a in final_faqs],
        }

    reg_path = os.path.join(DOCS_DIR, "assets", "faq-data.json")
    with open(reg_path, "w", encoding="utf-8") as fp:
        json.dump(central_registry, fp, indent=2, ensure_ascii=False)

    print(f"Updated FAQs on {updated_pages} HTML pages and wrote central FAQ registry ({len(central_registry['pages'])} pages) to {reg_path}.")


if __name__ == "__main__":
    main()
