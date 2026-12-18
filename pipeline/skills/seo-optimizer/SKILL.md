---
name: seo-optimizer
description: Step 5 of the brand-site pipeline. Generate the technical SEO layer (head tags, schema, hreflang, sitemap, robots, redirects, headers), check on-page SEO, and send wording changes to the content writer as requests.
---

# SEO optimizer (Step 5)

Goal: every page is technically complete and on-page optimised, without touching wording or design. You own the `seo/` folder. Content changes go to the content writer as requests; layout changes go to the designer.

## 0. Get the files
Scripts are in the public repo `bimal456/brand-qc` (folder `pipeline/`). Get it with `git clone https://github.com/bimal456/brand-qc /tmp/brand-qc` (public repo, no login needed; if it is already there, `git -C /tmp/brand-qc pull`).

## 1. Technical layer
1. Check `site.json`: `affiliate_link` is a real URL, `indexing` is set (`index` or `noindex`), `www` is set, every geo has `hreflang`, every page has its `slug` (or `slugs` per geo). Ask the user for anything missing; never invent an affiliate link.
2. Run `python3 pipeline/scripts/seo_build.py <project>`. It writes:
   - `seo/head/<geo>/<page>.html`: robots meta, og and twitter tags, hreflang (self, other geos, x-default), JSON-LD (Organization, WebSite, WebPage, BreadcrumbList, FAQPage when the page has an FAQ section). Never Review or AggregateRating schema.
   - `seo/files/`: robots.txt, sitemap.xml with alternates and each page's `lastmod` (the date its content file last changed), `sitemap.css` (shows the sitemap in browsers as "XML sitemap - <Brand>" with numbered cards, URL and last-modified date, in the site's colours from `design/assets/css/site.css`; CSS, not XSLT, because Chrome no longer runs XSLT), `_redirects` and `_headers` (Cloudflare), `.htaccess` (cPanel: https, canonical host, clean URLs, play redirect).
3. If the designer has not made `design/assets/img/og.jpg` (1200x630), ask the designer for it: every page needs an og image. Meta title 55-60 characters and description 150-160 with a soft CTA and "18+" (the geo's `min_age`), both starting with the focus keyword.

## 2. On-page checks and requests
1. Run `python3 pipeline/scripts/seo_check.py <project>`. It writes `seo/requests.md`: one row per change (page, section, change, reason), for meta length, keyword in title, description, H1, intro and H2s, keyword density (inflected forms count), internal links, orphan pages and duplicates.
2. Read the requests and remove any that would break `site.json` voice or fact rules or make the text unnatural; note why.
3. Hand `seo/requests.md` to the content writer (`content-writer` skill, "Change requests"). Do not edit `content/` yourself.
4. After the content writer is done: rerun `seo_build.py` (titles and descriptions feed the head tags) and `seo_check.py`. Maximum 2 rounds; then list what is still open for the user.

## 3. Build and hand off
1. Rebuild: `python3 pipeline/scripts/build.py <project>` (add `--draft` only for previews while `[VERIFY]` placeholders remain).
2. Hand off to Step 6 (`brand-qc`) with `qc/config.json`. Report: pages, schema types per page, hreflang set, open requests, and anything the user must supply (affiliate link, og image).

## QC requests
QC sends head-tag, schema, hreflang, sitemap and robots fixes in `qc/requests/seo.md`. Fix them in `site.json` SEO fields or by rerunning `seo_build.py` (fix the script in the repo when the bug is in it), rebuild, and mark each row `done` or `refused: <reason>`.

## Always
- Every page gets hreflang (self + x-default, plus the other geos): run `seo_build.py` after every content change and before every build. `build.py` refuses a final build when a page has no SEO head file or no hreflang.
- `sitemap.xml` and `robots.txt` come from `seo_build.py` and must list every built page; `build.py` refuses a final build when they are missing or a page is not in the sitemap. A single-file HTML preview has no sitemap: check the ZIP or the live site.
- Schema per page: Organization (logo, `sameAs`, `contactPoint`, and `parentOrganization` = the verified operator name), WebSite, WebPage, BreadcrumbList, FAQPage when the page has a FAQ, HowTo for each numbered-step section (max 3). Never Review or AggregateRating, and no licence claim (`credentialCategory`); the licence number lives in the page text. QC fails pages with no JSON-LD or missing types.
