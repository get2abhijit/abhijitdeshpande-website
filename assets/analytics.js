// Optional visit counting. OFF until a GoatCounter site code is set below.
//
// What it does when switched on: for each page view it sends one small image request to
// https://<code>.goatcounter.com/count with the page path, the page title, the site you came
// from (address only, no query string), your screen size and, for automated browsers, a bot flag.
// No cookies, no localStorage, and no script is loaded from a third party.
//
// It can also show the site's total visitor count in the footer (SHOW_TOTAL below). That needs the
// GoatCounter setting "Allow adding visitor counts on your website" (off by default); until it is on,
// nothing is shown. The count is public and GoatCounter caches it for up to four hours.
//
// What it never does: run on localhost or any host not listed below, count visitors whose browser
// sends Do Not Track or Global Privacy Control, or send query strings (?utm=... and similar).
//
// To switch on:  1. create a free site at https://www.goatcounter.com
//                2. put its code (the part before .goatcounter.com) between the quotes below
//                3. push to main. To switch off again, empty the quotes.
(function () {
  'use strict';

  var CODE = 'abhijitdeshpande';
  var HOSTS = ['abhijitdeshpande.in', 'www.abhijitdeshpande.in'];
  var SHOW_TOTAL = true;

  if (!CODE || !/^[a-z0-9][a-z0-9-]*$/i.test(CODE)) return;

  var body = document.body;
  var R = body.getAttribute('data-root') || '';
  var PAGE = body.getAttribute('data-page') || '';

  // Disclosure: notes marked data-if-counting are shown only while counting is configured,
  // so the privacy text on the page is true whenever it is visible.
  Array.prototype.forEach.call(document.querySelectorAll('[data-if-counting]'), function (el) { el.hidden = false; });
  var links = document.querySelector('.footer-links');
  if (links) {
    var a = document.createElement('a');
    a.href = R + 'about.html#privacy';
    a.textContent = 'Privacy';
    links.appendChild(a);
  }

  // Count only the real site, never a local preview or a staging copy.
  if (HOSTS.indexOf(location.hostname) === -1) return;

  // Honour browser privacy signals.
  var nav = navigator;
  if (nav.doNotTrack === '1' || window.doNotTrack === '1' || nav.msDoNotTrack === '1') return;
  if (nav.globalPrivacyControl === true) return;

  var path = location.pathname.replace(/index\.html$/, '') || '/';
  var title = document.title;
  if (PAGE === '404.html') {            // keep each broken address visible as its own row
    path = '/404' + path;
    title = 'Page not found';
  }

  var referrer = '';
  try {
    if (document.referrer) {
      var u = new URL(document.referrer);
      if (u.hostname !== location.hostname) referrer = u.origin + u.pathname;
    }
  } catch (e) { /* no referrer */ }

  var s = window.screen || {};
  var params = [
    ['p', path.slice(0, 500)],
    ['t', title.slice(0, 200)],
    ['s', [s.width || 0, s.height || 0, window.devicePixelRatio || 1].join(',')],
    ['rnd', Math.random().toString(36).slice(2)]
  ];
  if (referrer) params.push(['r', referrer.slice(0, 500)]);
  if (nav.webdriver) params.push(['b', '153']);   // 153 = generic WebDriver, GoatCounter's bot flag

  var img = new Image(1, 1);
  img.referrerPolicy = 'no-referrer';
  img.alt = '';
  img.src = 'https://' + CODE + '.goatcounter.com/count?' + params.map(function (kv) {
    return kv[0] + '=' + encodeURIComponent(kv[1]);
  }).join('&');

  // Public visitor total in the footer. Silent on any failure (setting off, offline, odd reply).
  if (SHOW_TOTAL && links && window.fetch) {
    fetch('https://' + CODE + '.goatcounter.com/counter/TOTAL.json', { credentials: 'omit', referrerPolicy: 'no-referrer' })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) {
        var n = d && typeof d.count === 'string' ? d.count.trim() : '';
        if (!/^[0-9][0-9,.\u00a0 ]*$/.test(n) || n === '0') return;
        var span = document.createElement('span');
        span.className = 'visit-total';
        span.textContent = n + ' visitors';
        links.parentNode.insertBefore(span, links);
        Array.prototype.forEach.call(document.querySelectorAll('[data-if-total]'), function (el) { el.hidden = false; });
      })
      .catch(function () { /* show nothing */ });
  }
})();
