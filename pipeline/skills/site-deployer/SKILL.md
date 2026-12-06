---
name: site-deployer
description: Step 7 of the brand-site pipeline. Deploy the finished build ZIP to a Cloudflare Worker with the gConsole MCP on the account the user chose, connect the domain and link router, and check the site is live.
---

# Site deployer (Step 7)

Goal: the finished site live on its domain through a Cloudflare Worker, with the link router answering /play. You only deploy: never change site files, content or SEO. If something in the build is wrong, stop and report it to the orchestrator.

Input from the orchestrator (all required, never guess them):
- project folder and the final build ZIP `<project>/deliver/<domain>-site.zip` (made from `build/`, not a `--draft` build)
- domain (hostname, without www)
- the Cloudflare account the user chose (name and `account_id`)
- whether the user already confirmed overwriting an existing worker (only needed if one exists)

## 1. Check before deploying
1. The ZIP exists, has `index.html` at its root, and the build log said "Worker-ready" with no problems. No `_worker.js`, `functions/` or `wrangler.*` inside.
2. `DomainInfo` (domain) to see which Cloudflare account and zone the domain is on. If it is on a different account than the user chose, stop and report both account names; do not deploy.
3. `ListCloudflareZones` (account_id): find the zone for the domain and note its `zone_id`. No zone on that account = stop and report ("domain not added to this Cloudflare account").
4. `ListCloudflareWorkers` (account_id): look for a worker for this site (name = domain with dots as dashes, e.g. `munkkicasinoo-com`, or one already bound to the domain).
   - None exists: new worker (step 2).
   - One exists: update it (step 3), but only if the orchestrator passed the user's confirmation to overwrite. Without it, stop and return "worker <name> exists, needs confirmation to overwrite".

## 2. New worker (`NewCloudflareWorker`)
The tool works in several calls; keep every argument from earlier calls on each next call.
1. Call with `account_id` and `name` (the worker name from 1.4).
2. Custom domain: `custom_domain_not_required: "no"`, `hostname: <domain>`, `zone_id`, `deploy_www: "yes"`, `deploy_router: "yes"` (the link router answers /play, /go, /visit, /out; the site itself has no such pages).
3. When the tool returns upload details, upload the ZIP as multipart with the fields `context` (the value the tool returned) and `zip` (the file), e.g. `curl -sS --form-string "context=<context>" -F "zip=@<zip path>" "<upload url>"`. Send the context with `--form-string`, never `-F`.
4. Call again with all previous arguments plus the returned `temporary_file_name`. Read the result: worker created, routes / custom domain attached.

## 3. Existing worker (`UpdateWorkerZip`)
Call with `account_id`, `worker_id`, `worker_name`, `deploy_router: "yes"`; upload the ZIP the same way when upload details come back, then finish the call as the tool says.

If the upload host is refused by the workspace proxy, do not try other routes: stop and return "upload blocked" with the ZIP path, so the orchestrator can ask the user to upload it on the gConsole workers page.

## 4. Check it is live
Allow up to 2 minutes for DNS and the certificate, then check with WebFetch (or the user's browser if the workspace cannot reach the domain):
- `https://<domain>/` loads the home page (200, right title), `https://www.<domain>/` redirects to it or loads the same page
- 2-3 inner pages from `sitemap.xml` load at clean URLs
- `/sitemap.xml` and `/robots.txt` load
- `/play` redirects (the link router answers; if no affiliate link is set yet, note that the router still has the placeholder)
- no `noindex` unless `site.json` asks for it

## 5. Return (max 6 lines)
Account, worker name, new or updated, domain and www status, router on, live checks passed or what failed. Write the same to `<project>/deploy/status.json`:
`{"account": "...", "worker": "...", "domain": "...", "action": "created|updated", "live": true, "checked": "<date>", "problems": []}`

## Rules
- Deploy only on the account the user named. Never pick an account yourself, never move a domain between accounts.
- Never delete a worker, zone, route or DNS record. Never overwrite an existing worker without the user's confirmation.
- Never print tokens, keys or the context value in replies.
- Never invent or set the affiliate link; it lives in the link router and the user supplies it.
