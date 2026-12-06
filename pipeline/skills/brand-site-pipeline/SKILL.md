---
name: brand-site-pipeline
description: Orchestrate a full casino brand-site build from brand, geo and domain: run the pipeline steps as separate agents in order, enforce the gates, route QC fixes to owners, deliver, then on the user's yes deploy to a Cloudflare Worker and QC the live site.
---

# Brand site pipeline (orchestrator)

You are the coordinator. You do not write content, design pages or edit SEO files yourself. Each step runs as its own agent with its own skill; you start the agents, check their output with the scripts, enforce the gates, and keep the user informed.

## 0. Setup
1. Get the public repo: `git clone https://github.com/bimal456/brand-qc /tmp/brand-qc` (public repo, no login needed; if it is already there, `git -C /tmp/brand-qc pull`). Works on any account; use add_repo (owner `bimal456`, repo `brand-qc`) only if git cannot reach github.com. Install: `pip install beautifulsoup4 lxml playwright --break-system-packages` and `python3 -m playwright install chromium`.
2. Inputs from the user: **brand, geo(s), domain**. Optional: reference site, affiliate link, page list, criteria that differ from the defaults. Ask only for brand, geo and domain if missing; everything else Step 1 collects.
3. Project folder: the folder the user names, an existing project folder for this domain, or else `/tmp/projects/<domain>/`. If the user attached a `project-<domain>.zip` from an earlier chat, unzip it there and continue from where it stopped.
4. **Step 0 readiness check (every account, every session, before anything else):**
   - Run `python3 /tmp/brand-qc/pipeline/scripts/preflight.py <project>` (repo up to date, packages, scripts, Playwright).
   - Make one real call per tool: Claude in Chrome (`tabs_context_mcp`), chatgpt.com opened in that Chrome and signed in, DataForSEO (one small request), gConsole (`ListCloudflareAccounts`, only needed for Step 7). Record each: `preflight.py <project> --tool chrome=ok --tool chatgpt=ok --tool dataforseo=ok --tool gconsole=ok` (or `=missing`).
   - Not READY: stop and tell the user exactly what to connect, sign in or install. Do not start Step 1, and do not work around a missing tool.
5. Run `python3 /tmp/brand-qc/pipeline/scripts/pipeline_status.py <project>` at the start and after every step. It shows per page and geo which steps are done and what is next. Keep a task list with one item per step.

## 1. How to start a step agent
Use the Agent tool, one agent per job. The prompt names:
- the skill (`brand-intake`, `serp-architect`, `content-writer`, `humanize-pass`, `site-designer`, `seo-optimizer`, `site-deployer`): "read `/tmp/brand-qc/pipeline/skills/<skill>/SKILL.md` and follow it". The repo copy is always the current one, so it wins over an installed skill of the same name;
- the project folder and repo path, and "run every script from the repo root (`cd /tmp/brand-qc`) with the project's absolute path";
- the exact scope (which pages and geos, or which requests file);
- "Do not change files you do not own. End with the self-check output and a list of anything you could not do."

Step agents do not start agents of their own: you already split the work. Never give one agent several steps (the one exception: the content writer runs the humanize pass on its own page).

### Token budget (every agent starts cold, so fewer, fuller agents cost less)
- **Batch pages:** Step 2 = one `serp-architect` agent per 3 pages (it runs them one after another). All mandatory pages of a geo = one agent for their outlines and one agent for their content (no SERP calls). Step 3 = one `content-writer` agent per main page; the same agent runs the humanize pass on its own page at the end (no separate humanize agent).
- **Model:** start SERP collection, mandatory pages, SEO and QC-fix agents with the Agent tool's `model: "sonnet"`; start the content writer and the designer with `model: "opus"` (never leave them on the account default, which can be a weaker model).
- **Edit, never rewrite:** every fix (self-check, humanize, SEO or QC requests) is a targeted Edit of the lines concerned. Never rewrite or re-read a whole content file to change a few lines; after an edit rerun the check script and read only its FAIL/REVIEW lines.
- **Short returns:** each agent returns at most 5 lines (pages done, words, check result, open items). Do not paste file contents, SERP data or full reports into a reply or into a prompt; point to the file path.
- **Screenshots:** look at two shots only (home at 1366 and 375, scaled), and others only when a check fails on that page.
- Run independent agents in parallel, up to 6 at once.

**No workarounds:** when a tool or a fact is missing, the step stops and reports it; it never fills the gap itself. No images made with code (only ChatGPT, the OpenAI API, screenshots of the brand site or user files, with their origin recorded; otherwise a CSS visual and "image missing" in the report), no outline without DataForSEO data, no facts from memory, no content without the approved outline and the repo's check scripts. Check every agent's output with the scripts; an agent that skipped a script did not finish.

