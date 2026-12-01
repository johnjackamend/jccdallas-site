#!/usr/bin/env python3
"""Expired-content sweep for jccdallas.org.

Removes things that have passed their end date from the SOURCE (the browser already hides most
of them client-side; this keeps the repo, sitemap, nav and search index clean).

    python3 tools/expire.py            # apply
    python3 tools/expire.py --dry-run  # report only
    python3 tools/expire.py --today 2026-12-01

What counts as expired (all dates are calendar days, local to Dallas; a thing is removed the day
AFTER its last day):

1. Programs/events in data/programs.json whose last scheduled date (sch + sessions[].sch) is
   before today, unless "ongoing": true or "evergreen": true. Entries with no dates are left alone.
   Expired entries move to data/programs-archive.json (so a yearly event can be copied back next
   season). Past sessions inside a still-live program are pruned too when their end is explicit
   (weekly/span/dates, or a "once" date on a program that has its own sch). Then
   tools/sync_programs.py refreshes the inline copies in index.html and events/index.html.

2. Homepage hero slides in index.html carrying data-until="<ISO datetime>" once that moment has
   passed, and slides whose button links to a page expired in step 4. aria-labels are renumbered.

3. Nav items (every page's JD_NAV config) carrying until:"YYYY-MM-DD" once that day has passed,
   and items linking to a page expired in step 4. The utility-bar `now:{...}` entry works the
   same way and becomes now:null. Dangling commas are fixed.

4. Pages whose index.html carries <meta name="jd-until" content="YYYY-MM-DD"> once that day has
   passed. The folder is git rm'd, a 301 to the page's <meta name="jd-redirect" content="/..."> (or /)
   is appended under the "Expired pages" section of _redirects, and its sitemap.xml entry removed.
   Any other href="/<slug>" left in HTML is reported for a human to tidy.

Exit code 0 = ran; stdout ends with a line "CHANGES: n" (n=0 means nothing to do).
"""
import argparse, datetime, json, os, re, subprocess, sys, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

ap = argparse.ArgumentParser()
ap.add_argument("--dry-run", action="store_true")
ap.add_argument("--today", help="YYYY-MM-DD (default: today in America/Chicago)")
args = ap.parse_args()

if args.today:
    TODAY = datetime.date.fromisoformat(args.today)
else:
    try:
        from zoneinfo import ZoneInfo
        TODAY = datetime.datetime.now(ZoneInfo("America/Chicago")).date()
    except Exception:
        TODAY = datetime.date.today()
ISO = TODAY.isoformat()
DRY = args.dry_run
changes = 0
report = []

def log(msg):
    report.append(msg); print(msg)

def rd(p): return open(p, encoding="utf-8").read()
def wr(p, s):
    global changes
    changes += 1
    if not DRY: open(p, "w", encoding="utf-8").write(s)

def is_past_day(s):
    """s = YYYY-MM-DD; expired once today is after that day."""
    try: return datetime.date.fromisoformat(s[:10]) < TODAY
    except ValueError: return False

# ---------------------------------------------------------------- 1. programs.json
def rule_last(r):
    if r.get("k") == "once": return r.get("s")
    if r.get("k") == "dates": return max(r.get("list") or [None]) if r.get("list") else None
    return r.get("e")

def prog_last(p):
    L = [rule_last(r) for r in p.get("sch", [])]
    L += [rule_last(s["sch"]) for s in p.get("sessions", []) if s.get("sch")]
    L = [x for x in L if x]
    return max(L) if L else None

def expired_prog(p):
    if p.get("ongoing") or p.get("evergreen"): return False
    l = prog_last(p)
    return bool(l) and is_past_day(l)

