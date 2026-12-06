---
name: serp-architect
description: Step 2 of the brand-site pipeline. Run SERP analysis per page keyword and geo, build consensus data, and write SERP-validated outlines for user approval.
---

# SERP architect (Step 2)

Goal: an approved outline per page and geo, built from what ranks, not from what AI thinks is good.
Input: `<project>/site.json` from Step 1. Pipeline overview: `pipeline/README.md` in repo `bimal456/brand-qc`.

## 0. Get the files
Scripts and templates are in the public repo `bimal456/brand-qc` (folder `pipeline/`). Get it with `git clone https://github.com/bimal456/brand-qc /tmp/brand-qc` (public repo, no login needed; if it is already there, `git -C /tmp/brand-qc pull`); paths below are relative to the repo root.

## 1. One sub-agent per keyword
If the orchestrator started you for one page, you are that sub-agent: do steps 2-3 yourself and return your `APPROVAL.md` row instead of writing the file. The rest of this section is for running Step 2 on its own.

Each keyword costs about 20-30k tokens (SERP call about 3k, each competitor page about 2.5k). Run every page keyword per geo in its own sub-agent so no single context fills up. Give each sub-agent: the keyword, the geo's `location_name` and `language_code`, the brand tokens, the output folder `brief/<geo>/<page>/`, and steps 2-3 below. It returns only a 3-line summary. When the orchestrator gives you several pages, run them one after another and keep only the file paths in mind: do not carry SERP data from one page to the next.

Mandatory pages (responsible gambling, terms, privacy, about, contact) get no SERP calls. Write their outline straight from `site.json` facts and the geo's responsible-gambling rules and organisations, with the target words from `site.json` criteria (`mandatory`), and list them in `APPROVAL.md` like every other page.

## 2. Collect (inside the sub-agent)
**No SERP data, no outline:** every outline is built from real DataForSEO results saved in `brief/<geo>/<page>/` (serp json, consensus.md). If DataForSEO does not answer, stop and report it; never write an outline from memory or guesswork. Mandatory pages are the only exception (no SERP calls).

1. SERP: DataForSEO `POST /v3/serp/google/organic/live/advanced` with keyword, location_name, language_code, depth 10. Keep the organic results, "people also ask" and related searches. Record the call's datetime as `serp_call`. Results change between calls, so the ranking always comes from this first call.
2. Result URLs are `google.com/goto` redirects that **expire within seconds**. For every result, in rank order, build the direct URL from its `breadcrumb` (`https://site.com › a › b` -> `https://site.com/a/b/`). Use the redirect link only when the breadcrumb is cut off (`...`), and only straight after the SERP call.
3. Pages: skip `official` and `review-platform` results; they are not used for the shape. Fetch at most the **first 6** usable competitor pages (that is enough for the consensus and saves tokens). For those call DataForSEO `POST /v3/on_page/instant_pages`, **one URL per call** (a batch only processes the first), with `accept_language`. Keep only: final url, title, description, htags h1/h2/h3, `content.plain_text_word_count`. Do not retry a failed page more than once.
   - Backup only, when instant_pages fails on a page (error, geo block, under 200 words of real text) and Claude in Chrome is available: open the URL in one new tab, run the code of `pipeline/scripts/page_headings.js` with the javascript tool (returns URL, word count, title, description, H1/H2/H3), then close the tab. Never use the browser for the Google search itself.
4. Classify each result: `official` (operator site), `own-site` (our domain), `affiliate`, `jump-link` (affiliate redirect that lands on the operator), `review-platform` (Trustpilot etc.), `forum` or `other`. Set `"exclude": true` with a reason when the URL resolved to a different or generic page (for example a general casino hub for a brand keyword).
5. If fewer than 5 usable competitor pages remain, run the same steps for one close keyword variant (or depth 20) and add those results.
6. Write `serp.json` in the schema at the top of `pipeline/scripts/serp_consensus.py` (put related searches in `related` when there is no people-also-ask), then run `python3 pipeline/scripts/serp_consensus.py brief/<geo>/<page>/serp.json`.