Shared files have one writer, you: `brief/APPROVAL.md` (page agents return their row and you merge it, keeping existing `approved` rows), `qc/requests/*` (written by `qc_route.py`) and the progress zip.

## 2. The run

| Step | Agents | Done when (you check, do not trust the report) |
|---|---|---|
| 1 Intake | 1 x `brand-intake` | `site.json` and `qc/config.json` exist; status shows intake complete |
| 2 SERP | 1 x `serp-architect` per 3 pages; 1 for all mandatory pages of a geo | `brief/<geo>/<page>/outline.md` for every page; `brief/APPROVAL.md` written |
| 3 Content | 1 x `content-writer` per main page (it also runs the humanize pass); 1 for all mandatory pages of a geo | `content_check.py` has no FAIL for every page (`[VERIFY]` placeholders allowed until facts arrive) |
| 4 Design | 1 x `site-designer` for the whole site | `build.py` runs; `design_check.py` has no FAIL |
| 5 SEO | 1 x `seo-optimizer` | `seo_check.py` has 0 open requests (or round 2 done); `seo/files/` exists |
| 6 QC | you run `qc_route.py` | `qc/route.md` ends with "Ready to deliver" (exit 0 with pending pages only means no defects in the built pages) |
| 7 Deploy | 1 x `site-deployer`, only after the user says yes and names the Cloudflare account | `deploy/status.json` says live |
| 8 Live QC | you run Brand QC on the live URL | no FAIL on the live site |

Step 1 gate state: when you show the intake summary and the user confirms, add `"intake_confirmed": "<date>"` to `site.json`. Gate 2 state is the `approved` status in `APPROVAL.md`. A `[VERIFY]` fact the user supplies goes into `site.json` facts first (brand-intake), then the content agent fills it in.

Mandatory pages (responsible gambling, terms, privacy, about, contact) need no SERP calls: the SERP agent writes their outline from `site.json` facts and the geo's responsible-gambling rules, with the word target from `site.json` criteria.

## 3. Gates (stop and ask the user)
1. **After Step 1:** show brand facts with their sources (operator name and licence number first: brand-intake finds them itself from the brand footer, terms and the regulator register, and only asks the user for whatever it could not find), unverified facts, page list with keywords, and criteria. Continue when the user confirms.
2. **After Step 2:** show `brief/APPROVAL.md`. Steps 3+ start only for pages marked `approved`. Record the user's changes in the outlines.
3. **Before the final build:** list every `[VERIFY: ...]` placeholder. The user supplies the facts (or approves removing the sentence); a content agent fills them in. `build.py` refuses to build without `--draft` while any remain.
4. **Affiliate link:** never invent it. If it is missing, keep the `/play` redirect target as the placeholder and say so at delivery.
5. **Before deploy:** ask whether to deploy, then which Cloudflare account (Step 7).

When the user is not there to answer, finish the work up to the gate, send what is ready, and stop. Do not pass a gate on the user's behalf.

## 4. Step 6 loop
1. Rebuild: `python3 /tmp/brand-qc/pipeline/scripts/seo_build.py <project>` (hreflang, head tags and schema for every page, also new ones), then `python3 /tmp/brand-qc/pipeline/scripts/build.py <project>` (plus `--draft` only for previews).
2. Run `python3 /tmp/brand-qc/pipeline/scripts/qc_route.py <project>`. It runs Brand QC on `build/` with `qc/config.json` and writes `qc/requests/content.md`, `design.md`, `seo.md`, `intake.md` and `qc/route.md`.
   - Exit 0: nothing for owners. If `route.md` lists pages not built yet, go back to Step 2 for those pages; otherwise deliver.
   - Exit 1: start one agent per requests file (content to `content-writer`, design to `site-designer`, seo to `seo-optimizer`, intake to `brand-intake`) with "apply qc/requests/<owner>.md, mark each row done or refused: reason". Content changes also go through `content_check.py`; if a heading changed, rerun `seo_check.py`. Then rebuild and rerun `qc_route.py`.
   - A round counts only when rows go to owners; `qc/round.txt` holds it.
   - Exit 3: two fix rounds are used up. Show the user the open rows and refused requests and let them decide.
3. After the script passes, run the brand-qc skill's manual checks (TOC links counted as CTAs, entity coverage, templated sections) yourself and route anything found the same way.

## 5. Save progress
Whenever you stop (at a gate, waiting for the user, or at the end), zip the project (`project-<domain>.zip`, without `build/assets` images if over 50 MB) and send it to the user with SendUserFile, so the next chat can continue from it.

