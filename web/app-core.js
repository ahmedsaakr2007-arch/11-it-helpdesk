/* ServeDesk web app, part 1: helpers, the gate, the employee portal shell and the IT console shell. */
(function () {
  'use strict';
  var h = K.h;
  var SD = window.SD = {P: {}, A: {}};
  var I = K.registerIcon;
  I('grid', 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z');
  I('swap', 'M7 4L3 8l4 4M3 8h14M17 20l4-4-4-4M21 16H7');
  I('mail', 'M3 6h18v12H3zM3 7l9 7 9-7');
  I('shield', 'M12 3l8 3v6c0 5-3.500 8-8 9-4.500-1-8-4-8-9V6z');
  I('clipboard', 'M9 4h6v3H9zM7 5H5v16h14V5h-2M9 12h6M9 16h4');
  I('alert', 'M12 3l10 18H2zM12 10v5M12 18h.01');
  I('wrench', 'M14 6a4 4 0 005 5l-9 9a2 2 0 01-3-3l9-9a4 4 0 01-2-2zM7 17h.01');
  I('box', 'M3 7l9-4 9 4v10l-9 4-9-4zM3 7l9 4 9-4M12 11v10');
  I('laptop', 'M5 5h14v10H5zM2 19h20');
  I('monitor', 'M3 4h18v12H3zM8 20h8M12 16v4');
  I('printer', 'M7 9V4h10v5M7 17H4v-7h16v7h-3M7 14h10v6H7z');
  I('phone', 'M8 3h8v18H8zM11 18h2');
  I('app', 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM15 16.500a2.500 2.500 0 105 0 2.500 2.500 0 10-5 0');
  I('folder', 'M3 6h6l2 2h10v11H3z');
  I('database', 'M4 6c0-2 16-2 16 0v12c0 2-16 2-16 0zM4 12c0 2 16 2 16 0M4 6c0 2 16 2 16 0');
  I('headset', 'M4 14v-2a8 8 0 0116 0v2M4 14h3v5H4zM17 14h3v5h-3z');
  I('key', 'M14 8a4 4 0 11-3 6.500L4 21v-3l-1 0v-2h2v-2l3.500-3.500A4 4 0 0114 8zM16 8h.01');
  I('wifi', 'M2 9a15 15 0 0120 0M5 12.500a10 10 0 0114 0M8.500 16a5 5 0 017 0M12 19.500h.01');
  I('bell', 'M6 17V11a6 6 0 0112 0v6l2 2H4zM10 21h4');
  I('chain', 'M10 14a4 4 0 005.700 0l3-3a4 4 0 00-5.700-5.700l-1 1M14 10a4 4 0 00-5.700 0l-3 3a4 4 0 005.700 5.700l1-1');
  I('flash', 'M13 2L4 14h7l-1 8 9-12h-7z');
  I('book2', 'M5 4h11a3 3 0 013 3v13H8a3 3 0 01-3-3zM5 17a3 3 0 013-3h11');

  SD.user = function () { return parseInt(localStorage.getItem('sd_u') || '0', 10) || 0; };
  function qs(o) { return Object.keys(o).filter(function (k) { return o[k] !== '' && o[k] !== null && o[k] !== undefined && o[k] !== false; }).map(function (k) { return k + '=' + encodeURIComponent(o[k] === true ? 1 : o[k]); }).join('&'); }
  SD.get = function (path, params) { return K.api(path + '?' + qs(Object.assign({u: SD.user()}, params || {}))); };
  SD.post = function (path, body) { return K.api(path + '?' + qs({u: SD.user()}), body || {}); };
  SD.T = function (t) { return window.I18N && I18N.t ? I18N.t(t) : t; };
  SD.arg = function (i) { return decodeURIComponent((location.hash || '').replace(/^#\/?/, '').split('/')[i === undefined ? 2 : i] || ''); };
  SD.go = function (path) { location.hash = '#/' + path; };
  SD.done = function (msg) { if (msg) K.toast(msg); K.refresh(); };
  SD.me = null;
  function dd(s) { return new Date(String(s).length === 10 ? s + 'T00:00:00' : String(s).replace(' ', 'T').slice(0, 16)); }
  SD.stamp = function (s) { if (!s) return '-'; try { return dd(s).toLocaleString(K.locale(), {day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit'}); } catch (e) { return s; } };
  SD.day = function (s) { if (!s) return '-'; try { return dd(s).toLocaleDateString(K.locale(), {day: 'numeric', month: 'short', year: 'numeric'}); } catch (e) { return s; } };
  SD.ago = function (s) {
    var m = Math.round((Date.now() - dd(s).getTime()) / 60000);
    if (isNaN(m)) return '';
    if (m < 1) return SD.T('just now');
    if (m < 60) return m + SD.T('m ago');
    if (m < 1440) return Math.round(m / 60) + SD.T('h ago');
    return Math.round(m / 1440) + SD.T('d ago');
  };
  SD.n = function (v, d) { return K.num(v === null || v === undefined ? 0 : v, {maximumFractionDigits: d === undefined ? 0 : d}); };
  SD.title = function (t, sub, right) { return h('div', {class: 'page-title'}, h('div', null, h('h2', null, t), sub ? h('p', null, sub) : null), right || null); };
  SD.kpi = function (label, value, note, color, cls) { return h('div', {class: 'kpi', style: {'--kc': color || 'var(--accent)'}}, h('small', null, label), h('b', null, value), note ? h('em', {class: cls || ''}, note) : null); };
  SD.empty = function (icon, title, text) { return h('div', {style: {textAlign: 'center', padding: '30px 16px'}}, h('div', {style: {color: 'var(--muted)'}}, K.icon(icon, 40)), h('h3', null, title), h('p', {class: 'muted'}, text || '')); };
  SD.PN = {1: 'Critical', 2: 'High', 3: 'Moderate', 4: 'Low', 5: 'Planning'};
  SD.PC = {1: '#D13B3B', 2: '#F08A24', 3: '#F2C037', 4: '#2D8FDD', 5: '#81B5A1'};
  SD.prio = function (p) { return h('span', {class: 'prio p' + p, title: SD.T(SD.PN[p])}, 'P' + p, h('small', null, SD.T(SD.PN[p]))); };
  SD.stateLabel = function (s) { return SD.T({new: 'New', open: 'Open', pending: 'Pending', solved: 'Solved', in_progress: 'In progress', on_hold: 'On hold', resolved: 'Resolved', closed: 'Closed', canceled: 'Canceled', submitted: 'Submitted', awaiting_approval: 'Awaiting approval', approved: 'Approved', fulfilled: 'Fulfilled', rejected: 'Rejected', draft: 'Draft', assess: 'Assess', authorize: 'Authorize', scheduled: 'Scheduled', implement: 'Implement', review: 'Review', analysis: 'Analysis', known_error: 'Known error', published: 'Published', pending: 'Pending', done: 'Done'}[s] || s); };
  SD.state = function (s) { return h('span', {class: 'st st-' + s}, SD.stateLabel(s)); };
  SD.sla = function (status, label) { var map = {ok: 'On track', warn: 'Warning', breached: 'Breached', paused: 'Paused', met: 'Met'}; return h('span', {class: 'sla sla-' + status, title: label || ''}, h('i'), SD.T(map[status] || status)); };
  SD.slaBar = function (c) { return h('div', {class: 'slabar sla-' + c.status}, h('div', {class: 'slabar-top'}, h('b', null, SD.T(c.kind === 'response' ? 'Response' : 'Resolution')), h('span', null, c.status === 'met' ? SD.T('Met') : c.label)), h('div', {class: 'track'}, h('i', {style: {width: Math.min(100, c.pct) + '%'}}))); };
  SD.tabs = function (items, value, onPick) {
    var box = h('div', {class: 'tabs'});
    items.forEach(function (it) { var b = h('button', {type: 'button', class: String(it[0]) === String(value) ? 'on' : '', onclick: function () { K.$$('button', box).forEach(function (x) { x.classList.remove('on'); }); b.classList.add('on'); onPick(it[0]); }}, it[1]); box.appendChild(b); });
    return box;
  };
  SD.chips = function (items, value, onPick) {
    var box = h('div', {class: 'chips'});
    items.forEach(function (it) { var b = h('button', {type: 'button', class: 'chip' + (String(it[0]) === String(value) ? ' on' : ''), onclick: function () { K.$$('button', box).forEach(function (x) { x.classList.remove('on'); }); b.classList.add('on'); onPick(it[0]); }}, it[1]); box.appendChild(b); });
    return box;
  };
  SD.barRows = function (rows, color) {
    rows = rows.map(function (r) { return Array.isArray(r) ? {label: r[0], value: r[1]} : r; });
    var max = Math.max.apply(null, rows.map(function (r) { return r.value; }).concat([1]));
    return h('div', null, rows.map(function (r) { return h('div', {class: 'bar-row'}, h('span', {title: r.label}, r.label), h('div', {class: 'track'}, h('i', {style: {width: (100 * r.value / max) + '%', background: r.color || color || 'var(--accent)'}})), h('b', null, SD.n(r.value))); }));
  };
  SD.lookups = function () { return SD.cache ? Promise.resolve(SD.cache) : SD.get('lookups').then(function (l) { SD.cache = l; return l; }); };
  SD.isManager = function () { return !!(SD.me && (SD.me.role === 'manager' || SD.me.role === 'admin')); };
  SD.catIcon = function (name) { return {Hardware: 'laptop', Access: 'key', Software: 'app', Services: 'headset'}[name] || 'box'; };
  SD.who = function () { return SD.get('who'); };

  /* ------------------------------------------------------- demo sign-in */
  SD.signin = function (root, onOk) {
    var T = (SD.T || function (x) { return x; }), user = 'demo', pass = '', msg = h('div', {class: 'res', hidden: true});
    function submit() {
      K.api('signin', {user: user, pass: pass}).then(function () { onOk(); }).catch(function (e) {
        msg.hidden = false;
        msg.textContent = (e && e.message) || 'Wrong username or password.';
      });
    }
    var userIn = h('input', {class: 'input', value: user, 'aria-label': 'Username', oninput: function (e) { user = e.target.value; }});
    var passIn = h('input', {class: 'input', type: 'password', 'aria-label': 'Password', oninput: function (e) { pass = e.target.value; }, onkeydown: function (e) { if (e.key === 'Enter') submit(); }});
    K.clear(root);
    root.appendChild(h('div', {class: 'gate'}, h('div', {class: 'gate-in', style: {maxWidth: '420px'}},
      h('div', {class: 'brand'}, h('span', {class: 'logo'}, K.icon('headset', 20)), 'ServeDesk'),
      h('h1', {style: {fontSize: '28px'}}, T('Sign in')),
      h('div', {class: 'stack'},
        K.field(T('Username'), userIn),
        K.field(T('Password'), passIn),
        h('button', {class: 'btn primary', type: 'button', onclick: submit}, T('Sign in')),
        msg),
      h('p', {style: {margin: '14px 0 0', fontSize: '13px', color: 'var(--muted)'}}, 'Demo account: demo \u00b7 demo1234'),
      h('div', {class: 'row', style: {marginTop: '14px'}}, h('a', {class: 'btn ghost', href: '#/gate'}, T('Back'))))));
    if (window.I18N) I18N.apply();
    passIn.focus();
  };

  /* ------------------------------------------------------------ gate */
  SD.gate = function (root) {
    K.clear(root);
    function pick(mode) {
      if ((mode === 'a' || mode === 'm') && sessionStorage.getItem('sd_auth') !== '1') {
        return SD.signin(root, function () { sessionStorage.setItem('sd_auth', '1'); pick(mode); });
      }
      SD.who().then(function (w) {
        var u = mode === 'p' ? w.users[0] : mode === 'm' ? (w.agents.filter(function (a) { return a.role === 'manager'; })[0] || w.agents[0]) : (w.agents.filter(function (a) { return a.role === 'agent'; })[0] || w.agents[0]);
        localStorage.setItem('sd_u', u.id); localStorage.setItem('sd_mode', mode); SD.go(mode === 'p' ? 'p/home' : mode === 'm' ? 'a/dashboard' : 'a/workspace');
      }).catch(K.fail);
    }
    root.appendChild(h('div', {class: 'gate'}, h('div', {class: 'gate-in'},
      h('div', {class: 'brand'}, h('span', {class: 'logo'}, K.icon('headset', 20)), 'ServeDesk'),
      h('div', {class: 'strip'}, ['P1', 'P2', 'P3', 'P4', 'P5'].map(function (l, i) { return h('span', {style: {borderColor: SD.PC[i + 1]}}, l); })),
      h('h1', null, 'IT help, ', h('em', null, 'handled well.')),
      h('p', {class: 'lead'}, 'An IT service management platform: employees ask for help and order equipment, agents work incidents against live SLA clocks, and managers watch queues, changes and customer satisfaction.'),
      h('div', {class: 'faces'},
        h('button', {class: 'face f1', type: 'button', onclick: function () { pick('p'); }}, K.icon('book2', 30), h('h2', null, 'I need help'), h('p', null, 'Report a problem, order equipment, find answers and follow your tickets.'), h('span', {class: 'go'}, 'Open the service portal', K.icon('chevr', 16))),
        h('button', {class: 'face f2', type: 'button', onclick: function () { pick('a'); }}, K.icon('wrench', 30), h('h2', null, 'I am an IT agent'), h('p', null, 'Open your workspace: queue, incidents, problems, changes, assets.'), h('span', {class: 'go'}, 'Open the agent console', K.icon('chevr', 16))),
        h('button', {class: 'face f3', type: 'button', onclick: function () { pick('m'); }}, K.icon('chart', 30), h('h2', null, 'IT manager'), h('p', null, 'Dashboard, SLA performance, approvals, reports and settings.'), h('span', {class: 'go'}, 'Open the manager view', K.icon('chevr', 16)))),
      h('div', {class: 'tools'}, K.langPicker(), K.themeButton()),
      h('p', {class: 'demo-line', style: {margin: '14px 0 0', fontSize: '13px', color: 'var(--muted)'}}, 'Demo account: demo \u00b7 demo1234'))));
    if (window.I18N) I18N.apply();
  };

  /* ------------------------------------------------------------ employee portal shell */
  var PNAV = [['home', 'grid', 'Home'], ['tickets', 'clipboard', 'My tickets'], ['catalog', 'box', 'Service catalog'], ['kb', 'book', 'Knowledge'], ['requests', 'list', 'My requests']];
  SD.shellP = function (root) {
    K.clear(root);
    var nav = h('nav', null, PNAV.map(function (n) { return h('a', {href: '#/p/' + n[0], 'data-p': n[0]}, K.icon(n[1], 18), SD.T(n[2])); }));
    var who = h('button', {class: 'whoami', type: 'button', onclick: SD.switchUser}, K.avatar('?', 30), h('span', {id: 'who-name'}, ''));
    var bell = h('a', {class: 'icon-btn bellbtn', href: '#/p/notifications', title: 'Notifications', 'aria-label': 'Notifications'}, K.icon('bell', 18), h('span', {class: 'dotcount', id: 'bell', hidden: true}));
    root.appendChild(h('header', {class: 'dhead no-print'}, h('div', {class: 'dhead-in'}, h('a', {class: 'brandrow', href: '#/p/home'}, h('span', {class: 'logo'}, K.icon('headset', 18)), 'ServeDesk'), nav,
      h('div', {class: 'right'}, K.langPicker(), K.themeButton(), bell, who, h('a', {class: 'icon-btn', href: '#/gate', title: 'Switch side', 'aria-label': 'Switch side', onclick: function () { localStorage.removeItem('sd_mode'); }}, K.icon('swap', 18))))));
    root.appendChild(h('main', {class: 'dmain', id: 'content'}));
    SD.loadMe();
  };
  SD.loadMe = function () {
    return SD.get('who').then(function (w) {
      var all = w.agents.concat(w.users), me = all.filter(function (u) { return u.id === SD.user(); })[0] || all[0];
      if (!me) return;
      SD.me = me; if (me.id !== SD.user()) localStorage.setItem('sd_u', me.id);
      var n = document.getElementById('who-name'); if (n) n.textContent = me.name.split(' ')[0];
      var b = K.$('.whoami'); if (b && b.firstChild) b.replaceChild(K.avatar(me.name, 30), b.firstChild);
      K.$$('.mgr-only').forEach(function (el) { el.hidden = !SD.isManager(); });
      var wn = document.getElementById('sb-name'); if (wn) { wn.textContent = me.name; document.getElementById('sb-role').textContent = me.title || me.role; }
      SD.get('notifications').then(function (ns) { var c = ns.filter(function (x) { return !x.read; }).length; var el = document.getElementById('bell'); if (el) { el.textContent = c; el.hidden = !c; } var el2 = document.getElementById('cnt-notifications'); if (el2) { el2.textContent = c; el2.hidden = !c; } }).catch(function () {});
    }).catch(function () {});
  };
  SD.switchUser = function () {
    SD.get('who').then(function (w) {
      var list = (location.hash.indexOf('#/a') === 0 ? w.agents : w.users.slice(0, 20));
      var m = K.modal(SD.T('Who is signed in?'), h('div', {class: 'list', style: {maxHeight: '60vh', overflow: 'auto'}}, list.map(function (c) {
        return h('div', {class: 'item', style: {cursor: 'pointer'}, onclick: function () { localStorage.setItem('sd_u', c.id); m.close(); K.toast(SD.T('Switched person')); SD.cache = null; SD.loadMe(); K.refresh(); }},
          K.avatar(c.name, 34), h('div', {class: 'grow'}, h('b', null, c.name), h('small', null, c.title + ' \u00B7 ' + c.department)), c.id === SD.user() ? K.badge(SD.T('Active'), 'ok') : null); })));
    }).catch(K.fail);
  };
  SD.markP = function (page) { K.$$('.dhead nav a').forEach(function (a) { a.classList.toggle('on', a.getAttribute('data-p') === page); }); };

  /* ------------------------------------------------------------ IT console shell */
  var ANAV = [['workspace', 'grid', 'My workspace'], ['incidents', 'alert', 'Incidents'], ['problems', 'wrench', 'Problems'], ['changes', 'flash', 'Changes'], ['requests', 'box', 'Requests'], ['approvals', 'check', 'Approvals']];
  var KNAV = [['kb', 'book', 'Knowledge'], ['assets', 'laptop', 'Assets'], ['cmdb', 'chain', 'Service map'], ['people', 'users', 'People'], ['groups', 'shield', 'Groups']];
  var MNAV = [['dashboard', 'chart', 'Dashboard'], ['reports', 'list', 'Reports'], ['settings', 'cog', 'SLA and settings'], ['activity', 'clock', 'Activity']];
  SD.shellA = function (root) {
    K.clear(root);
    var sb = h('aside', {class: 'osb no-print', id: 'osb'});
    function closeSb() { sb.classList.remove('open'); }
    sb.appendChild(h('div', {class: 'brandrow'}, h('span', {class: 'logo'}, K.icon('headset', 18)), 'ServeDesk'));
    sb.appendChild(h('button', {class: 'whoami', type: 'button', onclick: SD.switchUser}, K.avatar('?', 34), h('span', null, h('b', {id: 'sb-name'}, ''), h('small', {id: 'sb-role'}, ''))));
    var sbSearch = h('input', {type: 'search', class: 'sbsearch', placeholder: SD.T('Search everything'), 'aria-label': 'Search', onkeydown: function (e) { if (e.key === 'Enter' && sbSearch.value.trim()) SD.omni(sbSearch.value.trim()); }});
    sb.appendChild(h('div', {class: 'sbsearchbox'}, K.icon('search', 15), sbSearch));
    sb.appendChild(h('button', {class: 'btn primary newinc', type: 'button', onclick: function () { SD.newIncident(); }}, K.icon('plus', 16), SD.T('New incident')));
    sb.appendChild(h('h6', null, SD.T('Service operations')));
    ANAV.forEach(function (n) { sb.appendChild(h('a', {class: 'nav', href: '#/a/' + n[0], 'data-p': n[0], onclick: closeSb}, K.icon(n[1], 18), SD.T(n[2]), h('span', {class: 'count', id: 'cnt-' + n[0], hidden: true}))); });
    sb.appendChild(h('h6', null, SD.T('Knowledge and assets')));
    KNAV.forEach(function (n) { sb.appendChild(h('a', {class: 'nav', href: '#/a/' + n[0], 'data-p': n[0], onclick: closeSb}, K.icon(n[1], 18), SD.T(n[2]))); });
    sb.appendChild(h('h6', {class: 'mgr-only', hidden: true}, SD.T('Management')));
    MNAV.forEach(function (n) { sb.appendChild(h('a', {class: 'nav mgr-only', hidden: true, href: '#/a/' + n[0], 'data-p': n[0], onclick: closeSb}, K.icon(n[1], 18), SD.T(n[2]))); });
    sb.appendChild(h('a', {class: 'nav', href: '#/a/notifications', 'data-p': 'notifications', onclick: closeSb}, K.icon('bell', 18), SD.T('Notifications'), h('span', {class: 'count', id: 'cnt-notifications', hidden: true})));
    sb.appendChild(h('div', {class: 'sp'}));
    sb.appendChild(h('div', {class: 'sbtools'}, K.langPicker(), K.themeButton(), h('a', {class: 'icon-btn', href: '#/gate', title: 'Switch side', 'aria-label': 'Switch side', onclick: function () { localStorage.removeItem('sd_mode'); }}, K.icon('swap', 18))));
    root.appendChild(h('div', {class: 'obar no-print'}, h('button', {class: 'icon-btn', 'aria-label': 'Menu', type: 'button', onclick: function () { sb.classList.toggle('open'); }}, K.icon('menu', 22)), h('b', null, 'ServeDesk')));
    root.appendChild(h('div', {class: 'oapp'}, sb, h('main', {class: 'omain', id: 'content'})));
    SD.loadMe().then(function () {
      SD.get('workspace').then(function (d) {
        var c = document.getElementById('cnt-approvals'); if (c) { c.textContent = d.approvals; c.hidden = !d.approvals; }
        var q = document.getElementById('cnt-workspace'); if (q) { q.textContent = d.mine.length; q.hidden = !d.mine.length; }
      }).catch(function () {});
    });
  };
  SD.markA = function (page) { K.$$('#osb a.nav').forEach(function (a) { a.classList.toggle('on', a.getAttribute('data-p') === page); }); };

  SD.omni = function (q) {
    SD.get('search', {q: q}).then(function (r) {
      function sec(title, items, link, label) { return items.length ? h('div', null, h('h4', null, title), h('div', {class: 'list'}, items.map(function (x) { return h('a', {class: 'item', href: link(x), onclick: function () { m.close(); }}, h('div', {class: 'grow'}, h('b', null, label(x)))); }))) : null; }
      var m = K.modal(SD.T('Search') + ': ' + q, h('div', null,
        sec(SD.T('Incidents'), r.incidents, function (x) { return '#/a/incident/' + x.id; }, function (x) { return x.number + '  ' + x.short; }),
        sec(SD.T('Knowledge'), r.kb, function (x) { return '#/a/kbedit/' + x.id; }, function (x) { return x.number + '  ' + x.title; }),
        sec(SD.T('Assets'), r.assets, function (x) { return '#/a/asset/' + x.id; }, function (x) { return x.tag + '  ' + x.name; }),
        sec(SD.T('People'), r.users, function () { return '#/a/people'; }, function (x) { return x.name + ' (' + x.department + ')'; })), null, {wide: true});
    }).catch(K.fail);
  };
})();