## 3. Outline (inside the sub-agent)
Read `consensus.md` and write `brief/<geo>/<page>/outline.md`:
- **Intent and format**: what type of page ranks (review, listicle, guide) and what our page must be.
- **Meta**: title pattern and description angle, based on the ranking titles. Title, description and H1 start with the page's focus keyword; no word repeated inside the title or the H1; no "|", em dash or listicle words (best, top, ranking, parhaat, migliori, beste...). Home and bonus/promo pages get offer titles and H1s built on the bonus amount, and the two differ from each other (the bonus page title carries a number).
- **H1** and **intro brief**: how the top 3 open (length, first claim, numbers up front).
- **Sections**: H2/H3 tree in order. No numbers in front of H2s. On the home page plan the wagering calculator (after about 20% of the page) and the bonus T&C table (wagering, max cashout, eligible games, expiry, code) from verified facts. Every H2 (except FAQ and very short ones) gets 2-4 H3s, taken from the competitors' H3s under the matching H2 (`consensus.md` lists the top H3s), PAA and related searches; write them as `- H3: ...` under the H2. Every page has H3s; the writer must use them and content_check fails missing ones. Never "step by step" or "at a glance" (or translations) in a heading. Each section has its intent in one line, 2-5 points to cover, a target word count, its source in brackets (consensus, PAA, related search, or the competitor heading it comes from) and a `format:` on the heading line: `steps` (a process: sign-up, deposit, withdrawal, claiming a bonus), `table` (only real numbers side by side: bonus terms, payment limits and times; max 2 tables per page, 3 on the home page, 1 on mandatory pages), `list` (features, criteria, options) or `paragraphs` (explanation). Prefer lists over tables. Example: `2. **H2: How to sign up** - 300 words, format: steps (consensus 5/7)`. Match the competitors: if they show a section as steps or a list, ours is too (tables only within the limit). Most pages need several non-paragraph sections.
- **SEO subheadings:** write H2s as the phrases people search: the page keyword and its variants, PAA and related-search wording, competitor H2 wording (not copied word for word). At least 40% of the H2s (FAQ excluded) carry the page keyword, a variant or the brand, for example "Zoome Casino bonus terms", "How to claim the Zoome Casino bonus". No generic headings ("Overview", "Introduction", "Conclusion", "Summary", "Final thoughts", "Our verdict", "Key takeaways" and their translations).
- **No pros and cons** section, table or list ("Pros and cons", "Plussat ja miinukset", "Voor- en nadelen", "Pro e contro"), even when competitors have one. Strengths and limits go into the normal topic sections as plain facts.
- Every heading answers something people search for (a consensus topic, a PAA or related question, a competitor heading). No brand-slogan or philosophy headings ("What Fast Means at X", "Our approach", "Our DNA") and no runs of H3s built on one word ("Fast to Find / Fast to Understand / Fast to Get Help"); content_check fails them. No catalogue or filler words in headings ("titles", "in our lobby", "in our current rows", "explained"): build each heading on the search term, e.g. "Popular mini games to play".
- Consensus topics (used by half the competitors or more) are mandatory. Add 1-3 single-competitor topics as information gain when they fit.
- **Entities**: terms, products and facts the page must mention (only facts that are verified in site.json).
- **FAQ**: exactly 5 questions on every main page (home included), none on mandatory pages; from "people also ask"; if there are none, from related searches and competitor FAQ headings. In the geo's language. Each answer is planned at 30-50 words, answer first.
- **Total words**: the top-5 competitor median, but never below the site.json criteria for that page type.
No section, heading or entity about the operator company. A licence and security section is fine when site.json has a verified licence fact (with a source); without one, turn it into security and fair play (encryption, verification, limits, support). No "at a glance" headings (write "in brief" style headings in the geo's language instead). The login page's H1 and title use the geo's login word with the brand ("BetPanda Login", "Accedi a BetPanda"), never "Access Account".
Headings, meta examples and CTA examples follow site.json voice rules (no "you" or imperatives unless allowed). Never copy a competitor heading word for word.

## 4. Approval gate
When all sub-agents finish, write `brief/APPROVAL.md`: one line per page and geo with H1, H2 count and target words, and a status of `pending`. Show it to the user. Steps 3+ start only after the user approves; record changes they ask for in the outline and set the status to `approved`.
