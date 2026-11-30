#!/usr/bin/env python3
"""
Consolidate and update the global footer across all HTML pages in docs/
to include:
1. Official Trustpilot review link & compact official logo under Follow Us
   linking to https://www.trustpilot.com/review/trippovention.com
2. REGISTERED & INDUSTRY AFFILIATIONS credential section
   (DBD Registration No.: 0205564011731, TAT Affiliation / Recognition Ref.: 11/13359,
   TTAA Membership No.: 2052) with relative asset paths adjusted by folder depth.
"""

import os
import re

DOCS_DIR = "docs"
SKIP_FILES = {"404.html", "offline.html"}
TRUSTPILOT_URL = "https://www.trustpilot.com/review/trippovention.com"


def build_trustpilot_block(prefix: str) -> str:
    return f"""              <div class="footer-trustpilot-wrap">
                <a
                  href="{TRUSTPILOT_URL}"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="footer-trustpilot-link"
                  aria-label="Read Our Reviews on Trustpilot (opens in a new tab)"
                  title="Read Our Reviews on Trustpilot"
                >
                  <span class="footer-trustpilot-logo-box">
                    <img
                      src="{prefix}assets/images/social/trustpilot-logo.svg"
                      alt="Trustpilot"
                      width="82"
                      height="20"
                      loading="lazy"
                    />
                  </span>
                  <span class="footer-trustpilot-text">Read Our Reviews on Trustpilot ↗</span>
                </a>
              </div>"""


def build_footer_affiliations(prefix: str) -> str:
    return f"""        <div class="footer-affiliations">
          <div class="footer-affiliations-header">
            <h4 class="footer-affiliations-title">REGISTERED &amp; INDUSTRY AFFILIATIONS</h4>
            <p class="footer-affiliations-subtitle">Operating as a Thailand-registered travel company with established industry affiliations.</p>
          </div>
          <div class="footer-credentials-grid">
            <div class="footer-credential-item">
              <div class="footer-credential-logo">
                <img
                  src="{prefix}assets/images/credentials/dbd-thailand-logo.png"
                  alt="Official Logo of Department of Business Development (DBD), Thailand"
                  width="76"
                  height="40"
                  loading="lazy"
                />
              </div>
              <div class="footer-credential-info">
                <span class="footer-credential-org">Department of Business Development (DBD)</span>
                <span class="footer-credential-num">Registration No.: <strong>0205564011731</strong></span>
              </div>
            </div>
            <div class="footer-credential-item">
              <div class="footer-credential-logo">
                <img
                  src="{prefix}assets/images/credentials/tat-thailand-logo.svg"
                  alt="Official Emblem of Tourism Authority of Thailand (TAT)"
                  width="40"
                  height="40"
                  loading="lazy"
                />
              </div>
              <div class="footer-credential-info">
                <span class="footer-credential-org">Tourism Authority of Thailand (TAT)</span>
                <span class="footer-credential-num">TAT Affiliation / Recognition Ref.: <strong>11/13359</strong></span>
              </div>
            </div>
            <div class="footer-credential-item">
              <div class="footer-credential-logo">
                <img
                  src="{prefix}assets/images/credentials/ttaa-thailand-logo.png"
                  alt="Official Logo of Thai Travel Agents Association (TTAA)"
                  width="76"
                  height="17"
                  loading="lazy"
                />
              </div>
              <div class="footer-credential-info">
                <span class="footer-credential-org">Thai Travel Agents Association (TTAA)</span>
                <span class="footer-credential-num">Membership No.: <strong>2052</strong></span>
              </div>
            </div>
          </div>
        </div>
        <div class="text-center section-border-top mt-40 pt-30">"""


def main():
    updated_files = []
    skipped_files = []

    affiliations_pattern = re.compile(
        r'(?:[ \t]*<div class="footer-affiliations">.*?</div>\s*</div>\s*</div>\s*)?'
        r'[ \t]*<div class="text-center section-border-top mt-40 pt-30">',
        re.DOTALL,
    )

    # Matches the closing of .social-icons inside the Follow Us block in footer
    social_pattern = re.compile(
        r'(<div class="social-icons">.*?</a>\s*</div>)'
        r'(?:\s*<div class="footer-trustpilot-wrap">.*?</div>)?',
        re.DOTALL,
    )

    for root, _, files in os.walk(DOCS_DIR):
        for fname in sorted(files):
            if not fname.endswith(".html"):
                continue
            if fname in SKIP_FILES:
                skipped_files.append(os.path.join(root, fname))
                continue

            fpath = os.path.join(root, fname)
            rel_dir = os.path.relpath(root, DOCS_DIR)
            if rel_dir == ".":
                prefix = ""
            else:
                depth = len(rel_dir.split(os.sep))
                prefix = "../" * depth

            with open(fpath, "r", encoding="utf-8") as fp:
                content = fp.read()
            orig_content = content

            tp_block = build_trustpilot_block(prefix)
            content, c_tp = social_pattern.subn(r"\1\n" + tp_block, content, count=1)
            if c_tp == 0:
                print(f"WARNING: .social-icons block not found in {fpath}")

            replacement = build_footer_affiliations(prefix)
            content, c_aff = affiliations_pattern.subn(replacement, content, count=1)
            if c_aff == 0:
                print(f"WARNING: Footer copyright marker not found in {fpath}")

            if content != orig_content:
                with open(fpath, "w", encoding="utf-8") as fp:
                    fp.write(content)
                updated_files.append(fpath)

    print(f"Updated {len(updated_files)} HTML pages with Trustpilot & Affiliations footer (skipped {len(skipped_files)} error/offline pages).")


if __name__ == "__main__":
    main()
