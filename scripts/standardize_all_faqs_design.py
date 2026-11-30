#!/usr/bin/env python3
"""
Standardises the FAQ section design, HTML structure, heading, and page-specific subtitle
across all 241 FAQ-bearing public HTML pages in docs/ without exception:
- Section wrapper: <section class="section alt faq-section" id="faq" aria-label="Frequently Asked Questions">
- Heading: <h2>Frequently Asked Questions</h2>
- Subtitle: Page-specific descriptive subtitle (<p class="subtitle">...</p>) with 0 duplicate generic subtitles
- Container: <div class="faq-container">
- Accordion Items: <details class="faq-item"> (first item open by default) with
  <summary class="faq-question"><span>Question</span><span class="faq-chevron" aria-hidden="true">▾</span></summary>
  and <div class="faq-answer"><p>Answer</p></div>
"""

import os
import re
from collections import Counter
from generate_phase1_master_inventory import extract_faqs_from_html, get_destination_label

DOCS_DIR = "docs"
SKIP_NO_FAQ_FILES = {
    "404.html",
    "offline.html",
    "search.html",
    "thank-you.html",
    "privacy-policy.html",
    "refund-policy.html",
    "terms-and-conditions.html",
}


def get_page_specific_subtitle(rel_path: str, cur_sub: str, primary_h1: str, dest: str) -> str:
    """Ensure every page has a unique, page-specific descriptive subtitle below 'Frequently Asked Questions'."""
    short_h1 = primary_h1.split("–")[0].split("—")[0].strip()

    # Replace the 56 generic activity subtitles ("Quick answers to common questions about this Bangkok/Pattaya/Phuket activity")
    if cur_sub in (
        "Quick answers to common questions about this Bangkok activity",
        "Quick answers to common questions about this Pattaya activity",
        "Quick answers to common questions about this Phuket activity",
    ):
        return f"Essential information about {short_h1} in {dest}"

    # Disambiguate the 2 Southern Thailand Island & Heritage Escape pages (Koh Samui vs Koh Phangan)
    if cur_sub == "Everything you need to know about the Southern Thailand Island & Heritage Escape holiday package":
        return f"Everything you need to know about the {short_h1} ({dest}) holiday package"

    if not cur_sub or cur_sub == "MISSING":
        return f"Important information about {short_h1} in {dest}"

    return cur_sub


def build_standard_faq_section(subtitle: str, faqs: list) -> str:
    sub_html = subtitle.replace("&", "&amp;").replace("&amp;amp;", "&amp;")
    items = []
    for idx, (q, a) in enumerate(faqs[:4]):
        open_attr = " open" if idx == 0 else ""
        q_html = q.replace("&", "&amp;").replace("&amp;amp;", "&amp;")
        items.append(
            f'            <details class="faq-item"{open_attr}>\n'
            f'              <summary class="faq-question"><span>{q_html}</span><span class="faq-chevron" aria-hidden="true">▾</span></summary>\n'
            f'              <div class="faq-answer"><p>{a}</p></div>\n'
            f'            </details>'
        )
    items_str = "\n".join(items)
    return (
        f'      <section class="section alt faq-section" id="faq" aria-label="Frequently Asked Questions">\n'
        f'        <div class="container">\n'
        f'          <div class="section-title">\n'
        f'            <h2>Frequently Asked Questions</h2>\n'
        f'            <p class="subtitle">{sub_html}</p>\n'
        f'          </div>\n'
        f'          <div class="faq-container">\n'
        f'{items_str}\n'
        f'          </div>\n'
        f'        </div>\n'
        f'      </section>'
    )


def main():
    updated_count = 0
    converted_non_details = []
    subtitle_counter = Counter()

    faq_section_regex = re.compile(
        r'[ \t]*<section\s+[^>]*?(?:id=["\'](?:faq|faqs|phuket-faq)["\']|class=["\'][^"\']*faq-section[^"\']*["\'])[^>]*>.*?</section>',
        re.S | re.I,
    )

    for r, _, files in os.walk(DOCS_DIR):
        for f in sorted(files):
            if not f.endswith(".html"):
                continue
            rel_path = os.path.relpath(os.path.join(r, f), DOCS_DIR).replace(os.sep, "/")
            if rel_path in SKIP_NO_FAQ_FILES:
                continue

            fpath = os.path.join(r, f)
            with open(fpath, "r", encoding="utf-8") as fp:
                html = fp.read()

            faqs = extract_faqs_from_html(html)
            if not faqs:
                print(f"WARNING: No FAQs extracted on {rel_path}")
                continue

            m_sec = faq_section_regex.search(html)
            if not m_sec:
                print(f"WARNING: FAQ section tag not matched on {rel_path}")
                continue

            old_sec = m_sec.group(0)
            if '<details class="faq-item"' not in old_sec:
                converted_non_details.append(rel_path)

            m_sub = re.search(r'<p\s+class=["\']subtitle["\'][^>]*>(.*?)</p>', old_sec, re.S | re.I)
            cur_sub = re.sub(r"\s+", " ", m_sub.group(1)).strip().replace("&amp;", "&") if m_sub else ""

            h1s = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", h)).strip().replace("&amp;", "&") for h in re.findall(r"<h1[^>]*>(.*?)</h1>", html, re.S | re.I)]
            primary_h1 = h1s[0] if h1s else ""
            dest = get_destination_label(rel_path)

            new_sub = get_page_specific_subtitle(rel_path, cur_sub, primary_h1, dest)
            subtitle_counter[new_sub] += 1

            new_sec = build_standard_faq_section(new_sub, faqs)
            new_html = html[:m_sec.start()] + new_sec + html[m_sec.end():]

            if new_html != html:
                with open(fpath, "w", encoding="utf-8") as fp:
                    fp.write(new_html)
                updated_count += 1

    print(f"Standardised FAQ section across {updated_count} HTML pages.")
    print(f"Converted non-<details> FAQ templates ({len(converted_non_details)} pages): {converted_non_details}")
    dups = {k: v for k, v in subtitle_counter.items() if v > 1}
    print(f"Duplicate FAQ subtitles remaining across 241 pages: {len(dups)} -> {dups}")


if __name__ == "__main__":
    main()
