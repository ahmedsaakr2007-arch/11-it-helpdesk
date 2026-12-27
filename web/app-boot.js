/* ServeDesk web app, last part: the router for the gate, the employee portal and the IT console. */
(function () {
  'use strict';
  function foot(mount) {
    var f = document.createElement('footer');
    f.className = 'appfoot no-print';
    var a = document.createElement('a');
    a.href = '/';
    a.textContent = 'ServeDesk';
    f.appendChild(a);
    f.appendChild(document.createTextNode(' \u00B7 ' + new Date().getFullYear()));
    mount.appendChild(f);
    if (window.MutationObserver) {
      new MutationObserver(function () {
        if (f.parentNode === mount && mount.lastChild !== f) mount.appendChild(f);
      }).observe(mount, {childList: true});
    }
  }

  var SD = window.SD, shellMode = '';
  function root() { return document.getElementById('root'); }
  function parts() { return (location.hash || '').replace(/^#\/?/, '').split('/'); }
  function route() {
    var p = parts(), r = root();
    if (p[0] === 'gate' || (!p[0] && !localStorage.getItem('sd_mode')) || !SD.user()) { shellMode = ''; SD.gate(r); return; }
    if (!p[0]) { var m = localStorage.getItem('sd_mode'); location.hash = '#/' + (m === 'p' ? 'p/home' : m === 'm' ? 'a/dashboard' : 'a/workspace'); return; }
    var mode = p[0] === 'a' ? 'a' : 'p';
    if (shellMode !== mode) { shellMode = mode; if (mode === 'a') SD.shellA(r); else SD.shellP(r); }
    var mount = document.getElementById('content');
    if (!mount) return;
    K.clear(mount); mount.classList.remove('enter'); void mount.offsetWidth; mount.classList.add('enter');
    var table = mode === 'a' ? SD.A : SD.P, name = p[1] || (mode === 'a' ? 'workspace' : 'home');
    var fn = table[name] || table[mode === 'a' ? 'workspace' : 'home'];
    try { fn(mount); } catch (e) { K.fail(e); }
    foot(mount);
    var cur = table[name] ? name : (mode === 'a' ? 'workspace' : 'home');
    if (mode === 'a') SD.markA(cur); else SD.markP(cur);
    window.scrollTo(0, 0);
    if (window.I18N) I18N.apply();
  }
  window.addEventListener('hashchange', route);
  K.refresh = route;

  /* SLA clocks are recomputed on every request, so a screen left open would otherwise keep
     showing the elapsed and the badge from its last fetch. Re-fetch the screen the tab is
     showing while it is visible, when the tab comes back, and when the window takes focus.
     Skipped while a dialog is open or a field has focus, and the scroll position is kept. */
  function softRefresh() {
    if (document.visibilityState !== 'visible') return;
    if (!/^#\/[ap]\//.test(location.hash || '')) return;
    if (document.querySelector('.backdrop')) return;
    var a = document.activeElement;
    if (a && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName)) return;
    var y = window.scrollY;
    route();
    /* the screen renders its content from a fetch, so put the reader back once it is there */
    [0, 120, 400].forEach(function (d) { setTimeout(function () { window.scrollTo(0, y); }, d); });
  }
  window.addEventListener('focus', softRefresh);
  document.addEventListener('visibilitychange', function () { if (document.visibilityState === 'visible') softRefresh(); });
  setInterval(softRefresh, 60000);
  function start() { route(); if (window.I18N) I18N.apply(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
