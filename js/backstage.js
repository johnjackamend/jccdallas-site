/* J Dallas Backstage Pass
   Renders the parents hub on a production page from /data/backstage-pass.json.
   Markup hooks: #bpNext, #bpMain, #bpSide, #bpShare. Weekly updates = one new object in `updates`. */
(function () {
  'use strict';
  var main = document.getElementById('bpMain'), side = document.getElementById('bpSide'), next = document.getElementById('bpNext');
  if (!main) return;
  var E = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); };
  var MON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  var DOW = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
  function d2(s) { var a = s.split('-'); return new Date(+a[0], +a[1] - 1, +a[2]); }
  function iso(d) { return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); }
  function longDate(s) { var d = d2(s); return DOW[d.getDay()] + ', ' + MON[d.getMonth()] + ' ' + d.getDate(); }
  var S = function (p) { return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + p + '</svg>'; };
  var ICON = {
    ticket: S('<path d="M3 9a2 2 0 0 0 0 6v3h18v-3a2 2 0 0 1 0-6V6H3z"/><path d="M14 6v12" stroke-dasharray="2 3"/>'),
    check: S('<path d="M5 12l5 5L20 7"/>'),
    music: S('<path d="M9 18V5l11-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="17" cy="16" r="3"/>'),
    heart: S('<path d="M12 20s-7-4.6-7-10a4 4 0 0 1 7-2.5A4 4 0 0 1 19 10c0 5.4-7 10-7 10z"/>'),
    mail: S('<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>'),
    sun: S('<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5 19 19M5 19l1.5-1.5M17.5 6.5 19 5"/>'),
    cal: S('<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>'),
    play: '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M6 4l14 8-14 8z"/></svg>'
  };

  function update(u, latest) {
    var h = '';
    if (u.note && u.note.length) {
      h += '<div class="bp-note">' + u.note.map(function (p) { return '<p>' + E(p) + '</p>'; }).join('') +
        '<p class="bp-sign"><span class="av" aria-hidden="true">AR</span><span><b>Shine Bright,</b><br>Alise Robinson</span></p></div>';
    }
    if (u.casts && u.casts.length) {
      h += '<h4>Rehearsal Highlights</h4><div class="bp-casts">' + u.casts.map(function (c) {
        return '<div class="bp-cast"><h5>' + E(c.name) + '</h5><ul>' + (c.items || []).map(function (i) { return '<li>' + E(i) + '</li>'; }).join('') + '</ul></div>';
      }).join('') + '</div>';
    }
    if ((u.videos && u.videos.length) || (u.photos && u.photos.length)) {
      h += '<h4>Photos and Video</h4>';
      if (u.videos) h += u.videos.map(function (v) {
        return '<button type="button" class="bp-video" data-yt="' + E(v.youtube) + '" aria-label="Play video: ' + E(v.title || '') + '"><img src="https://i.ytimg.com/vi/' + E(v.youtube) + '/hqdefault.jpg" alt="" loading="lazy"><span class="pl">' + ICON.play + '</span>' + (v.title ? '<span class="cap">' + E(v.title) + '</span>' : '') + '</button>';
      }).join('');
      if (u.photos && u.photos.length) h += '<div class="bp-photos">' + u.photos.map(function (p, i) {
        return '<button type="button" data-photo="' + i + '" aria-label="Open photo: ' + E(p.alt || '') + '"><img src="' + E(p.src) + '" alt="' + E(p.alt || '') + '" loading="lazy"></button>';
      }).join('') + '</div>';
    }
    if (u.practice && u.practice.length) {
      h += '<h4>Practice at Home This Week</h4><div class="related">' + u.practice.map(function (l) { return '<a href="' + E(l.href) + '" target="_blank" rel="noopener">' + E(l.label) + '</a>'; }).join('') + '</div>';
    }
    if (u.reminders && u.reminders.length) {
      h += '<h4>Reminders and Deadlines</h4><ul class="bp-rem">' + u.reminders.map(function (r) { return '<li>' + ICON.check + '<span>' + E(r) + '</span></li>'; }).join('') + '</ul>';
    }
    var head = '<span class="bp-wk">' + E(u.week || '') + '</span>' + (u.sample ? '<span class="bp-sample">Sample Content for Preview</span>' : '') +
      '<span class="bp-ttl">' + E(u.title) + '</span>' + (u.date ? '<span class="bp-date">' + E(longDate(u.date)) + '</span>' : '');
    if (latest) {
      return '<article class="bp-update latest" id="' + E(u.id) + '" data-u="' + E(u.id) + '"><header><div class="bp-latest-tag">Latest Update</div><div class="bp-uhead">' + head + '</div>' +
        (u.theme ? '<p class="bp-theme">' + E(u.theme) + '</p>' : '') + '</header><div class="bp-body">' + h + '</div></article>';
    }
    return '<details class="bp-update" id="' + E(u.id) + '" data-u="' + E(u.id) + '"><summary><span class="bp-uhead">' + head + '</span></summary>' +
      '<div class="bp-body">' + (u.theme ? '<p class="bp-theme">' + E(u.theme) + '</p>' : '') + h + '</div></details>';
  }

  var dlg;
  function lightbox(html) {
    if (!dlg) {
      dlg = document.createElement('dialog'); dlg.className = 'jd-dialog bp-lb';
      dlg.innerHTML = '<div class="in"></div><button class="x" aria-label="Close">&times;</button>';
      document.body.appendChild(dlg);
      dlg.querySelector('.x').addEventListener('click', function () { dlg.close(); });
      dlg.addEventListener('click', function (e) { if (e.target === dlg) dlg.close(); });
      dlg.addEventListener('close', function () { dlg.querySelector('.in').innerHTML = ''; });
    }
    dlg.querySelector('.in').innerHTML = html;
    if (dlg.showModal) dlg.showModal(); else dlg.setAttribute('open', '');
  }

  fetch('/data/backstage-pass.json', { cache: 'no-cache' }).then(function (r) { return r.json(); }).then(function (D) {
    var today = iso(new Date());

    /* Next Up: the next three key dates */
    var up = (D.keyDates || []).filter(function (k) { return k.date >= today; }).slice(0, 3);
    if (next) {
      next.innerHTML = up.length ? '<h3>Next Up</h3><ol>' + up.map(function (k) {
        var d = d2(k.date);
        return '<li><span class="d"><b>' + d.getDate() + '</b>' + MON[d.getMonth()].slice(0, 3) + '</span><span class="t"><b>' + E(k.label) + '</b>' +
          '<small>' + E(DOW[d.getDay()]) + (k.cast ? ' · ' + E(k.cast) : '') + (k.detail ? ' · ' + E(k.detail) : '') + '</small></span></li>';
      }).join('') + '</ol>' : '';
      next.hidden = !up.length;
    }

    /* Updates: newest first; first one open, the rest collapsed */
    var ups = D.updates || [];
    main.innerHTML = ups.length ? update(ups[0], true) +
      (ups.length > 1 ? '<h3 class="bp-earlier">Earlier Updates</h3>' + ups.slice(1).map(function (u) { return update(u, false); }).join('') : '')
      : '<div class="pempty">The first update posts after our first rehearsal on Sunday, January 24.</div>';

    /* Always-here cards */
    side.innerHTML = '<h3>Always Here</h3>' + (D.always || []).map(function (c) {
      return '<div class="bp-card" id="bp-' + E(c.id) + '"><h4><span class="ic">' + (ICON[c.icon] || ICON.check) + '</span>' + E(c.title) + '</h4>' +
        (c.body ? '<p>' + E(c.body) + '</p>' : '') +
        (c.list ? '<ul>' + c.list.map(function (i) { return '<li>' + E(i) + '</li>'; }).join('') + '</ul>' : '') +
        (c.links && c.links.length ? '<div class="lk">' + c.links.map(function (l) { return '<a href="' + E(l.href) + '"' + (/^https?:/.test(l.href) ? ' target="_blank" rel="noopener"' : '') + '>' + E(l.label) + '</a>'; }).join('') + '</div>' : '') + '</div>';
    }).join('');

    /* media */
    main.addEventListener('click', function (e) {
      var v = e.target.closest('[data-yt]');
      if (v) { lightbox('<div class="bp-frame"><iframe src="https://www.youtube-nocookie.com/embed/' + encodeURIComponent(v.getAttribute('data-yt')) + '?autoplay=1&rel=0" title="Video" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe></div>'); return; }
      var p = e.target.closest('[data-photo]');
      if (p) {
        var id = p.closest('[data-u]').getAttribute('data-u'), u = ups.filter(function (x) { return x.id === id; })[0]; if (!u) return;
        var i = +p.getAttribute('data-photo');
        var show = function () {
          var ph = u.photos[i];
          lightbox('<img class="bp-big" src="' + E(ph.src) + '" alt="' + E(ph.alt || '') + '">' +
            (u.photos.length > 1 ? '<div class="bp-nav"><button type="button" data-step="-1" aria-label="Previous photo">&#8249;</button><span>' + (i + 1) + ' of ' + u.photos.length + '</span><button type="button" data-step="1" aria-label="Next photo">&#8250;</button></div>' : ''));
          dlg.querySelectorAll('[data-step]').forEach(function (b) { b.addEventListener('click', function () { i = (i + +b.getAttribute('data-step') + u.photos.length) % u.photos.length; show(); }); });
        };
        show();
      }
    });

    /* deep links: /arts/aladdin#week-3 opens that week */
    function openHash() {
      var el = location.hash && document.getElementById(location.hash.slice(1));
      if (el && el.tagName === 'DETAILS' && main.contains(el)) { el.open = true; el.scrollIntoView({ block: 'start' }); }
    }
    openHash(); window.addEventListener('hashchange', openHash);
  }).catch(function () {
    main.innerHTML = '<div class="pempty">Updates are loading slowly. Please refresh the page.</div>';
  });

  var share = document.getElementById('bpShare');
  if (share) share.addEventListener('click', function () {
    var url = location.origin + location.pathname.replace(/\/$/, '') + '#backstage', t = share.textContent;
    var done = function () { share.textContent = 'Link Copied'; setTimeout(function () { share.textContent = t; }, 1800); };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(url).then(done, function () { share.textContent = url; });
    else share.textContent = url;
  });
})();
