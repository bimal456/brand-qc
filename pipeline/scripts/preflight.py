#!/usr/bin/env python3
"""Step 0 readiness check: run before any step of the pipeline, on every account and every session.

Usage:
  python3 pipeline/scripts/preflight.py <project>                      # local checks only
  python3 pipeline/scripts/preflight.py <project> --tool chrome=ok --tool chatgpt=ok \
          --tool dataforseo=ok --tool gconsole=missing                 # record the tool checks

Local checks (done by this script): repo complete and up to date, Python packages, scripts compile,
Playwright Chromium installed.
Tool checks (done by the orchestrator with one real call each, then recorded here with --tool):
  chrome      Claude in Chrome answers (tabs_context_mcp)
  chatgpt     chatgpt.com opens signed in, in that Chrome (needed for generated images)
  dataforseo  DataForSEO answers (a small call, e.g. serp/google/locations or one live SERP)
  gconsole    gConsole MCP answers (ListCloudflareAccounts); only needed for Step 7 deploy

Writes <project>/preflight.json. Exit 0 = ready, 1 = something missing (the pipeline must not start).
"""
import datetime, importlib, json, os, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NEEDED_FILES = ["brand_qc.py", "browser_qc.js", "pipeline/scripts/build.py", "pipeline/scripts/content_check.py",
                "pipeline/scripts/seo_build.py", "pipeline/scripts/make_images.py", "pipeline/scripts/qc_route.py",
                "pipeline/design-starter/theme.json"] + \
               [f"pipeline/skills/{s}/SKILL.md" for s in ("brand-intake", "serp-architect", "content-writer", "humanize-pass",
                                                          "site-designer", "seo-optimizer", "site-deployer")]
PACKAGES = {"bs4": "beautifulsoup4", "lxml": "lxml", "PIL": "pillow", "markdown": "markdown", "playwright": "playwright"}
TOOLS = {  # tool: (needed for, required before Step 1)
    "chrome": ("brand facts, brand screenshots, ChatGPT images", True),
    "chatgpt": ("generated images (hero and section art)", True),
    "dataforseo": ("SERP analysis for outlines", True),
    "gconsole": ("Step 7 deploy", False),
}


def local_checks():
    out = []
    miss = [f for f in NEEDED_FILES if not os.path.exists(os.path.join(REPO, f))]
    out.append(("repo files", not miss, "missing: " + ", ".join(miss) if miss else REPO))
    try:
        head = subprocess.run(["git", "-C", REPO, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
        subprocess.run(["git", "-C", REPO, "fetch", "-q", "origin"], capture_output=True, timeout=30)
        behind = subprocess.run(["git", "-C", REPO, "rev-list", "--count", "HEAD..@{u}"], capture_output=True, text=True).stdout.strip()
        ok = behind in ("", "0")
        out.append(("repo up to date", ok, f"at {head}" + ("" if ok else f", {behind} commit(s) behind: git -C {REPO} pull")))
    except Exception as e:  # not a git checkout (zip) is allowed, but say so
        out.append(("repo up to date", True, f"not checked ({e.__class__.__name__})"))
    bad = []
    for mod, pkg in PACKAGES.items():
        try:
            importlib.import_module(mod)
        except Exception:
            bad.append(pkg)
    out.append(("python packages", not bad, "pip install --break-system-packages " + " ".join(bad) if bad else "ok"))
    broken = []
    for f in os.listdir(os.path.join(REPO, "pipeline", "scripts")):
        if f.endswith(".py"):
            try:
                fp = os.path.join(REPO, "pipeline", "scripts", f)
                compile(open(fp, encoding="utf-8").read(), fp, "exec")
            except Exception:
                broken.append(f)
    out.append(("scripts compile", not broken, ", ".join(broken) or "ok"))
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            p.chromium.launch().close()
        out.append(("playwright chromium", True, "ok"))
    except Exception:
        out.append(("playwright chromium", False, "python3 -m playwright install chromium"))
    return out


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    proj = os.path.abspath(sys.argv[1])
    os.makedirs(proj, exist_ok=True)
    path = os.path.join(proj, "preflight.json")
    prev = json.load(open(path)) if os.path.exists(path) else {}
    tools = dict(prev.get("tools", {}))
    args = sys.argv[2:]
    for i, a in enumerate(args):
        if a == "--tool" and i + 1 < len(args) and "=" in args[i + 1]:
            k, v = args[i + 1].split("=", 1)
            tools[k.strip()] = v.strip()
    local = local_checks()
    print("Step 0 readiness check")
    ready = True
    for name, ok, note in local:
        print(f"  {'OK  ' if ok else 'MISS'} {name}: {note}")
        ready &= ok
    for t, (why, required) in TOOLS.items():
        st = tools.get(t, "not checked")
        ok = st == "ok"
        tag = "OK  " if ok else ("MISS" if required else "LATER")
        print(f"  {tag} {t} ({why}): {st}")
        if required and not ok:
            ready = False
    json.dump({"checked": datetime.date.today().isoformat(), "ready": ready, "tools": tools,
               "local": {n: {"ok": o, "note": m} for n, o, m in local}}, open(path, "w"), indent=2)
    print("READY: start Step 1." if ready else
          "NOT READY: stop and tell the user exactly what to connect or install (lines marked MISS). "
          "Do not start the pipeline and do not work around a missing tool.")
    sys.exit(0 if ready else 1)


if __name__ == "__main__":
    main()
