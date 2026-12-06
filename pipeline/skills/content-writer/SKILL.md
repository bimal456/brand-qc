---
name: content-writer
description: Step 3 of the brand-site pipeline. Write page content section by section from an approved outline into content/<geo>/<page>.md, then self-check it.
---

# Content writer (Step 3)

Goal: content that follows the approved outline and the site's voice, with no invented facts. You own all wording on the site; SEO and QC send change requests to you.
Input: `<project>/site.json` and `brief/<geo>/<page>/outline.md` with status `approved` in `brief/APPROVAL.md`. Do not start on an unapproved outline.

**Fact gate:** list the facts the outline's Entities need. If the page's core facts (for a bonus page: bonus amount, wagering, minimum deposit) are not verified in site.json, stop and send the page back to Step 1 with that list. Do not write a page that would be mostly placeholders.

## 0. Get the files
Scripts are in the public repo `bimal456/brand-qc` (folder `pipeline/`). Get it with `git clone https://github.com/bimal456/brand-qc /tmp/brand-qc` (public repo, no login needed; if it is already there, `git -C /tmp/brand-qc pull`).

## 1. One sub-agent per page and geo
Each page is written by its own sub-agent with only: site.json, that page's outline and consensus.md, and this skill. It returns a 3-line summary.

## 2. Write
- File: `content/<geo>/<page>.md`, starting with the front-matter shown in `pipeline/scripts/content_check.py` (slug, geo, lang, type, title, description, h1, target_words). Body is markdown: intro, then `##` H2 and `###` H3 exactly as in the outline. No H1 in the body.
- Write **one section at a time**, in outline order. Before each section reread its intent, points and word target from the outline. Do not write the whole page in one go.
- Write natively in the geo's language. Never translate from English.
- **Facts:** only claims from site.json `facts` that have a source. When the outline and site.json disagree on whether a fact is verified, site.json wins. A number or bonus term that is not verified is left out or written as a placeholder `[VERIFY: ...]`, never guessed. The placeholder replaces only the value inside a normal sentence. Never write sentences about the site's own process ("figures are confirmed before publishing", "search results show"): they read as dev notes on a live page.
- **Voice (site.json `voice`):** brand speaks as "we / our / [Brand]" for brand sites. If `address_reader_as_you` is false, never address the reader: no "you", and in Finnish no 2nd-person verbs (voit, saat, haluat, talletat) or imperatives; use passive or impersonal forms. Never "official site", "we are not the operator", "information only". This also applies to CTA and meta examples copied from the outline: rewrite imperatives (katso, tutustu, lue) into impersonal forms.
- **Words that never appear on the site** (any language, also in title, description, H1, alt text and FAQ): "independent" (onafhankelijk, unabhängig, indipendente, riippumaton, oberoende), and "glance" / "at a glance" and its translations (a colpo d'occhio, yhdellä silmäyksellä, in één oogopslag, auf einen Blick). Safety is described through what the player sees (encryption, verification, limits, support).
- **Operator and licence:** both are shown, but only from the verified site.json facts that have a source: `operator.name` (and `operator.company_number`) and `licence.regulator` + `licence.number`, written word for word. Put them in the content (a security / licence section on the home page, the about page, and wherever trust is discussed); every site must show the operator name and licence number on at least one page (QC `must_show`). Never an operator, company number, regulator or licence number that is not in site.json, never guessed. If a fact has no source, leave it out.
- **Login page:** H1, title, nav label and CTA use the geo's normal login word with the brand (Login, Accedi, Kirjaudu, Inloggen, Anmelden, Connexion, Logga in), for example "BetPanda Login" or "Accedi a BetPanda". Never "Access Account", "Account access" or "Accedi al conto".
- **Brand name:** use site.json `brand` as the main spelling. Aliases (for example "Munkki Kasino") only where the page keyword needs them.
- **No em dashes.** Hyphens are fine.
- **Structure, not walls of text:** each section uses the `format` its outline line gives: `steps` = numbered list, `list` = bullet list, `table` = markdown table, `paragraphs` = prose. Anything that is a process (sign-up, deposit, withdrawal, claiming a bonus) is a numbered list even inside a prose section. Criteria, features and options are lists. Tables only for real numbers side by side (bonus terms, payment limits and times): at most 2 per page, 3 on the home page, 1 on mandatory pages; everything else is a list or prose. At least one list (or table) per 600 words (per 1000 on mandatory pages). Paragraphs stay at 2-4 sentences.
- **No pros and cons:** never a pros/cons section, list, table or "Pros:" / "Cons:" labels, in any language. Strengths and limits are stated as plain facts inside the topic sections.
- **Headings:** only the H2/H3 headings of the approved outline, in its wording, and every outline H3 must appear (content_check fails missing H3s and pages with no H3). Never "step by step" / "glance" / "at a glance" or their translations (vaihe vaiheelta, passo dopo passo, stap voor stap, Schritt für Schritt, étape par étape) in a heading. They are SEO subheadings (keyword, variants, searched phrases); never generic ones like "Overview", "Conclusion", "Summary", "Final thoughts". Never add sections of your own, and never brand-slogan headings ("What Fast Means at X", "Our approach", a run of H3s like "Fast to Find / Fast to Understand / Fast to Get Help"). No catalogue or filler words in headings ("titles", "in our lobby", "in our current rows", "explained"): build each on the search term, e.g. "Popular mini games to play". Never write sentences about the page itself ("This page explains", "We have written this in plain English", "the table below", "covered further down"); every sentence states a fact about the topic.
- **Intro:** follows the outline's intro brief. Plain text, no boxes, lists, links or CTA in the opening.
- **Style:** answer the section's question in the first one or two sentences, then detail. Vary sentence length. Concrete numbers and examples over adjectives. Use lists wherever the content is a process, a set of criteria or options; tables only for numbers (see the limit above); never a list for one or two items. No filler sections, no "In conclusion".
- **Links:** internal links to other site pages where natural, never in the intro or the first section. The play path (/play, /go, /visit, /out) is never a link inside the text: no `[anchor](/play)` anywhere (content_check FAIL).
- **CTA buttons:** a CTA is its own line `[[cta]]` or `[[cta: soft label]]` between sections; the build turns it into a real button (nofollow sponsored, to /play). Exactly 3 on every main page (home included), none on mandatory pages, never in the intro. Vary the labels, keep them soft ("Check the current offer", not "PLAY NOW").
- **FAQ:** exactly 5 questions on every main page (home included), none on mandatory pages; the build shows them as numbered dropdowns. Write each question as an `###` H3 under the FAQ H2. Each answer 30-50 words, never over 60: the answer in the first sentence, then one line of detail. No lists or tables inside FAQ answers.
- **Meta and H1:** title, description and H1 start with the page's focus keyword; no word repeated inside the title or the H1; no "|", em dash or listicle words (best, top, ranking, parhaat, migliori, beste...). Title 55-60 characters, description 150-160 with a soft CTA and the age ("18+", or the geo's `min_age`). Home and bonus/promo pages use offer titles/H1s built on the bonus amount, different from each other (the bonus page title has a number). No numbers in front of H2s.
- **Age line:** the home, login, payment, responsible-gambling and privacy pages each carry a line with the geo's legal age (`min_age` in site.json, e.g. 18+ or 21+).
- **Internal links:** every page links in the content to every other page of the site, with anchors that say exactly what the target page is; none in the first paragraph, at most 2 per paragraph.
- **Email and dates:** the only email anywhere is `support@<site domain>`. No dates or years in the content (licence numbers stay as written).
- **Home page extras:** after about 20% of the home content, a wagering calculator marker on its own line `[[calculator: bonus%|max bonus|wagering|b]]` (use `db` instead of `b` when wagering counts deposit + bonus) with the verified numbers, and a bonus T&C table (wagering, max cashout, eligible games, expiry, bonus code) from verified facts only.

## 3. Self-check (before handing off)
Fix with targeted edits (Edit tool), never by rewriting the whole file; after each round read only the script's FAIL/REVIEW lines.
Run `python3 pipeline/scripts/content_check.py content/<geo>/<page>.md --outline brief/<geo>/<page>/outline.md`. Fix every FAIL and rerun until it passes. `[VERIFY]` placeholders do not count toward the word target, so write the real words around them. Leave REVIEW items you cannot fix (for example numbers waiting for verification) and list them in your summary.

## 4. Hand off
Then run the humanize pass (`pipeline/skills/humanize-pass/SKILL.md`) on the same file yourself, as targeted edits. Return at most 5 lines per page: words, H2 count, check result, open `[VERIFY]` placeholders.

## Change requests
Requests arrive in `seo/requests.md` (SEO) or `qc/requests/content.md` (QC). When a request arrives (page, section, change, reason), apply it if it keeps the voice and fact rules; otherwise refuse and say why. Mark each row `done` or `refused: <reason>` in the requests file. When a request changes a heading, change the same heading in the outline so outline and page stay in step. Rerun the self-check after every change.
