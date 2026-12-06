---
name: brand-intake
description: Step 1 of the brand-site pipeline. Collect brand, geo and domain, verify brand facts from real sources, and write the project's site.json and QC config.
---

# Brand intake (Step 1)

Goal: one `site.json` that every later step trusts. Nothing in it may be invented.
Pipeline overview and folder layout: `pipeline/README.md` in repo `bimal456/brand-qc`.

## 0. Get the files
Scripts and templates are in the public repo `bimal456/brand-qc` (folder `pipeline/`). Get it with `git clone https://github.com/bimal456/brand-qc /tmp/brand-qc` (public repo, no login needed; if it is already there, `git -C /tmp/brand-qc pull`); paths below are relative to the repo root.

## 1. Ask the user (one round)
Required: **brand**, **geo(s)**, **domain**. Ask in one question round only for what is missing:
- Site type: `brand` (first-party voice), `affiliate-listicle` (ranks several casinos) or `expired-onepage`.
- Affiliate path if not `/play`.
- Names to avoid (sister or parent brands).
- Any rule that differs for this site (reader as "you", accordion FAQ, author byline, noindex, word counts).

## 2. Verify brand facts
Open the brand's real site in the user's browser (Chrome). Read the footer, bonus terms and cashier pages. Record each fact with its source URL and today's date:
- **Operator and licence: find them yourself first.** Search in this order and stop when both are found:
  1. the brand site's footer (the licence line usually names the operator company, its registration number and the licence number), then its terms and conditions, about and responsible-gambling pages (also the English version of the site if the geo version hides it);
  2. the regulator's public register for the licence the footer names (MGA, UKGC, Curacao CGA / GCB, Anjouan, Kahnawake, Estonian EMTA, Spelinspektionen, KSA, ADM, Gemeinsame Glücksspielbehörde, ANJ), searched by brand or company name, to confirm the number and the company;
  3. a web search for "<brand> casino licence" / "<brand> operator" and the licence seal link on the brand site, only to point to the primary source; never use an affiliate or review site as the source.
  Store `"operator": {"name", "company_number", "source"}` and `"licence": {"regulator", "number", "source"}` with the URL where each was read. When the footer and the register disagree, the register wins and the difference is noted.
- **Only if not found, ask the user.** When either one (or the operator name, licence number or regulator inside it) is still missing after these sources, leave that field empty and ask the user for it in the Step 5 summary under its own heading "Operator / licence not found", saying where you looked. Never guess or copy a value from another brand of the same group. A value the user gives goes in with `"source": "user"`. Until it arrives, the content does not mention it and QC lists it as missing.
- `same_as` (the brand's official social profile URLs); `contact_email` is always `support@<site domain>` (the only email on the site)
- `min_age`: the legal gambling age for the geo (18 in most markets, 21 where the law says 21); content shows it as an age line
- welcome bonus, wagering, min deposit, max withdrawal, payment methods, game count, providers, support hours and email
Also collect `brand_assets` for the designer, because every brand site copies the look of its original brand:
- logo, brand colours (hex, including button gradients), font names, button shape
- the original site's layout: header and menu (top nav, left sidebar, bottom bar), the home page block order (hero, game rows and their names, promotions, providers, content, FAQ), and how game cards look
- screenshots of the lobby, each game row, promotions and cashier, saved in `<project>/assets-in/`, plus the names and providers of the games shown in each row Casino sites often block visitors outside their market; if the brand site does not open, ask the user for these files instead of guessing.
A fact without a source goes in with an empty `source` and is marked unverified. Later steps must not use unverified facts, so every fact the pages depend on (bonus terms, payments, limits) must be verified here, or the content step fills the page with `[VERIFY]` placeholders.

## 3. Pick pages and keywords
Start from the site type's default pages (brand: home + bonus + login + mandatory pages; listicle: hub + mandatory pages). For each page and geo, check brand-intent keywords with DataForSEO (`dataforseo_labs/google/keyword_suggestions/live` for the brand name, location and language of the geo). Add a page only if its keyword has search demand. Mandatory pages need no keyword.

## 4. Write the files
1. Copy `pipeline/templates/site.example.json` to `<project>/site.json` and fill every field.
2. Run `python3 pipeline/scripts/make_qc_config.py <project>/site.json` to create `qc/config.json`.
3. Self-check before handing off: every geo has location_name and language_code, every non-mandatory page has a keyword per geo, every fact has a source or is marked unverified.

## 5. Hand off
Show the user a short summary: operator name and licence number with their sources (or the "Operator / licence not found" question), pages and keywords per geo, verified facts, unverified facts, and the criteria that differ from defaults. Step 2 starts after the user confirms; then set `"intake_confirmed": "<date>"` in `site.json`.
