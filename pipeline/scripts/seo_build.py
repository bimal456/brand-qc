#!/usr/bin/env python3
"""
Step 5: generate the SEO layer. Writes only into <project>/seo/ (the SEO owner's folder);
build.py injects it.

Usage: python3 seo_build.py <project>

Reads site.json and content/<geo>/<page>.md front-matter. Writes:
  seo/head/<geo>/<page>.html  og + twitter tags, hreflang alternates (self + other geos + x-default),
                              robots meta, JSON-LD (Organization, WebSite, WebPage, BreadcrumbList,
                              FAQPage when the page has an FAQ section). Never Review/AggregateRating.
  seo/files/robots.txt        Disallow play path, Sitemap line
  seo/files/sitemap.xml       clean URLs with xhtml:link alternates
  seo/files/_redirects        Cloudflare: .html and trailing slash -> clean URL (301). With link_router false
                              also play path -> affiliate link (302); with the link router (default) the
                              separate worker answers /play, /go, /visit and /out, so no line for them
  seo/files/_headers          Cloudflare: HSTS, nosniff, referrer, frame; noindex on play path; asset caching
  seo/files/.htaccess         cPanel/Apache: https + non-www, clean URLs, play redirect, noindex play path

site.json keys used: domain, brand, geos[], pages[] (slug or slugs{geo}, type), play_path,
link_router (true default: Cloudflare link-router worker handles /play, /go, /visit, /out),
affiliate_link (only used when link_router is false), indexing ("index" default | "noindex"), www (false default).
The og image is /assets/img/og.jpg when design/assets/img/og.jpg exists (1200x630, made by the designer).
"""
import html
import datetime
import json
import os
import re
import sys

import markdown

E = html.escape
FAQ_RE = re.compile(r"faq|usein kysyt|frequently asked|vanliga fr[aå]gor|veelgestelde|h[aä]ufig gestellte|questions fr[eé]quentes|"
                    r"domande frequenti|preguntas frecuentes|cz[eę]sto zadawane|ofte stilte|συχν[εέ]ς ερωτ", re.I)


def load_md(path):
    raw = open(path, encoding="utf-8").read()
    m = re.match(r"\s*<!--meta\s+(\{.*?\})\s*-->", raw, re.S)
    return (json.loads(m.group(1)) if m else {}), (raw[m.end():] if m else raw)


def url_for(prefix, slug):
    p = "/" + prefix.strip("/") if prefix.strip("/") else ""
    s = "" if slug in ("", "/") else "/" + slug.strip("/")
    return (p + s) or "/"


def page_slug(page, geo):
    return (page.get("slugs") or {}).get(geo, page.get("slug", "/"))


def faq_items(md_text):
    h = markdown.markdown(md_text, extensions=["tables"])
    secs = re.split(r"(?=<h2>)", h)
    for s in secs:
        m = re.match(r"<h2>(.*?)</h2>", s, re.S)
        if not m or not FAQ_RE.search(re.sub("<.*?>", "", m.group(1))):
            continue
        items = []
        body = re.sub(r"<p>\s*<strong>(.*?)</strong>\s*</p>", r"<h3>\1</h3>", s[m.end():], flags=re.S)  # bold questions
        for qa in re.split(r"(?=<h3>)", body):
            q = re.match(r"<h3>(.*?)</h3>", qa, re.S)
            if not q:
                continue
            a = re.sub(r"<.*?>", "", qa[q.end():]).strip()
            a = re.sub(r"\s+", " ", re.sub(r"\[VERIFY:[^\]]*\]", "", a))
            if a:
                items.append((re.sub("<.*?>", "", q.group(1)).strip(), a[:1000]))
        return items
    return []


def howto_items(md_text):
    """[(heading, [step texts])] for every H2/H3 section that contains a numbered list"""
    h = markdown.markdown(md_text, extensions=["tables"])
    out = []
    for sec in re.split(r"(?=<h[23]>)", h):
        m = re.match(r"<h([23])>(.*?)</h\1>", sec, re.S)
        ol = re.search(r"<ol>(.*?)</ol>", sec, re.S)
        if not m or not ol or FAQ_RE.search(m.group(2)):
            continue
        steps = [re.sub(r"\s+", " ", re.sub(r"<.*?>|\[VERIFY:[^\]]*\]", "", li)).strip()
                 for li in re.findall(r"<li>(.*?)</li>", ol.group(1), re.S)]
        steps = [x for x in steps if x]
        if len(steps) >= 2:
            out.append((re.sub("<.*?>", "", m.group(2)).strip(), steps))
    return out


