/* Annual Campaign donor recognition.
   Source: a published Google Sheet (CSV) the Development team edits. Columns: Tier, Name, Notes.
   Falls back to /data/donors-2026.csv (a committed snapshot) if the sheet can't be fetched.
   Tiers render in the order they first appear in the sheet; names render in sheet order. */
(function () {
  var el = document.getElementById('acDonors');
  if (!el) return;
  var SHEET = el.getAttribute('data-sheet') || '';
  var FALLBACK = el.getAttribute('data-fallback') || '/data/donors-2026.csv';
  var OPEN = +(el.getAttribute('data-open') || 2);

  function E(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function parseCsv(t) {
    var rows = [], row = [], cell = '', q = false;
    if (t.charCodeAt(0) === 0xFEFF) t = t.slice(1);
    for (var i = 0; i < t.length; i++) {
      var c = t[i];
      if (q) { if (c === '"') { if (t[i + 1] === '"') { cell += '"'; i++; } else q = false; } else cell += c; }
      else if (c === '"') q = true;
      else if (c === ',') { row.push(cell); cell = ''; }
      else if (c === '\n' || c === '\r') { if (c === '\r' && t[i + 1] === '\n') i++; row.push(cell); rows.push(row); row = []; cell = ''; }
      else cell += c;
    }
    if (cell || row.length) { row.push(cell); rows.push(row); }
    if (!rows.length) return [];
    var head = rows.shift().map(function (h) { return h.trim().toLowerCase(); });
    return rows.map(function (r) { var o = {}; head.forEach(function (h, k) { o[h] = (r[k] || '').trim(); }); return o; })
      .filter(function (o) { return o.name && o.tier; });
  }
  function get(url) { return fetch(url, { cache: 'no-cache' }).then(function (r) { if (!r.ok) throw 0; return r.text(); }).then(parseCsv).then(function (rows) { if (!rows.length) throw 0; return rows; }); }
  function load() { return (SHEET ? get(SHEET).catch(function () { return get(FALLBACK); }) : get(FALLBACK)).catch(function () { return []; }); }

  function group(rows) {
    var out = [], map = {};
    rows.forEach(function (r) { var t = r.tier; if (!map[t]) { map[t] = { tier: t, names: [] }; out.push(map[t]); } map[t].names.push(r); });
    return out;
  }
  function render(rows) {
    var tiers = group(rows);
    if (!tiers.length) { el.innerHTML = '<p class="acd-empty">Our donor list is being updated. Please check back soon.</p>'; return; }
    var h = '<div class="acd-tools"><label class="acd-search"><span class="sr-only">Search donors</span><input type="search" id="acdQ" placeholder="Search by name" autocomplete="off"></label><p class="acd-count" id="acdCount" aria-live="polite"></p></div>';
    tiers.forEach(function (t, i) {
      h += '<details class="acd-tier"' + (i < OPEN ? ' open' : '') + '><summary><span class="acd-tname">' + E(t.tier) + '</span><span class="acd-n">' + t.names.length + '</span></summary><ul class="acd-list">' +
        t.names.map(function (r) { return '<li data-k="' + E(r.name.toLowerCase()) + '">' + E(r.name) + (r.notes ? ' <small>' + E(r.notes) + '</small>' : '') + '</li>'; }).join('') + '</ul></details>';
    });
    el.innerHTML = h;
    var total = rows.length, count = document.getElementById('acdCount');
    count.textContent = total + ' donors';
    var q = document.getElementById('acdQ'), lis = [].slice.call(el.querySelectorAll('.acd-list li')), dets = [].slice.call(el.querySelectorAll('.acd-tier'));
    q.addEventListener('input', function () {
      var v = q.value.trim().toLowerCase(), n = 0;
      lis.forEach(function (li) { var on = !v || li.getAttribute('data-k').indexOf(v) > -1; li.hidden = !on; if (on) n++; });
      dets.forEach(function (d, i) {
        var vis = d.querySelectorAll('li:not([hidden])').length;
        d.hidden = v && !vis; if (v) d.open = true; else d.open = i < OPEN;
      });
      count.textContent = v ? n + ' of ' + total + ' donors' : total + ' donors';
    });
  }
  load().then(render);
})();
