#!/usr/bin/env python3
"""
Consolidate and update the global footer across all HTML pages in docs/
to include the REGISTERED & INDUSTRY AFFILIATIONS credential section
(DBD Registration No.: 0205564011731, TAT Affiliation / Recognition Ref.: 11/13359,
TTAA Membership No.: 2052) with relative asset paths adjusted by folder depth.
"""

import os
import re

DOCS_DIR = "docs"
SKIP_FILES = {"404.html", "offline.html"}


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

    target_pattern = re.compile(
        r'(?:[ \t]*<div class="footer-affiliations">.*?</div>\s*</div>\s*</div>\s*)?'
        r'[ \t]*<div class="text-center section-border-top mt-40 pt-30">',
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

            replacement = build_footer_affiliations(prefix)
            new_content, count = target_pattern.subn(replacement, content, count=1)
            if count == 1 and new_content != content:
                with open(fpath, "w", encoding="utf-8") as fp:
                    fp.write(new_content)
                updated_files.append(fpath)
            elif count == 0:
                print(f"WARNING: Footer copyright marker not found in {fpath}")

    print(f"Updated {len(updated_files)} HTML pages (skipped {len(skipped_files)} error/offline pages).")


if __name__ == "__main__":
    main()
