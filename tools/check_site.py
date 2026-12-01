#!/usr/bin/env python3
"""Quick health check before pushing:  python3 tools/check_site.py
- every JD_NAV config script parses (node --check)
- data/programs.json is valid and the inline copies in index.html / events/index.html match it
- / and /events/ render in headless Chromium with no JS errors; the homepage has >= 1 hero slide
- no HTML still links to a path retired under the "Expired pages" section of _redirects
Exits non-zero on the first failure."""
import glob, json, os, re, subprocess, sys, tempfile, socket, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
def rd(p): return open(p, encoding="utf-8").read()
fails = []

# 1. nav scripts
tmp = tempfile.mkdtemp()
n = 0
for f in glob.glob("**/*.html", recursive=True):
    s = rd(f)
    if "var JD_NAV" not in s: continue
    for m in re.finditer(r"<script[^>]*>(.*?)</script>", s, re.S):
        if "var JD_NAV" in m.group(1):
            js = os.path.join(tmp, f.replace("/", "__") + ".js")
            open(js, "w", encoding="utf-8").write(m.group(1))
            r = subprocess.run(["node", "--check", js], capture_output=True, text=True)
            n += 1
            if r.returncode: fails.append(f"nav script in {f}: {r.stderr.strip()[:300]}")
print(f"nav scripts checked: {n}")

# 2. programs.json vs inline copies
try:
    D = json.load(open("data/programs.json", encoding="utf-8"))
    live = dict(D); live["P"] = [p for p in D["P"] if not p.get("pre")]
    def inline(path, marker):
        s = rd(path); i = s.index(marker); j = s.index(";\n", i); return s[i + len(marker):j]
    if inline("index.html", "var P=") != json.dumps(live["P"], ensure_ascii=False): fails.append("index.html var P= is out of sync with data/programs.json (run tools/sync_programs.py)")
    if inline("events/index.html", "var DATA=") != json.dumps(live, ensure_ascii=False): fails.append("events/index.html var DATA= is out of sync with data/programs.json (run tools/sync_programs.py)")
    print(f"programs.json ok: {len(D['P'])} entries")
except Exception as e:
    fails.append(f"programs.json: {e}")

# 3. retired-path links
r = rd("_redirects")
sec = r.split("# --- Expired pages (auto-added by tools/expire.py) ---")
if len(sec) > 1:
    retired = [l.split()[0] for l in sec[1].splitlines() if l.strip() and not l.startswith("#") and not l.split()[0].endswith("/*")]
    for slug in retired:
        out = subprocess.run(["grep", "-rl", "--include=*.html", f'href="{slug}', "."], capture_output=True, text=True).stdout.split()
        if out: fails.append(f"links to retired page {slug} remain in: {', '.join(out[:10])}")
    print(f"retired paths checked: {len(retired)}")

# 4. render
def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p
port = free_port()
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
js = r"""
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const out = {};
  for (const path of ['/', '/events/']) {
    const p = await b.newPage(); const errs = [];
    p.on('pageerror', e => errs.push(e.message));
    await p.goto('http://127.0.0.1:PORT' + path, { waitUntil: 'load' }); await p.waitForTimeout(1200);
    out[path] = { errs, slides: await p.$$eval('#hero .slide', e => e.length), on: await p.$$eval('#hero .slide.is-on', e => e.length), cards: await p.$$eval('article', e => e.length) };
    await p.close();
  }
  await b.close(); console.log(JSON.stringify(out));
})().catch(e => { console.log(JSON.stringify({ fatal: String(e) })); });
""".replace("PORT", str(port))
pw = os.path.join(tmp, "pw.js"); open(pw, "w").write(js)
try:
    res = subprocess.run(["node", pw], capture_output=True, text=True, timeout=120).stdout.strip().splitlines()
    out = json.loads(res[-1]) if res else {"fatal": "no output"}
finally:
    srv.terminate()
if "fatal" in out:
    fails.append(f"render check could not run: {out['fatal'][:300]}")
else:
    for path, o in out.items():
        if o["errs"]: fails.append(f"{path} JS errors: {o['errs'][:3]}")
    if out["/"]["slides"] < 1 or out["/"]["on"] != 1: fails.append(f"homepage hero: {out['/']['slides']} slides, {out['/']['on']} active")
    if out["/events/"]["cards"] < 10: fails.append(f"/events/ rendered only {out['/events/']['cards']} cards")
    print("render:", json.dumps(out))

if fails:
    print("\nFAILED:"); [print(" -", f) for f in fails]; sys.exit(1)
print("ALL CHECKS PASSED")