def sitemap_css(proj, site):
    """CSS that shows sitemap.xml as a card list in the site's colours: "XML sitemap - <Brand>" heading,
    numbered cards with the URL and its last-modified date. Colours come from the site's own design tokens."""
    tokens = {}
    css_p = os.path.join(proj, "design", "assets", "css", "site.css")
    if os.path.exists(css_p):
        root = re.search(r":root\s*\{([^}]*)\}", open(css_p, encoding="utf-8").read())
        if root:
            tokens = dict(re.findall(r"--([\w-]+)\s*:\s*([^;]+);", root.group(1)))
    sc = site.get("sitemap_colors", {})
    pick = lambda key, names, default: sc.get(key) or next((tokens[n].strip() for n in names if tokens.get(n)), default)
    bg = pick("bg", ["bg", "background"], "#0f1115")
    card = pick("card", ["surface", "card", "panel"], "#1a1d24")
    ink = pick("text", ["ink", "text", "fg"], "#ffffff")
    muted = pick("muted", ["muted"], "rgba(255,255,255,.65)")
    acc = pick("accent", ["c1", "accent", "primary"], "#3b82f6")
    line = pick("line", ["line", "border"], "rgba(255,255,255,.12)")
    brand = re.sub(r'["\\\n]', "", str(site.get("brand", "")))
    return f"""@namespace sm url(http://www.sitemaps.org/schemas/sitemap/0.9);
@namespace xhtml url(http://www.w3.org/1999/xhtml);
sm|urlset{{display:block;max-width:860px;margin:0 auto;padding:32px 16px;background:{bg};color:{ink};
  font-family:Poppins,system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;counter-reset:c;min-height:100vh}}
:root{{background:{bg}}}
sm|urlset::before{{content:"XML sitemap - {brand}";display:block;font-size:28px;font-weight:700;margin:0 0 24px;
  padding-left:12px;border-left:4px solid {acc}}}
sm|url{{display:block;position:relative;counter-increment:c;background:{card};border:1px solid {line};border-radius:12px;
  padding:14px 16px 14px 60px;margin:0 0 10px}}
sm|url::before{{content:counter(c);position:absolute;left:16px;top:50%;transform:translateY(-50%);width:30px;height:30px;
  border-radius:50%;background:{acc};color:{bg};font-weight:700;font-size:14px;display:flex;align-items:center;justify-content:center}}
sm|loc{{display:block;color:{acc};word-break:break-all;font-size:15px}}
sm|lastmod{{display:block;color:{muted};font-size:13px;margin-top:4px}}
sm|lastmod::before{{content:"last modified: "}}
xhtml|link{{display:none}}
sm|urlset::after{{content:counter(c) " URLs";display:block;color:{muted};font-size:13px;margin-top:16px}}
"""