PJ = "data/programs.json"; AJ = "data/programs-archive.json"
raw = rd(PJ); D = json.loads(raw)
archive = json.load(open(AJ, encoding="utf-8")) if os.path.exists(AJ) else {"note": "Entries moved out of programs.json by tools/expire.py after their last date. Copy one back and give it new dates to reuse it.", "P": []}
keep, moved, pruned = [], [], []
for p in D["P"]:
    if expired_prog(p):
        moved.append(p); continue
    if p.get("sessions") and not p.get("ongoing") and not p.get("evergreen"):
        live = []
        for s in p["sessions"]:
            sc = s.get("sch") or {}
            l = rule_last(sc) if sc else None
            # A "once" date on a session is sometimes just the session's START date (imported
            # fall/spring class rosters), so only trust it when the program itself has a schedule.
            trusted = sc.get("k") in ("weekly", "span", "dates") or (sc.get("k") == "once" and p.get("sch"))
            if l and trusted and is_past_day(l):
                pruned.append((p, s))
            else:
                live.append(s)
        if len(live) != len(p["sessions"]):
            p = dict(p); p["sessions"] = live
    keep.append(p)
if moved or pruned:
    for p in moved:
        log(f"program archived: #{p['id']} {p['t']} (last {prog_last(p)})")
        archive["P"].append(dict(p, archivedOn=ISO))
    for p, s in pruned:
        log(f"session pruned: #{p['id']} {p['t']} — {s.get('label','')} (last {rule_last(s['sch'])})")
        archive.setdefault("sessions", []).append({"programId": p["id"], "program": p["t"], "archivedOn": ISO, "session": s})
    D["P"] = keep
    wr(PJ, json.dumps(D, ensure_ascii=False, indent=1) + ("\n" if raw.endswith("\n") else ""))
    wr(AJ, json.dumps(archive, ensure_ascii=False, indent=1) + "\n")
    if not DRY:
        subprocess.run([sys.executable, "tools/sync_programs.py"], check=True)
    else:
        log("(dry run) would run tools/sync_programs.py")

# ---------------------------------------------------------------- 4a. find expired pages first (other steps reference them)
expired_pages = []  # (slug like "/cyber", folder, redirect target)
for f in glob.glob("**/index.html", recursive=True):
    s = rd(f)
    m = re.search(r'<meta\s+name="jd-until"\s+content="([^"]+)"', s)
    if not m or not is_past_day(m.group(1)): continue
    folder = os.path.dirname(f)
    if not folder: continue  # never the homepage
    tgt = re.search(r'<meta\s+name="jd-redirect"\s+content="([^"]+)"', s)
    expired_pages.append(("/" + folder.strip("/"), folder, tgt.group(1) if tgt else "/"))

def links_expired(href):
    h = (href or "").split("#")[0].split("?")[0].rstrip("/")
    return any(h == slug or h.startswith(slug + "/") for slug, _, _ in expired_pages)

# ---------------------------------------------------------------- 2. hero slides
s = rd("index.html")
slides = list(re.finditer(r'\n[ \t]*<div class="slide[^"]*"[^>]*>.*?\n[ \t]*</div>\n(?=\s*(?:<div class="slide|</div>|<!--))', s, re.S))
drop = []
for m in slides:
    blk = m.group(0)
    du = re.search(r'data-until="([^"]+)"', blk)
    why = None
    if du:
        try:
            t = datetime.datetime.fromisoformat(du.group(1))
            now = datetime.datetime.now(t.tzinfo) if t.tzinfo else datetime.datetime.now()
            if now >= t: why = f"data-until {du.group(1)}"
        except ValueError:
            pass
    if not why:
        a = re.search(r'<a class="btn" href="([^"]+)"', blk)
        if a and links_expired(a.group(1)): why = f"links to expired page {a.group(1)}"
    if why:
        h1 = re.search(r"<h1>(.*?)</h1>", blk, re.S)
        drop.append((m, why, h1.group(1).strip() if h1 else "?"))