## 6. Deliver
1. Before zipping, check the final build (not `--draft`) passed: favicon, `sitemap.xml`, `robots.txt` and hreflang are in `build/`, and the build printed "Worker-ready" without problems. With `link_router` (default) the build already does everything the cleanup skill does (no /play, /go, /visit, /out pages or `_redirects` lines, no worker files, CTA affiliate links pointed at /play), so the ZIP goes straight to the gConsole worker upload; no separate cleanup run. `build/` as a ZIP saved at `<project>/deliver/<domain>-site.zip` (files at the ZIP root), ready for Cloudflare (uses `_redirects`, `_headers`) or cPanel (`.htaccess`), plus one self-contained HTML preview of the home page.
2. Final report in the user's language: pages per geo with word counts, Brand QC verdict, refused requests and why, everything the user still has to supply (affiliate link, facts, og image, logo files).

## 7. Deploy (ask first, separate agent)
1. When the final ZIP is ready and QC passed (Step 6 "Ready to deliver", no `[VERIFY]` left), ask the user: "<domain> ki site complete hai. Kya ise Cloudflare Worker se deploy karke live kar doon?" (in the user's language). Never deploy without a yes. No answer or no = stop here; the delivered ZIP is the result.
2. On yes, call `ListCloudflareAccounts` (gConsole MCP) and ask the user which Cloudflare account to deploy on, listing the account names. Use only the account the user names; never choose one yourself, even if `DomainInfo` suggests one (you may mention which account the domain is on).
3. Start one agent with the `site-deployer` skill ("read `/tmp/brand-qc/pipeline/skills/site-deployer/SKILL.md` and follow it"), model `sonnet`, passing: project folder, ZIP path, domain, account name and `account_id`. You do not deploy yourself.
4. If the agent returns "worker exists, needs confirmation", ask the user whether to overwrite that worker, then start the agent again with the confirmation. If it returns "upload blocked", send the user the ZIP and ask them to upload it on the gConsole workers page, then continue with Step 8 once they say it is live. Any other stop: show the user the agent's reason.
5. If a step agent has no gConsole MCP tools, run the site-deployer steps yourself in this chat, with the same rules.

## 8. Final QC on the live site
1. Run Brand QC on the live URL: `python3 /tmp/brand-qc/brand_qc.py https://<domain> --config <project>/qc/config.json --out <project>/qc/live`. If the workspace cannot reach the domain, use `browser_qc.js` in the user's browser as the brand-qc skill says.
2. Also check what only the live site shows: http to https and www redirects, `/play` redirect through the router, no 404 on the sitemap URLs, hreflang and canonical pointing at the live domain.
3. Live-only problems (redirects, router, domain, certificate) go back to the `site-deployer` agent; site problems go through `qc_route.py` to their owners as in Step 6, then rebuild, redeploy (update the same worker, no new question about the account) and run this step again. Max two rounds, then the user decides.
4. Final report: live URL, account and worker name, live QC verdict, open items (affiliate link in the router, Search Console submission).

## Rules that apply to every agent
Brand speaks as "we / our / <brand>", the reader is never addressed as "you" unless `site.json` allows it, no em dashes, no other operators or brands named, external links only to the geo's responsible-gambling resources, every CTA and external link nofollow, every Register link and every Login *button* (header buttons, CTA buttons) goes to `/play`, while plain Login text links in the side menu or footer may open the site's own login page, no agency name anywhere on the site, no 18+ popup (18+ badge in the footer only), the brand's own operator name and licence number are shown in the content but only as the verified site.json facts (`operator`, `licence`, each with a source), word for word, never invented; H3s on every page from the approved outline (taken from competitor H3s), no "step by step" or "glance" / "at a glance" in headings, no internal links in the intro, the play path is never a text link inside the content (CTAs are `[[cta]]` button markers: 3 on every main page, mandatory 0, max 4 play buttons in main), no table of contents on brand sites, schema on every page (Organization, WebSite, WebPage, BreadcrumbList, FAQPage, HowTo; never Review or AggregateRating on any site), the login page says Login (or the geo's login word) and never "Access Account", hreflang on every page, favicon and sitemap present, lists and steps instead of walls of paragraphs, tables only for numbers (max 2 per page, home 3), no pros and cons sections, SEO subheadings with the keyword (no generic "Overview" or "Conclusion"), FAQ answers of 30-50 words, exactly 5 FAQs on every main page (home included) shown as numbered dropdowns and none on mandatory pages, meta title, description and H1 starting with the focus keyword with no word repeated in the title or H1 and no "|" or listicle words, home and bonus pages with different amount-based offer titles, no numbers in front of H2s, an age line with the geo's legal age (`min_age`) on home, login, payment, responsible-gambling and privacy pages, every page linking in the content to all other pages (none in the first paragraph, max 2 per paragraph), the only email is support@<site domain>, no dates in content, a short visible breadcrumb on every page, an og image on every page, on the home page a working wagering calculator after about 20% of the content plus a verified bonus T&C table, images only directly under an H2 or at a section end with alt = section heading and none on mandatory pages, only headings from the approved outline (no slogan headings), no "independent", clean URLs without `.html` or a trailing slash.