def main():
    proj = sys.argv[1]
    site = json.load(open(os.path.join(proj, "site.json"), encoding="utf-8"))
    host = site["domain"]
    base = f"https://{'www.' if site.get('www') else ''}{host}"
    play = site.get("play_path", "/play").rstrip("/") or "/play"
    noindex = site.get("indexing", "index") == "noindex"
    geos = site["geos"]
    default_geo = geos[0]["code"]
    og_img = os.path.exists(os.path.join(proj, "design", "assets", "img", "og.jpg"))
    logo = site.get("brand_assets", {}).get("logo_path") or ""

    # map content files per geo by slug
    content = {}
    for g in geos:
        cdir = os.path.join(proj, "content", g["code"])
        if not os.path.isdir(cdir):
            continue
        for fn in os.listdir(cdir):
            if fn.endswith(".md") and "before-" not in fn:
                meta, md = load_md(os.path.join(cdir, fn))
                content[(g["code"], meta.get("slug", "/"))] = (fn[:-3], meta, md)

    sitemap_urls = []
    for page in site.get("pages", []):
        variants = []
        for g in geos:
            slug = page_slug(page, g["code"])
            if (g["code"], slug) in content:
                variants.append((g, slug))
        if not variants:
            continue
        alts = [(g["hreflang"], base + url_for(g["prefix"], slug)) for g, slug in variants]
        xdef = next((u for (g, _), (_, u) in zip(variants, alts) if g["code"] == default_geo), alts[0][1])
        for g, slug in variants:
            name, meta, md = content[(g["code"], slug)]
            url = base + url_for(g["prefix"], slug)
            home = base + url_for(g["prefix"], "/")
            locale = g["hreflang"].replace("-", "_")
            tags = [
                f'<meta name="robots" content="{"noindex, nofollow" if noindex else "index, follow, max-image-preview:large"}">',
                f'<meta property="og:type" content="{"website" if slug in ("", "/") else "article"}">',
                f'<meta property="og:site_name" content="{E(site["brand"], quote=True)}">',
                f'<meta property="og:locale" content="{locale}">',
                f'<meta property="og:title" content="{E(meta.get("title", ""), quote=True)}">',
                f'<meta property="og:description" content="{E(meta.get("description", ""), quote=True)}">',
                f'<meta property="og:url" content="{url}">',
                '<meta name="twitter:card" content="summary_large_image">',
                f'<meta name="twitter:title" content="{E(meta.get("title", ""), quote=True)}">',
                f'<meta name="twitter:description" content="{E(meta.get("description", ""), quote=True)}">',
            ]
            if og_img:
                tags += [f'<meta property="og:image" content="{base}/assets/img/og.jpg">',
                         '<meta property="og:image:width" content="1200">', '<meta property="og:image:height" content="630">',
                         f'<meta name="twitter:image" content="{base}/assets/img/og.jpg">']
            for hl, u in alts:
                tags.append(f'<link rel="alternate" hreflang="{hl}" href="{u}">')
            tags.append(f'<link rel="alternate" hreflang="x-default" href="{xdef}">')
            org = {"@type": "Organization", "@id": base + "/#org", "name": site["brand"], "url": base + "/"}
            if logo:
                org["logo"] = {"@type": "ImageObject", "url": base + logo}
            if site.get("same_as"):
                org["sameAs"] = site["same_as"]
            if site.get("contact_email"):
                org["contactPoint"] = {"@type": "ContactPoint", "contactType": "customer support",
                                       "email": site["contact_email"], "availableLanguage": [g["hreflang"]]}
            opj = site.get("operator") or {}
            if opj.get("name") and opj.get("source"):
                org["parentOrganization"] = {"@type": "Organization", "name": opj["name"]}
            graph = [
                org,
                {"@type": "WebSite", "@id": base + "/#website", "url": base + "/", "name": site["brand"],
                 "inLanguage": g["hreflang"], "publisher": {"@id": base + "/#org"}},
                {"@type": "WebPage", "@id": url + "#webpage", "url": url, "name": meta.get("title", ""),
                 "description": meta.get("description", ""), "inLanguage": g["hreflang"],
                 "isPartOf": {"@id": base + "/#website"}, "about": {"@id": base + "/#org"},
                 "breadcrumb": {"@id": url + "#breadcrumb"}, "publisher": {"@id": base + "/#org"}},
            ]
            crumbs = [{"@type": "ListItem", "position": 1, "name": site["brand"], "item": home}]
            if slug not in ("", "/"):
                crumbs.append({"@type": "ListItem", "position": 2, "name": meta.get("nav_label") or meta.get("h1", ""), "item": url})
            graph.append({"@type": "BreadcrumbList", "@id": url + "#breadcrumb", "itemListElement": crumbs})
            for hn, (ht, steps) in enumerate(howto_items(md)[:3]):
                graph.append({"@type": "HowTo", "@id": f"{url}#howto-{hn + 1}", "name": ht, "inLanguage": g["hreflang"],
                              "step": [{"@type": "HowToStep", "position": i + 1, "text": st[:300]}
                                       for i, st in enumerate(steps)]})
            faqs = faq_items(md)
            if faqs:
                graph.append({"@type": "FAQPage", "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]})
            ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)
            tags.append(f'<script type="application/ld+json">{ld}</script>')
            out = os.path.join(proj, "seo", "head", g["code"], f"{name}.html")
            os.makedirs(os.path.dirname(out), exist_ok=True)
            open(out, "w", encoding="utf-8").write("\n".join(tags) + "\n")
            src = os.path.join(proj, "content", g["code"], f"{name}.md")
            lastmod = datetime.date.fromtimestamp(os.path.getmtime(src)).isoformat() if os.path.exists(src) \
                else datetime.date.today().isoformat()   # the page's own last change, not the build day
            sitemap_urls.append((url, alts, xdef, lastmod))

    files = os.path.join(proj, "seo", "files")
    os.makedirs(files, exist_ok=True)
    open(os.path.join(files, "robots.txt"), "w").write(
        f"User-agent: *\n{'Disallow: /' if noindex else 'Allow: /'}\nDisallow: {play}\n\nSitemap: {base}/sitemap.xml\n")
    # sitemap.xml with lastmod, shown in browsers as a styled card list through CSS (XSLT no longer works in Chrome)
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<?xml-stylesheet type="text/css" href="/sitemap.css"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for url, alts, xdef, lastmod in sitemap_urls:
        sm.append(f"  <url>\n    <loc>{url}</loc>\n    <lastmod>{lastmod}</lastmod>")
        for hl, u in alts:
            sm.append(f'    <xhtml:link rel="alternate" hreflang="{hl}" href="{u}"/>')
        sm.append(f'    <xhtml:link rel="alternate" hreflang="x-default" href="{xdef}"/>')
        sm.append("  </url>")
    sm.append("</urlset>")
    open(os.path.join(files, "sitemap.xml"), "w", encoding="utf-8").write("\n".join(sm) + "\n")
    open(os.path.join(files, "sitemap.css"), "w", encoding="utf-8").write(sitemap_css(proj, site))
    router = site.get("link_router", True)
    aff = site.get("affiliate_link", "")
    if not aff.startswith("http"):
        aff = "https://example.invalid/set-affiliate-link"
    play_lines = "" if router else f"{play}  {aff}  302\n{play}/  {aff}  302\n"
    open(os.path.join(files, "_redirects"), "w").write(
        play_lines + "/index.html  /  301\n/:page.html  /:page  301\n")
    open(os.path.join(files, "_headers"), "w").write(
        "/*\n  Strict-Transport-Security: max-age=31536000; includeSubDomains\n  X-Content-Type-Options: nosniff\n"
        "  Referrer-Policy: strict-origin-when-cross-origin\n  X-Frame-Options: SAMEORIGIN\n"
        f"{play}\n  X-Robots-Tag: noindex, nofollow\n"
        "/assets/*\n  Cache-Control: public, max-age=2592000\n")
    canon_host = ("www." if site.get("www") else "") + host
    open(os.path.join(files, ".htaccess"), "w").write(f"""Options -Indexes
RewriteEngine On
# https and canonical host
RewriteCond %{{HTTPS}} off [OR]
RewriteCond %{{HTTP_HOST}} !^{re.escape(canon_host)}$ [NC]
RewriteRule ^(.*)$ https://{canon_host}/$1 [R=301,L]
{"" if router else f"# affiliate redirect{chr(10)}RewriteRule ^{play.strip('/')}/?$ {aff} [R=302,L]{chr(10)}"}# /page.html and /page/ -> /page
RewriteCond %{{THE_REQUEST}} \\s/([^.?\\s]+)\\.html[\\s?] [NC]
RewriteRule ^ /%1 [R=301,L]
RewriteCond %{{REQUEST_FILENAME}} !-d
RewriteRule ^(.+)/$ /$1 [R=301,L]
# serve clean URLs
RewriteCond %{{REQUEST_FILENAME}} !-f
RewriteCond %{{REQUEST_FILENAME}}.html -f
RewriteRule ^(.+)$ $1.html [L]
ErrorDocument 404 /404.html
<IfModule mod_headers.c>
  Header always set Strict-Transport-Security "max-age=31536000; includeSubDomains"
  Header always set X-Content-Type-Options "nosniff"
  <If "%{{REQUEST_URI}} =~ m#^{play}#">
    Header set X-Robots-Tag "noindex, nofollow"
  </If>
</IfModule>
""")
    print(f"SEO layer: {len(sitemap_urls)} page(s), files: robots.txt, sitemap.xml, _redirects, _headers, .htaccess"
          + (" | link router: /play, /go, /visit, /out are answered by the worker" if router else
             ("" if aff.startswith("https://example") is False else " | WARNING: site.json affiliate_link not set")))


if __name__ == "__main__":
    main()