if drop:
    for m, why, title in reversed(drop):
        log(f"hero slide removed: {title} ({why})")
        s = s[:m.start()] + "\n" + s[m.end():]
    # renumber
    labels = list(re.finditer(r'(<div class="slide[^"]*"[^>]*aria-label=")(\d+) of (\d+)(")', s))
    n = len(labels)
    for i, m in reversed(list(enumerate(labels, 1))):
        s = s[:m.start()] + f'{m.group(1)}{i} of {n}{m.group(4)}' + s[m.end():]
    if "is-on" not in s.split('<section class="hero"')[1].split("</section>")[0]:
        s = s.replace('<div class="slide"', '<div class="slide is-on"', 1)
    wr("index.html", s)

# ---------------------------------------------------------------- 3. nav items
ITEM = re.compile(r'\n[ \t]*\{label:"[^"\n]*",\s*href:"([^"\n]*)"[^\n]*?\}(,?)[ \t]*(?=\n)')
def nav_until(line):
    m = re.search(r'until:"(\d{4}-\d{2}-\d{2})"', line)
    return m.group(1) if m else None
nav_files = [f for f in glob.glob("**/*.html", recursive=True) if "var JD_NAV" in rd(f)]
nav_removed = {}
for f in nav_files:
    s = rd(f); orig = s
    # utility bar `now:{...}`
    m = re.search(r'\n([ \t]*)now:\{label:"([^"]*)",\s*href:"([^"]*)"[^\n]*\}(,?)[ \t]*(?=\n)', s)
    if m:
        u = nav_until(m.group(0))
        if (u and is_past_day(u)) or links_expired(m.group(3)):
            s = s[:m.start()] + f"\n{m.group(1)}now:null{m.group(4)}" + s[m.end():]
            nav_removed.setdefault("utility bar: " + m.group(2), 0); nav_removed["utility bar: " + m.group(2)] += 1
    # menu items
    out = []; pos = 0
    for m in ITEM.finditer(s):
        line = m.group(0); u = nav_until(line)
        if (u and is_past_day(u)) or links_expired(m.group(1)):
            label = re.search(r'label:"([^"]*)"', line).group(1)
            nav_removed.setdefault("nav: " + label, 0); nav_removed["nav: " + label] += 1
            out.append(s[pos:m.start()]); pos = m.end()
    out.append(s[pos:]); s = "".join(out)
    if s != orig:
        s = re.sub(r"\},([ \t]*\n\s*)\]", r"}\1]", s)  # dangling comma before ]
        wr(f, s)
for k, n in nav_removed.items():
    log(f"{k} removed from {n} page(s)")

# ---------------------------------------------------------------- 4b. retire expired pages
if expired_pages:
    r = rd("_redirects")
    hdr = "# --- Expired pages (auto-added by tools/expire.py) ---"
    if hdr not in r:
        r = r.rstrip("\n") + "\n\n" + hdr + "\n"
    for slug, folder, tgt in expired_pages:
        log(f"page retired: {slug} -> {tgt} (folder {folder}/)")
        lines = f"{slug}  {tgt}  301\n{slug}/*  {tgt}  301\n"
        if lines not in r:
            i = r.index(hdr) + len(hdr) + 1
            r = r[:i] + lines + r[i:]
        if not DRY:
            subprocess.run(["git", "rm", "-r", "-q", folder], check=True)
    wr("_redirects", r)
    sm = rd("sitemap.xml"); sm0 = sm
    for slug, _, _ in expired_pages:
        sm = re.sub(r'<url><loc>https://www\.jccdallas\.org' + re.escape(slug) + r'/?</loc>.*?</url>\n?', "", sm)
    if sm != sm0: wr("sitemap.xml", sm)
    # leftovers for a human
    for slug, _, _ in expired_pages:
        out = subprocess.run(["grep", "-rln", "--include=*.html", f'href="{slug}', "."], capture_output=True, text=True).stdout.split()
        out = [o for o in out if not o.startswith("./" + folder)]
        if out:
            log(f"NEEDS A HUMAN: links to {slug} still in: {', '.join(out)}")

if not report: print("nothing expired today")
print(f"CHANGES: {changes}")
