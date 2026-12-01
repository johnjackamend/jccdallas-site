# jccdallas.org

Static site for the Aaron Family JCC of Dallas, hosted on Netlify. Pushes to `main` deploy automatically.

- Pages: one folder per URL with an `index.html`
- Programs and events: `data/programs.json` (feeds /events, the homepage, and the site-wide search band)
- J Collective posts: `data/blog.json` plus a page per post under `j-collective/`
- Redirects: `_redirects` (Netlify format); headers: `_headers`
- Staff portal: `/staff-portal/`, content managed in a Google Sheet (see Claude Project notes)
- Images: Webflow CDN (`cdn.prod.website-files.com`, kept alive on the free Webflow plan) and `jdallas-assets.netlify.app`

## Expiring content

Anything with an end date should carry it in the source, so the nightly sweep (`python3 tools/expire.py`, run by a scheduled Claude task every morning) can remove it the day after it ends. The browser already hides most dated things client-side; the sweep keeps the repo, nav, sitemap and search clean.

- Programs/events: dates in `data/programs.json` (`sch`, `sessions[].sch`). Past entries move to `data/programs-archive.json` (copy one back for next season). `"ongoing": true` or `"evergreen": true` never expires; entries with no dates are left alone.
- Homepage hero slide: `data-until="2026-12-11T00:00:00-06:00"` on the `<div class="slide">`.
- Nav link (JD_NAV in every page, keep them identical): `until:"2027-03-11"` on the item; the utility-bar `now:{...}` takes it too.
- Temporary page: `<meta name="jd-until" content="2026-11-30">` plus optional `<meta name="jd-redirect" content="/membership">` (default `/`) in its `index.html`. The folder is removed, a 301 added to `_redirects`, the sitemap entry dropped, and nav items/hero slides pointing at it removed.
- `python3 tools/expire.py --dry-run` previews; `python3 tools/check_site.py` is the pre-push health check (nav scripts parse, data in sync, / and /events render).
