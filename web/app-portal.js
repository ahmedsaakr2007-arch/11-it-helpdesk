/* ServeDesk web app, part 2: the employee service portal (home, tickets, new ticket, catalog, cart, requests, knowledge). */
(function () {
  'use strict';
  var h = K.h, SD = window.SD, P = SD.P, T = SD.T;

  function cart() { try { return JSON.parse(localStorage.getItem('sd_cart') || '{}'); } catch (e) { return {}; } }
  function saveCart(c) { localStorage.setItem('sd_cart', JSON.stringify(c)); }
  function cartCount() { var c = cart(); return Object.keys(c).reduce(function (a, k) { return a + c[k]; }, 0); }

  /* shared incident form (portal page and agent modal) */
  SD.incidentForm = function (o) {
    o = o || {};
    return SD.lookups().then(function (L) {
      var short = K.input({placeholder: T('What is wrong? (one line)'), maxlength: 120}), desc = h('textarea', {rows: 4, placeholder: T('Tell us what you see, when it started and what you tried.')});
      var cat = K.select([['', T('Choose a category')]].concat(L.categories.map(function (c) { return [c.id, c.parent + ' / ' + c.name]; })), '');
      var who = K.select([[3, T('Only me')], [2, T('My team')], [1, T('The whole company')]], 3), work = K.select([[3, T('Yes, I can work')], [2, T('Partly')], [1, T('No, I am blocked')]], 3);
      var caller = o.agent ? K.select(L.users.map(function (u) { return [u.id, u.name + ' (' + u.department + ')']; }), SD.user()) : null;
      var asset = o.agent ? K.select([['', T('No asset')]].concat(L.assets.map(function (a) { return [a.id, a.tag + ' ' + a.name]; })), '') : null;
      var channel = o.agent ? K.select([['phone', T('Phone')], ['email', T('Email')], ['chat', T('Chat')], ['walk-up', T('Walk-up')]], 'phone') : null;
      var sug = h('div', {class: 'sug', hidden: true}), timer = null;
      short.oninput = function () {
        clearTimeout(timer);
        timer = setTimeout(function () {
          if (short.value.length < 6) { sug.hidden = true; return; }
          SD.get('kb/suggest', {q: short.value}).then(function (a) {
            K.clear(sug); sug.hidden = !a.length; if (!a.length) return;
            sug.appendChild(h('b', null, K.icon('bulb', 16), T('These articles may fix it right now:')));
            a.forEach(function (x) { sug.appendChild(h('a', {href: (o.agent ? '#/a/kbedit/' : '#/p/article/') + x.id, target: '_blank'}, x.number + '  ' + x.title)); });
          }).catch(function () {});
        }, 350);
      };
      var prio = h('div', {class: 'prio-preview'}, '');
      function preview() { var p = Math.max(1, Math.min(5, parseInt(who.value, 10) + parseInt(work.value, 10) - 1)); K.clear(prio); prio.appendChild(h('span', null, T('Expected priority') + ': ')); prio.appendChild(SD.prio(p)); }
      who.onchange = work.onchange = preview; preview();
      var body = h('div', {class: 'form'},
        o.agent ? h('div', {class: 'row'}, K.field(T('Caller'), caller), K.field(T('Channel'), channel)) : null,
        K.field(T('Short description'), short), sug, K.field(T('Category'), cat), o.agent ? K.field(T('Asset'), asset) : null,
        K.field(T('Details'), desc), h('div', {class: 'row'}, K.field(T('Who is affected?'), who), K.field(T('Can you work?'), work)), prio);
      function submit() {
        var data = {short: short.value, description: desc.value, category_id: cat.value || null, impact: parseInt(who.value, 10), urgency: parseInt(work.value, 10), channel: o.agent ? channel.value : 'portal'};
        if (o.agent) { data.caller_id = parseInt(caller.value, 10); if (asset.value) data.asset_id = parseInt(asset.value, 10); }
        return SD.post('incident/create', data);
      }
      return {body: body, submit: submit};
    });
  };
  SD.newIncident = function () {
    SD.incidentForm({agent: true}).then(function (f) {
      var m = K.modal(T('New incident'), f.body, [K.btn(T('Cancel'), 'ghost', function () { m.close(); }), K.btn(T('Create incident'), 'primary', function () { f.submit().then(function (i) { m.close(); K.toast(i.number + ' ' + T('created')); SD.go('a/incident/' + i.id); }).catch(K.fail); })], {wide: true});
    });
  };

  /* ------------------------------------------------------------ home */
  P.home = function (mount) {
    SD.get('portal/home').then(function (d) {
      var q = K.input({type: 'search', placeholder: T('Search for a fix, a form or an article'), 'aria-label': T('Search')});
      function go() { if (q.value.trim()) SD.go('p/kb/' + encodeURIComponent(q.value.trim())); }
      q.onkeydown = function (e) { if (e.key === 'Enter') go(); };
      mount.appendChild(h('div', {class: 'hero sphero'}, h('div', null, h('small', null, T('Welcome back') + ', ' + d.user.name.split(' ')[0]), h('h1', null, T('How can we help you today?')), h('div', {class: 'herosearch'}, K.icon('search', 18), q, K.btn(T('Search'), 'primary', go)))));
      mount.appendChild(h('div', {class: 'tiles'},
        h('a', {class: 'tile t-red', href: '#/p/new'}, K.icon('alert', 26), h('b', null, T('Report an issue')), h('small', null, T('Something is broken or slow'))),
        h('a', {class: 'tile t-blue', href: '#/p/catalog'}, K.icon('box', 26), h('b', null, T('Order something')), h('small', null, T('Laptops, access, software'))),
        h('a', {class: 'tile t-green', href: '#/p/kb'}, K.icon('book', 26), h('b', null, T('Find an answer')), h('small', null, T('Step by step guides'))),
        h('a', {class: 'tile t-amber', href: '#/p/requests'}, K.icon('list', 26), h('b', null, T('Track my requests')), h('small', null, d.requests.length + ' ' + T('recent')))));
      var cols = h('div', {class: 'cols2'});
      cols.appendChild(K.card(T('My open tickets'), d.open.length ? h('div', {class: 'list'}, d.open.map(function (i) {
        return h('a', {class: 'item', href: '#/p/ticket/' + i.id}, SD.prio(i.priority), h('div', {class: 'grow'}, h('b', null, i.short), h('small', null, i.number + ' \u00B7 ' + SD.ago(i.opened) + (i.assignee ? ' \u00B7 ' + i.assignee : ' \u00B7 ' + T('Waiting for an agent')))), SD.state(i.state));
      })) : SD.empty('check', T('No open tickets'), T('Everything is fine. Need help? Report an issue.')), K.btn(T('All tickets'), 'ghost', function () { SD.go('p/tickets'); })));
      cols.appendChild(K.card(T('Recently resolved'), d.recent.length ? h('div', {class: 'list'}, d.recent.map(function (i) {
        return h('a', {class: 'item', href: '#/p/ticket/' + i.id}, h('div', {class: 'grow'}, h('b', null, i.short), h('small', null, i.number + ' \u00B7 ' + SD.day(i.resolved))), i.survey ? K.badge('\u2605 ' + i.survey.score, 'ok') : K.badge(T('Rate it'), 'info'));
      })) : h('p', {class: 'muted'}, T('Nothing yet.'))));
      mount.appendChild(cols);
      mount.appendChild(K.card(T('Popular in the catalog'), h('div', {class: 'catgrid mini'}, d.popular.slice(0, 4).map(P.catCard))));
      mount.appendChild(K.card(T('Popular articles'), h('div', {class: 'list'}, d.kb.map(function (a) { return h('a', {class: 'item', href: '#/p/article/' + a.id}, K.icon('book', 18), h('div', {class: 'grow'}, h('b', null, a.title), h('small', null, a.category + ' \u00B7 ' + SD.n(a.views) + ' ' + T('views'))), K.badge('\uD83D\uDC4D ' + a.up, 'ok')); }))));
    }).catch(K.fail);
  };

  /* ------------------------------------------------------------ tickets */
  P.tickets = function (mount) {
    var holder = h('div'), tab = 'open';
    mount.appendChild(SD.title(T('My tickets'), T('Everything you reported, newest first.'), K.btn(T('Report an issue'), 'primary', function () { SD.go('p/new'); }, 'plus')));
    mount.appendChild(SD.tabs([['open', T('Open')], ['done', T('Resolved')], ['all', T('All')]], tab, function (t) { tab = t; draw(); }));
    mount.appendChild(holder);
    var rows = [];
    function draw() {
      K.clear(holder);
      var list = rows.filter(function (i) { return tab === 'all' || (tab === 'open' ? ['new', 'open', 'pending'].indexOf(i.state) >= 0 : ['resolved', 'closed', 'canceled'].indexOf(i.state) >= 0); });
      holder.appendChild(K.table({cols: [{key: 'number', label: T('Number')}, {key: 'short', label: T('Short description')}, {key: 'priority', label: T('Priority'), render: function (r) { return SD.prio(r.priority); }}, {key: 'state', label: T('State'), render: function (r) { return SD.state(r.state); }}, {key: 'assignee', label: T('Assigned to'), render: function (r) { return r.assignee || '-'; }}, {key: 'opened', label: T('Opened'), render: function (r) { return SD.ago(r.opened); }}], rows: list, search: true, pageSize: 12, onRow: function (r) { SD.go('p/ticket/' + r.id); }, empty: T('No tickets here.')}));
    }
    SD.get('my/incidents').then(function (r) { rows = r; draw(); }).catch(K.fail);
  };

  P.ticket = function (mount) {
    SD.get('incident', {id: SD.arg(2)}).then(function (i) {
      mount.appendChild(h('a', {class: 'btn ghost back', href: '#/p/tickets'}, K.icon('chevl', 16), T('My tickets')));
      mount.appendChild(h('div', {class: 'ticket-head'}, h('div', null, h('small', null, i.number), h('h2', null, i.short)), h('div', {class: 'chips2'}, SD.prio(i.priority), SD.state(i.state))));
      var cols = h('div', {class: 'cols2 tk'});
      var stream = h('div', {class: 'stream'});
      i.updates.filter(function (u) { return u.kind !== 'system' || true; }).forEach(function (u) { stream.appendChild(h('div', {class: 'su ' + u.kind}, K.avatar(u.author, 30), h('div', null, h('div', {class: 'su-top'}, h('b', null, u.kind === 'system' ? T('System') : u.author), h('small', null, SD.stamp(u.created))), h('p', null, u.body)))); });
      var box = h('textarea', {rows: 3, placeholder: T('Write a reply')});
      var canReply = !(i.state === 'solved' && ['closed', 'canceled'].indexOf(i.stage) >= 0);
      var main = h('div');
      main.appendChild(K.card(T('Conversation'), h('div', null, canReply ? h('div', {class: 'reply'}, box, K.btn(T('Send'), 'primary', function () { SD.post('incident/comment', {id: i.id, body: box.value, kind: 'comment'}).then(function () { SD.done(T('Sent')); }).catch(K.fail); })) : null, stream)));
      var side = h('div');
      var info = h('div', {class: 'kv'}, [[T('Opened'), SD.stamp(i.opened)], [T('Category'), i.category || '-'], [T('Assigned to'), i.assignee || T('Waiting for an agent')], [T('Team'), i.group_name || '-'], [T('Asset'), i.asset || '-']].map(function (kv) { return h('div', null, h('small', null, kv[0]), h('b', null, kv[1])); }));
      side.appendChild(K.card(T('Details'), info));
      var res = i.clocks.filter(function (c) { return c.kind === 'resolution'; })[0];
      if (res && !(i.state === 'solved' && ['closed', 'canceled'].indexOf(i.stage) >= 0)) side.appendChild(K.card(T('Target'), h('p', {class: 'muted'}, T('We aim to fix it by') + ' ' + SD.stamp(new Date(new Date(i.opened.replace(' ', 'T')).getTime() + res.target_minutes * 60000).toISOString())), SD.slaBar(res)));
      if (i.state === 'solved') {
        side.appendChild(K.card(T('Resolution'), h('p', null, i.resolution_notes), i.stage === 'resolved' ? h('div', {class: 'btnrow'}, K.btn(T('It is fixed'), 'primary', function () { SD.post('incident/comment', {id: i.id, body: 'The caller confirmed the fix works.', kind: 'comment'}).then(function () { SD.done(T('Thank you')); }).catch(K.fail); }), K.btn(T('Not fixed, reopen'), 'ghost', function () { SD.post('incident/state', {id: i.id, state: 'open', note: 'Reopened by the caller'}).then(function () { SD.done(T('Reopened')); }).catch(K.fail); })) : null));
        if (!i.survey) {
          var score = 0, stars = h('div', {class: 'stars'}), cm = K.input({placeholder: T('Anything to add? (optional)')});
          for (var s = 1; s <= 5; s++) (function (n) { stars.appendChild(h('button', {type: 'button', class: 'star', 'aria-label': n + ' / 5', onclick: function () { score = n; K.$$('.star', stars).forEach(function (b, k) { b.classList.toggle('on', k < n); }); }}, '\u2605')); })(s);
          side.appendChild(K.card(T('How did we do?'), h('div', null, stars, cm, K.btn(T('Send rating'), 'primary', function () { SD.post('incident/rate', {id: i.id, score: score, comment: cm.value}).then(function () { SD.done(T('Thank you')); }).catch(K.fail); }))));
        } else side.appendChild(K.card(T('Your rating'), h('p', null, '\u2605'.repeat(i.survey.score) + (i.survey.comment ? ' ' + i.survey.comment : ''))));
      } else if (['new', 'open', 'pending'].indexOf(i.state) >= 0) {
        side.appendChild(K.btn(T('Cancel this ticket'), 'ghost danger', function () { K.confirm(T('Cancel this ticket?'), T('Only cancel if you no longer need help.'), T('Cancel ticket'), function () { SD.post('incident/state', {id: i.id, cancel: true, note: 'Cancelled by the caller from the portal.'}).then(function () { SD.done(T('Canceled')); }).catch(K.fail); }, true); }));
      }
      if (i.related_kb.length) side.appendChild(K.card(T('Articles that may help'), h('div', {class: 'list'}, i.related_kb.map(function (a) { return h('a', {class: 'item', href: '#/p/article/' + a.id}, K.icon('book', 16), h('div', {class: 'grow'}, a.title)); }))));
      cols.appendChild(main); cols.appendChild(side); mount.appendChild(cols);
    }).catch(K.fail);
  };

  P.new = function (mount) {
    mount.appendChild(SD.title(T('Report an issue'), T('Tell us what is wrong. The more we know, the faster we fix it.')));
    SD.incidentForm({}).then(function (f) {
      mount.appendChild(K.card('', h('div', null, f.body, h('div', {class: 'btnrow'}, K.btn(T('Submit'), 'primary', function () { f.submit().then(function (i) { K.toast(i.number + ' ' + T('created')); SD.go('p/ticket/' + i.id); }).catch(K.fail); }), K.btn(T('Cancel'), 'ghost', function () { SD.go('p/home'); })))));
    });
  };

  /* ------------------------------------------------------------ catalog and cart */
  P.catCard = function (c) {
    var inCart = cart()[c.id] || 0;
    var btn = h('button', {class: 'btn ' + (inCart ? 'ghost' : 'primary'), type: 'button', onclick: function () { var k = cart(); k[c.id] = (k[c.id] || 0) + 1; saveCart(k); K.toast(c.name + ' ' + T('added to cart')); K.refresh(); }}, K.icon('plus', 14), inCart ? T('Add another') + ' (' + inCart + ')' : T('Add to cart'));
    return h('div', {class: 'catcard'}, h('span', {class: 'cico'}, K.icon(c.icon || 'box', 24)), h('b', null, c.name), h('p', null, c.description),
      h('div', {class: 'cmeta'}, h('span', null, c.price ? K.money(c.price) : T('Free')), h('small', null, c.delivery_days + ' ' + T('days')), c.needs_approval ? K.badge(T('Needs approval'), 'warn') : null), btn);
  };
  P.catalog = function (mount) {
    var q = K.input({type: 'search', placeholder: T('Search the catalog'), 'aria-label': T('Search')}), grid = h('div', {class: 'catgrid'}), cat = '', items = [];
    var n = cartCount();
    mount.appendChild(SD.title(T('Service catalog'), T('Order equipment, access and services.'), h('a', {class: 'btn primary', href: '#/p/cart'}, K.icon('box', 16), T('Cart') + ' (' + n + ')')));
    var chipsHolder = h('div');
    mount.appendChild(h('div', {class: 'row'}, q, chipsHolder));
    mount.appendChild(grid);
    function draw() { K.clear(grid); var t = q.value.toLowerCase(); var list = items.filter(function (c) { return (!cat || c.category === cat) && (!t || (c.name + c.description).toLowerCase().indexOf(t) >= 0); }); if (!list.length) grid.appendChild(SD.empty('search', T('Nothing found'), '')); list.forEach(function (c) { grid.appendChild(P.catCard(c)); }); }
    q.oninput = draw;
    SD.get('catalog').then(function (r) { items = r; var cats = [['', T('All')]].concat(Array.from(new Set(r.map(function (c) { return c.category; }))).map(function (c) { return [c, T(c)]; })); chipsHolder.appendChild(SD.chips(cats, '', function (v) { cat = v; draw(); })); draw(); }).catch(K.fail);
  };
  P.cart = function (mount) {
    mount.appendChild(SD.title(T('Your cart'), T('Check your items, then send the request.')));
    SD.get('catalog').then(function (all) {
      var c = cart(), ids = Object.keys(c), lines = ids.map(function (id) { return {item: all.filter(function (x) { return String(x.id) === id; })[0], qty: c[id]}; }).filter(function (l) { return l.item; });
      if (!lines.length) { mount.appendChild(K.card('', SD.empty('box', T('Your cart is empty'), T('Pick something from the catalog.')))); mount.appendChild(K.btn(T('Open the catalog'), 'primary', function () { SD.go('p/catalog'); })); return; }
      var total = lines.reduce(function (a, l) { return a + l.item.price * l.qty; }, 0), needs = lines.some(function (l) { return l.item.needs_approval; });
      var why = h('textarea', {rows: 3, placeholder: T('Why do you need it? Your manager reads this.')});
      mount.appendChild(K.card('', h('div', null, h('div', {class: 'list'}, lines.map(function (l) {
        return h('div', {class: 'item'}, h('span', {class: 'cico sm'}, K.icon(l.item.icon, 18)), h('div', {class: 'grow'}, h('b', null, l.item.name), h('small', null, l.item.price ? K.money(l.item.price) + ' \u00D7 ' + l.qty : T('Free'))), h('b', null, K.money(l.item.price * l.qty)),
          h('button', {class: 'icon-btn', 'aria-label': T('Remove'), onclick: function () { var k = cart(); delete k[l.item.id]; saveCart(k); K.refresh(); }}, K.icon('trash', 16)));
      })), h('div', {class: 'total'}, h('span', null, T('Total')), h('b', null, K.money(total))))));
      if (needs) mount.appendChild(K.card(T('Approval'), h('div', null, h('p', {class: 'muted'}, T('This order needs your manager to approve it.') + (total > 1000 ? ' ' + T('It is over $1000, so the IT manager must approve it too.') : '')), why)));
      mount.appendChild(h('div', {class: 'btnrow'}, K.btn(T('Send request'), 'primary', function () {
        SD.post('request/place', {items: lines.map(function (l) { return {catalog_id: l.item.id, qty: l.qty}; }), justification: why.value}).then(function (r) { saveCart({}); K.toast(r.number + ' ' + T('sent')); SD.go('p/request/' + r.id); }).catch(K.fail);
      }), K.btn(T('Keep shopping'), 'ghost', function () { SD.go('p/catalog'); })));
    }).catch(K.fail);
  };

  /* ------------------------------------------------------------ requests */
  SD.requestTable = function (rows, base) {
    return K.table({cols: [{key: 'number', label: T('Number')}, {key: 'item_names', label: T('Items')}, {key: 'state', label: T('State'), render: function (r) { return SD.state(r.state); }}, {key: 'total', label: T('Total'), render: function (r) { return K.money(r.total); }}, {key: 'requester', label: T('Requested by')}, {key: 'opened', label: T('Opened'), render: function (r) { return SD.ago(r.opened); }}], rows: rows, search: true, pageSize: 12, onRow: function (r) { SD.go(base + r.id); }, empty: T('No requests.')});
  };
  P.requests = function (mount) {
    mount.appendChild(SD.title(T('My requests'), T('Orders and access you asked for.'), K.btn(T('Order something'), 'primary', function () { SD.go('p/catalog'); }, 'plus')));
    SD.get('my/requests').then(function (r) { mount.appendChild(K.card('', SD.requestTable(r, 'p/request/'))); }).catch(K.fail);
  };
  SD.requestView = function (r, back, agent) {
    var flow = ['submitted', 'awaiting_approval', 'approved', 'in_progress', 'fulfilled'], idx = flow.indexOf(r.state);
    var out = h('div');
    out.appendChild(h('a', {class: 'btn ghost back', href: '#/' + back}, K.icon('chevl', 16), T('Back')));
    out.appendChild(h('div', {class: 'ticket-head'}, h('div', null, h('small', null, r.number), h('h2', null, r.item_names || r.number)), h('div', {class: 'chips2'}, SD.state(r.state))));
    if (idx >= 0) out.appendChild(h('div', {class: 'ribbon'}, flow.map(function (s, k) { return h('div', {class: 'rb ' + (k < idx ? 'done' : k === idx ? 'now' : '')}, SD.stateLabel(s)); })));
    else out.appendChild(h('div', {class: 'notice bad'}, SD.stateLabel(r.state)));
    var cols = h('div', {class: 'cols2'});
    cols.appendChild(K.card(T('Items'), h('div', {class: 'list'}, r.items.map(function (it) {
      return h('div', {class: 'item'}, h('span', {class: 'cico sm'}, K.icon(it.icon, 18)), h('div', {class: 'grow'}, h('b', null, it.name + ' \u00D7 ' + it.qty), h('small', null, it.price ? K.money(it.price * it.qty) : T('Free'))), SD.state(it.state),
        agent && r.state === 'in_progress' && it.state !== 'done' && it.state !== 'canceled' ? K.btn(T('Mark done'), 'primary', function () { SD.post('request/item', {id: it.id}).then(function () { SD.done(T('Item done')); }).catch(K.fail); }) : null);
    }))));
    cols.appendChild(K.card(T('Approvals'), r.approvals.length ? h('div', {class: 'list'}, r.approvals.map(function (a) { return h('div', {class: 'item'}, K.avatar(a.approver, 30), h('div', {class: 'grow'}, h('b', null, a.approver), h('small', null, a.comment || (a.decided ? SD.stamp(a.decided) : T('Waiting')))), K.badge(SD.stateLabel(a.state === 'requested' ? 'pending' : a.state), a.state === 'approved' ? 'ok' : a.state === 'rejected' ? 'bad' : 'warn')); })) : h('p', {class: 'muted'}, T('No approval needed.'))));
    out.appendChild(cols);
    out.appendChild(K.card(T('Details'), h('div', {class: 'kv'}, [[T('Requested by'), r.requester], [T('Opened'), SD.stamp(r.opened)], [T('Due'), SD.stamp(r.due)], [T('Total'), K.money(r.total)], [T('Team'), r.group_name || '-'], [T('Reason'), r.justification || '-']].map(function (kv) { return h('div', null, h('small', null, kv[0]), h('b', null, kv[1])); }))));
    var btns = h('div', {class: 'btnrow'});
    if (['submitted', 'awaiting_approval', 'approved'].indexOf(r.state) >= 0) btns.appendChild(K.btn(T('Cancel request'), 'ghost danger', function () { SD.post('request/cancel', {id: r.id}).then(function () { SD.done(T('Canceled')); }).catch(K.fail); }));
    if (agent && r.state === 'approved') btns.appendChild(K.btn(T('Start work'), 'primary', function () { SD.post('request/start', {id: r.id}).then(function () { SD.done(T('Started')); }).catch(K.fail); }));
    out.appendChild(btns);
    return out;
  };
  P.request = function (mount) { SD.get('request', {id: SD.arg(2)}).then(function (r) { mount.appendChild(SD.requestView(r, 'p/requests', false)); }).catch(K.fail); };

  /* ------------------------------------------------------------ knowledge */
  P.kb = function (mount) {
    var q = K.input({type: 'search', placeholder: T('Search articles'), 'aria-label': T('Search'), value: SD.arg(2)}), holder = h('div', {class: 'list'}), cat = 0, rows = [];
    mount.appendChild(SD.title(T('Knowledge base'), T('Step by step guides written by the IT team.')));
    var chipsHolder = h('div');
    mount.appendChild(h('div', {class: 'row'}, q, chipsHolder));
    mount.appendChild(holder);
    function draw() {
      K.clear(holder);
      var t = q.value.toLowerCase(), list = rows.filter(function (a) { return (!cat || a.category === cat) && (!t || (a.title + a.snippet + a.tags).toLowerCase().indexOf(t) >= 0); });
      if (!list.length) holder.appendChild(SD.empty('search', T('Nothing found'), T('Try other words, or report an issue.')));
      list.forEach(function (a) { holder.appendChild(h('a', {class: 'item art', href: '#/p/article/' + a.id}, K.icon('book', 20), h('div', {class: 'grow'}, h('b', null, a.title), h('small', null, a.snippet + '...')), h('div', {class: 'artmeta'}, K.badge(a.category, 'info'), h('small', null, SD.n(a.views) + ' ' + T('views'))))); });
    }
    q.oninput = draw;
    SD.get('kb').then(function (r) { rows = r; var cats = [['', T('All')]].concat(Array.from(new Set(r.map(function (a) { return a.category; }))).map(function (c) { return [c, c]; })); chipsHolder.appendChild(SD.chips(cats, '', function (v) { cat = v; draw(); })); draw(); }).catch(K.fail);
  };
  P.article = function (mount) {
    SD.get('kb/article', {id: SD.arg(2)}).then(function (a) {
      mount.appendChild(h('a', {class: 'btn ghost back', href: '#/p/kb'}, K.icon('chevl', 16), T('Knowledge')));
      var voted = false;
      function vote(v) { if (voted) return; voted = true; SD.post('kb/feedback', {id: a.id, helpful: v}).then(function () { K.toast(T('Thanks for the feedback')); }).catch(K.fail); }
      mount.appendChild(K.card('', h('article', {class: 'article'}, h('small', null, a.number + ' \u00B7 ' + a.category + ' \u00B7 ' + SD.day(a.updated)), h('h1', null, a.title), a.body.split('\n').map(function (p) { return p.trim() ? h('p', null, p) : null; }),
        h('div', {class: 'helpful'}, h('b', null, T('Was this helpful?')), K.btn(T('Yes'), 'ghost', function () { vote(true); }), K.btn(T('No'), 'ghost', function () { vote(false); }), h('a', {href: '#/p/new'}, T('Still stuck? Report an issue'))))));
    }).catch(K.fail);
  };
  P.notifications = function (mount) {
    mount.appendChild(SD.title(T('Notifications'), '', K.btn(T('Mark all read'), 'ghost', function () { SD.post('notifications/read').then(function () { K.toast(T('Done')); K.refresh(); SD.loadMe(); }).catch(K.fail); })));
    SD.get('notifications').then(function (ns) { mount.appendChild(K.card('', ns.length ? h('div', {class: 'list'}, ns.map(function (n) { return h('a', {class: 'item' + (n.read ? '' : ' unread'), href: n.link || '#/p/home'}, K.icon('bell', 18), h('div', {class: 'grow'}, h('b', null, n.title), h('small', null, (n.body || '') + ' \u00B7 ' + SD.ago(n.created)))); })) : SD.empty('bell', T('All caught up'), ''))); }).catch(K.fail);
  };
  SD.A.notifications = P.notifications;
})();
