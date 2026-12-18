---
name: brand-qc
description: Run the Brand QC gate on a casino brand or affiliate site (live URL or built folder) and report PASS / CONDITIONAL PASS / FAIL with numbered issues and fixes.
---

# Brand QC

Deterministic QC gate for casino brand sites. The rules live in the script, not in this file. Run it, then report.

## 1. Get the tool
The files are in the public GitHub repo `bimal456/brand-qc` (brand_qc.py, browser_qc.js, configs/).
- Get them with `git clone https://github.com/bimal456/brand-qc /tmp/brand-qc` (public repo, no login needed; if it is already there, `git -C /tmp/brand-qc pull`). Works on any account; use add_repo only if git cannot reach github.com.
- If the repo cannot be reached, ask the user to attach `brand-qc.zip` and unzip it.
- Install: `pip install beautifulsoup4 lxml --break-system-packages`

## 2. Pick a config
`configs/<geo>.json` sets the allowed responsible-gambling domains and play paths for that market (fi, fr, nl, uk exist). If the site uses a different affiliate path (e.g. `/pelaa`), add it to `play_paths` in a copy of the config.

## 3. Run
- Built folder: `python3 brand_qc.py /path/to/site --config configs/fi.json`
- Live site: `python3 brand_qc.py https://domain.com --config configs/fi.json`
- If the workspace cannot reach the site (proxy 403 / connection error): open the homepage in the user's browser, set `CFG` at the top of `browser_qc.js` to match the config, run the whole file with the javascript tool, and read `window.__brandqc` in 1000-character slices.

## 4. Report to the user
One site per report. Write the reply in the user's language (Hinglish if they write Hinglish), with:
1. Overall verdict and FAIL / REVIEW counts.
2. A short "what passed" list.
3. Numbered issues, most severe first. For each: what is wrong (page and count), then **Fix:** written in English.
4. A word-count table when pages are under target.
5. A priority order (quick template fixes first, content rewrites last).

Before reporting, sanity-check findings the script cannot judge:
- Links counted as "CTA not to play" that are really in-page table-of-contents links.
- Operator name and licence number are allowed now, but only as the verified site.json facts: `must_show` FAILs a site that never shows them, a company or licence number that does not match the verified facts is REVIEW, and with `operator_allowed: false` operator words are FAIL again. "Glance" and "step by step" in headings are FAIL on every page.
- **CTA buttons:** play links written inside the text (p, li, td) are FAIL; game and promo tiles are not text links. More than `cta_max` (4) play buttons inside `<main>` is FAIL. **Table of contents** on a brand site (class/id `toc`, or 3+ `data-jump` buttons) is FAIL. **Schema:** no JSON-LD, or missing Organization / WebSite / WebPage / BreadcrumbList (FAQPage when a FAQ exists) is FAIL; Review schema is FAIL.
- **Sitemap:** sitemap.xml must carry `<?xml-stylesheet type="text/css" href="/sitemap.css"?>` (with the file served) and a `lastmod` on every URL, so it shows as a styled card list in the browser. An XSL stylesheet is FAIL: Chrome no longer runs XSLT and shows raw XML.
- **Worker ready** (cleanup rules, github.com/bimal456/cleanup): the site must not answer /play, /go, /visit or /out itself (no play.html, no such lines in `_redirects`), carry no worker files (`_worker.js`, `functions/`, `wrangler.*`), and no CTA may carry an affiliate URL; they point at /play. The login page must say Login (or the geo's login word), never "Access Account".
- Second-person counts in languages where the verb form carries "you" (Finnish voit/saat, etc.): treat as real.

The script does not judge entity coverage, vague claims, bonus/T&C accuracy or templated section patterns. Mention these as a separate manual/AI check if the user asks for a full audit.

## 5. Inside the brand-site pipeline
When the site was built with the pipeline (`site.json` in the project), run `python3 pipeline/scripts/qc_route.py <project>` instead of calling `brand_qc.py` directly. It runs QC on `build/` with `qc/config.json` and sends every FAIL and REVIEW item to its owner in `qc/requests/<owner>.md` (content, design, seo, intake). Links to planned pages that are not built yet are listed as pending, not as defects. Exit 0 = nothing to fix, 1 = send the files to the owners, 3 = two rounds used, the user decides.
