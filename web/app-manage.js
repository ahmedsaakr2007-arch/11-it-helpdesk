/* ServeDesk web app, part 4: knowledge, assets, service map, people, groups, dashboard, reports, settings, activity. */
(function () {
  'use strict';
  var h = K.h, SD = window.SD, A = SD.A, T = SD.T;

  /* ------------------------------------------------------------ knowledge */
  A.kb = function (mount) {
    var holder = h('div'), view = '';
    mount.appendChild(SD.title(T('Knowledge base'), T('Articles that deflect tickets. Stale ones are flagged.'), K.btn(T('New article'), 'primary', function () { SD.go('a/kbedit/0'); }, 'plus')));
    mount.appendChild(SD.chips([['', T('All')], ['published', T('Published')], ['draft', T('Draft')]], view, function (v) { view = v; load(); }));
    mount.appendChild(holder);
    function load() {
      SD.get('kb/all', {state: view}).then(function (rows) {
        K.clear(holder);
        holder.appendChild(K.card('', K.table({cols: [{key: 'number', label: T('Number')}, {key: 'title', label: T('Title'), render: function (r) { return h('span', null, r.title, r.stale ? h('b', {class: 'majtag'}, ' ' + T('STALE')) : null); }}, {key: 'category', label: T('Category')}, {key: 'state', label: T('State'), render: function (r) { return SD.state(r.state); }}, {key: 'views', label: T('Views')}, {key: 'helpful', label: T('Helpful'), render: function (r) { return (r.helpful || 0) + ' / ' + (r.unhelpful || 0); }}, {key: 'updated', label: T('Updated')}], rows: rows, search: true, pageSize: 12, onRow: function (r) { SD.go('a/kbedit/' + r.id); }})));
      }).catch(K.fail);
    }
    load();
  };
  A.kbedit = function (mount) {
    var id = parseInt(SD.arg(2), 10) || 0;
    Promise.all([SD.lookups(), id ? SD.get('kb/article', {id: id}) : Promise.resolve({title: '', body: '', category_id: '', state: 'draft', tags: ''})]).then(function (res) {
      var L = res[0], a = res[1];
      var t = K.input({value: a.title}), body = h('textarea', {rows: 14}, a.body), tags = K.input({value: a.tags || ''});
      var cat = K.select([['', T('Choose a category')]].concat(L.categories.filter(function (c) { return c.parent; }).map(function (c) { return [c.id, c.parent + ' / ' + c.name]; })), a.category_id || '');
      var st = K.select([['draft', T('Draft')], ['published', T('Published')], ['retired', T('Retired')]], a.state);
      mount.appendChild(h('a', {class: 'btn ghost back', href: '#/a/kb'}, K.icon('chevl', 16), T('Knowledge')));
      mount.appendChild(SD.title(id ? a.number : T('New article'), T('Write for the person who is stuck right now.')));
      mount.appendChild(K.card('', h('div', {class: 'form'}, K.field(T('Title'), t), h('div', {class: 'row'}, K.field(T('Category'), cat), K.field(T('State'), st)), K.field(T('Tags'), tags), K.field(T('Article'), body), K.btn(T('Save article'), 'primary', function () {
        SD.post('kb/save', {id: id, title: t.value, body: body.value, category_id: parseInt(cat.value, 10) || null, state: st.value, tags: tags.value}).then(function (r) { K.toast(T('Saved')); SD.go('a/kbedit/' + r.id); }).catch(K.fail);
      }))));
    }).catch(K.fail);
  };

  /* ------------------------------------------------------------ assets */
  var AST = {in_use: ['In use', 'ok'], in_stock: ['In stock', 'info'], repair: ['In repair', 'warn'], retired: ['Retired', 'muted']};
  A.assets = function (mount) {
    var holder = h('div'), kind = '', status = '';
    mount.appendChild(SD.title(T('Assets'), T('Everything IT owns, who has it and what it costs us in tickets.')));
    SD.lookups().then(function (L) {
      var kinds = [''].concat(L.asset_kinds || ['Laptop', 'Desktop', 'Phone', 'Printer', 'Network', 'Server', 'Application']);
      mount.appendChild(SD.chips(kinds.map(function (k) { return [k, k || T('All')]; }), kind, function (v) { kind = v; load(); }));
      mount.appendChild(holder); load();
    });
    function load() {
      SD.get('assets', {kind: kind, status: status}).then(function (rows) {
        K.clear(holder);
        holder.appendChild(K.card(rows.length + ' ' + T('assets'), K.table({cols: [{key: 'tag', label: T('Tag')}, {key: 'name', label: T('Name')}, {key: 'kind', label: T('Type')}, {key: 'owner', label: T('Owner'), render: function (r) { return r.owner || '-'; }}, {key: 'status', label: T('Status'), render: function (r) { var s = AST[r.status] || [r.status, 'info']; return K.badge(T(s[0]), s[1]); }}, {key: 'warranty_end', label: T('Warranty'), render: function (r) { return r.warranty_soon ? h('b', {class: 'majtag'}, r.warranty_end) : (r.warranty_end || '-'); }}, {key: 'incidents', label: T('Incidents')}], rows: rows, search: true, pageSize: 12, onRow: function (r) { SD.go('a/asset/' + r.id); }})));
      }).catch(K.fail);
    }
  };
  A.asset = function (mount) {
    SD.get('asset', {id: SD.arg(2)}).then(function (a) {
      mount.appendChild(h('a', {class: 'btn ghost back', href: '#/a/assets'}, K.icon('chevl', 16), T('Assets')));
      var s = AST[a.status] || [a.status, 'info'];
      mount.appendChild(h('div', {class: 'ticket-head'}, h('div', null, h('small', null, a.tag + ' \u00B7 ' + a.kind), h('h2', null, a.name)), h('div', {class: 'chips2'}, K.badge(T(s[0]), s[1]))));
      var st = K.select([['in_stock', T('In stock')], ['in_use', T('In use')], ['repair', T('In repair')], ['retired', T('Retired')]], a.status);
      var cols = h('div', {class: 'cols2'});
      cols.appendChild(K.card(T('Details'), h('div', null, h('div', {class: 'kv'}, [[T('Owner'), a.owner || '-'], [T('Model'), a.model || '-'], [T('Serial'), a.serial || '-'], [T('Location'), a.location || '-'], [T('Warranty ends'), a.warranty_end || '-'], [T('Criticality'), a.criticality || '-']].map(function (kv) { return h('div', null, h('small', null, kv[0]), h('b', null, String(kv[1]))); })), h('div', {class: 'row'}, st, K.btn(T('Change status'), 'primary', function () { SD.post('asset/status', {id: a.id, status: st.value}).then(function () { SD.done(T('Updated')); }).catch(K.fail); })))));
      function links(rows) { return rows.length ? h('div', {class: 'list'}, rows.map(function (r) { return h('a', {class: 'item', href: '#/a/asset/' + r.id}, K.icon('chain', 16), h('div', {class: 'grow'}, h('b', null, r.tag + ' ' + r.name), h('small', null, r.relation))); })) : h('p', {class: 'muted'}, T('Nothing.')); }
      cols.appendChild(K.card(T('Depends on'), links(a.depends_on)));
      mount.appendChild(cols);
      mount.appendChild(K.card(T('Supports'), links(a.supports)));
      mount.appendChild(K.card(T('Incident history') + ' (' + a.incidents.length + ')', a.incidents.length ? h('div', {class: 'list'}, a.incidents.map(function (c) { return h('a', {class: 'item', href: '#/a/incident/' + c.id}, SD.prio(c.priority), h('div', {class: 'grow'}, h('b', null, c.number), h('small', null, c.short)), SD.state(c.state)); })) : h('p', {class: 'muted'}, T('No incidents.'))));
      if (a.changes.length) mount.appendChild(K.card(T('Changes'), h('div', {class: 'list'}, a.changes.map(function (c) { return h('a', {class: 'item', href: '#/a/change/' + c.id}, K.icon('flash', 16), h('div', {class: 'grow'}, h('b', null, c.number + ' ' + c.title), h('small', null, SD.stamp(c.start_at))), SD.state(c.state)); }))));
    }).catch(K.fail);
  };
  A.cmdb = function (mount) {
    mount.appendChild(SD.title(T('Service map'), T('What depends on what. A red node has an open incident or is in repair.')));
    SD.get('cmdb').then(function (d) {
      var tiers = {}, order = ['Service', 'Application', 'Database', 'Server', 'Network'];
      d.nodes.forEach(function (n) { (tiers[n.kind] = tiers[n.kind] || []).push(n); });
      order.forEach(function (k) {
        if (!tiers[k]) return;
        mount.appendChild(K.card(T(k) + ' (' + tiers[k].length + ')', h('div', {class: 'nodes'}, tiers[k].map(function (n) {
          var deps = d.links.filter(function (l) { return l.child_id === n.id; }).length, subs = d.links.filter(function (l) { return l.parent_id === n.id; }).length;
          return h('a', {class: 'node ' + (n.status === 'repair' ? 'bad' : n.status === 'retired' ? 'off' : ''), href: '#/a/asset/' + n.id}, h('b', null, n.name), h('small', null, n.tag), h('span', null, '\u2191' + deps + '  \u2193' + subs));
        }))));
      });
    }).catch(K.fail);
  };

  /* ------------------------------------------------------------ people and groups */
  A.people = function (mount) {
    mount.appendChild(SD.title(T('People'), T('Directory of employees and IT staff.')));
    SD.get('people').then(function (rows) {
      mount.appendChild(K.card('', K.table({cols: [{key: 'name', label: T('Name'), render: function (r) { return h('span', {class: 'who'}, K.avatar(r.name, 26), ' ', r.name, r.vip ? h('i', {class: 'vip'}, ' VIP') : null); }}, {key: 'title', label: T('Title')}, {key: 'department', label: T('Department')}, {key: 'location', label: T('Location')}, {key: 'role', label: T('Role'), render: function (r) { return K.badge(T(r.role), r.role === 'user' ? 'muted' : r.role === 'agent' ? 'info' : 'ok'); }}, {key: 'manager', label: T('Manager'), render: function (r) { return r.manager || '-'; }}, {key: 'tickets', label: T('Tickets')}], rows: rows, search: true, pageSize: 14})));
    }).catch(K.fail);
  };
  A.groups = function (mount) {
    mount.appendChild(SD.title(T('Assignment groups'), T('Who works which queue, and who is on call.')));
    SD.get('groups').then(function (gs) {
      mount.appendChild(h('div', {class: 'grid2'}, gs.map(function (g) {
        return K.card(g.name, h('div', null, h('p', {class: 'muted'}, g.description || ''), h('div', {class: 'chips2'}, K.badge(g.open + ' ' + T('open'), g.open > 8 ? 'warn' : 'info')), h('div', {class: 'list'}, g.members.map(function (m) { return h('div', {class: 'item'}, K.avatar(m.name, 28), h('div', {class: 'grow'}, h('b', null, m.name), h('small', null, m.title || '')), m.open !== undefined ? K.badge(m.open + '', 'muted') : null); }))));
      })));
    }).catch(K.fail);
  };

  /* ------------------------------------------------------------ dashboard */
  A.dashboard = function (mount) {
    SD.get('dashboard').then(function (d) {
      var k = d.kpi;
      mount.appendChild(SD.title(T('Operations dashboard'), T('Live view for the service desk manager.')));
      mount.appendChild(h('div', {class: 'kpis'}, SD.kpi(T('Open incidents'), k.open, k.unassigned + ' ' + T('unassigned'), '#2D8FDD'), SD.kpi(T('SLA breached'), k.breached, k.warn + ' ' + T('warning'), '#D13B3B', k.breached ? 'down' : ''), SD.kpi(T('Major incidents'), k.major, '', '#F08A24'), SD.kpi(T('Mean time to resolve'), k.mttr, '', '#14766B'), SD.kpi(T('SLA met'), k.sla_met + '%', '', '#62D84E'), SD.kpi(T('Customer satisfaction'), k.csat + ' / 5', '', '#8952A1')));
      if (d.major.length) mount.appendChild(h('div', {class: 'notice bad'}, K.icon('alert', 18), ' ', d.major.map(function (i) { return i.number + ' ' + i.short; }).join('  \u00B7  ')));
      var g1 = h('div', {class: 'cols2'});
      var dl = d.trend.days.map(function (x) { return x.slice(5); });
      g1.appendChild(K.card(T('Opened vs resolved (14 days)'), h('div', null, h('small', {class: 'muted'}, T('Opened')), K.line(d.trend.opened.map(function (v, i) { return {label: dl[i], value: v}; })), h('small', {class: 'muted'}, T('Resolved')), K.line(d.trend.resolved.map(function (v, i) { return {label: dl[i], value: v}; })))));
      g1.appendChild(K.card(T('Active by priority'), h('div', {class: 'donutwrap'}, K.donut(d.by_priority.map(function (p) { return {label: 'P' + p.priority + ' ' + T(p.name), value: p.n, color: p.color}; })), K.legend(d.by_priority.map(function (p) { return {label: 'P' + p.priority + ' ' + T(p.name), value: p.n, color: p.color}; })))));
      mount.appendChild(g1);
      var g2 = h('div', {class: 'cols2'});
      g2.appendChild(K.card(T('By category'), SD.barRows(d.by_category.map(function (c) { return [c.name, c.n]; }), '#14766B')));
      g2.appendChild(K.card(T('By group'), SD.barRows(d.by_group.map(function (c) { return [c.name, c.n]; }), '#2D8FDD')));
      mount.appendChild(g2);
      var g3 = h('div', {class: 'cols2'});
      g3.appendChild(K.card(T('Agent load'), SD.barRows(d.load.map(function (c) { return [c.name, c.n]; }), '#F08A24')));
      g3.appendChild(K.card(T('Problem assets (30 days)'), d.top_assets.length ? h('div', {class: 'list'}, d.top_assets.map(function (a) { return h('a', {class: 'item', href: '#/a/asset/' + a.id}, K.icon('laptop', 16), h('div', {class: 'grow'}, h('b', null, a.tag + ' ' + a.name)), K.badge(a.n + ' ' + T('incidents'), 'warn')); })) : h('p', {class: 'muted'}, T('None.'))));
      mount.appendChild(g3);
      mount.appendChild(K.card(T('Hottest tickets'), SD.incTable(d.hot, {pageSize: 8})));
    }).catch(K.fail);
  };

  /* ------------------------------------------------------------ reports */
  A.reports = function (mount) {
    SD.get('reports').then(function (r) {
      mount.appendChild(SD.title(T('Reports'), T('Performance, quality and housekeeping.')));
      var c1 = h('div', {class: 'cols2'});
      c1.appendChild(K.card(T('Agent performance'), K.table({cols: [{key: 'name', label: T('Agent')}, {key: 'solved', label: T('Solved')}, {key: 'avg', label: T('Average time')}], rows: r.agents, pageSize: 12}), K.btn(T('Export CSV'), 'ghost', function () { K.csv('agents.csv', [{key: 'name', label: 'Agent'}, {key: 'solved', label: 'Solved'}, {key: 'avg', label: 'Average time'}], r.agents); }, 'download')));
      c1.appendChild(K.card(T('SLA by priority (resolution)'), h('div', null, r.sla.map(function (s) { var tot = s.met + s.breached, pct = tot ? Math.round(100 * s.met / tot) : 100; return h('div', {class: 'slabar sla-' + (pct >= 90 ? 'ok' : pct >= 75 ? 'warn' : 'breached')}, h('div', {class: 'slabar-top'}, h('b', null, 'P' + s.priority), h('span', null, pct + '% (' + s.met + '/' + tot + ')')), h('div', {class: 'track'}, h('i', {style: {width: pct + '%'}}))); }))));
      mount.appendChild(c1);
      var c2 = h('div', {class: 'cols2'});
      c2.appendChild(K.card(T('Customer ratings'), SD.barRows(r.csat.map(function (s) { return ['\u2605'.repeat(s.score), s.n]; }), '#F2C037')));
      c2.appendChild(K.card(T('Where tickets come from'), SD.barRows(r.by_channel.map(function (s) { return [T(s.name), s.n]; }), '#2D8FDD')));
      mount.appendChild(c2);
      var c3 = h('div', {class: 'cols2'});
      c3.appendChild(K.card(T('Resolution codes'), SD.barRows(r.by_resolution.map(function (s) { return [s.name, s.n]; }), '#14766B')));
      c3.appendChild(K.card(T('Requested most'), SD.barRows(r.requests_by_item.map(function (s) { return [s.name, s.n]; }), '#8952A1')));
      mount.appendChild(c3);
      mount.appendChild(K.card(T('Top knowledge articles'), h('div', {class: 'list'}, r.kb_top.map(function (a) { return h('div', {class: 'item'}, K.icon('book', 16), h('div', {class: 'grow'}, h('b', null, a.number + ' ' + a.title)), K.badge(a.views + ' ' + T('views'), 'info')); }))));
      if (r.kb_stale.length) mount.appendChild(K.card(T('Stale articles to review'), h('div', {class: 'list'}, r.kb_stale.map(function (a) { return h('a', {class: 'item', href: '#/a/kbedit/' + a.id}, K.icon('book', 16), h('div', {class: 'grow'}, h('b', null, a.number + ' ' + a.title)), K.badge(T('Stale'), 'warn')); }))));
      if (r.reopened.length) mount.appendChild(K.card(T('Reopened incidents'), h('div', {class: 'list'}, r.reopened.map(function (a) { return h('div', {class: 'item'}, h('div', {class: 'grow'}, h('b', null, a.number), h('small', null, a.short)), K.badge(a.reopen_count + 'x', 'bad')); }))));
      if (r.warranty.length) mount.appendChild(K.card(T('Warranty ending soon'), h('div', {class: 'list'}, r.warranty.map(function (a) { return h('a', {class: 'item', href: '#/a/asset/' + a.id}, K.icon('laptop', 16), h('div', {class: 'grow'}, h('b', null, a.tag + ' ' + a.name)), K.badge(a.warranty_end, 'warn')); }))));
    }).catch(K.fail);
  };

  /* ------------------------------------------------------------ settings and activity */
  A.settings = function (mount) {
    Promise.all([SD.get('lookups'), SD.get('sla')]).then(function (res) {
      var st = res[0].settings || {}, sla = res[1], admin = SD.me && SD.me.role === 'admin';
      mount.appendChild(SD.title(T('SLA and settings'), admin ? T('Only an admin can save changes.') : T('Read only. Ask an admin to change these.')));
      var f = {company: K.input({value: st.company || ''}), auto: K.input({value: st.auto_close_days || '', type: 'number'}), fs: K.input({value: st.freeze_start || '', placeholder: '2026-12-20'}), fe: K.input({value: st.freeze_end || '', placeholder: '2027-01-02'})};
      var slaIn = sla.map(function (s) { return {s: s, el: K.input({value: s.minutes, type: 'number'})}; });
      mount.appendChild(K.card(T('Service desk'), h('div', {class: 'form'}, K.field(T('Company'), f.company), K.field(T('Auto-close resolved incidents after (days)'), f.auto), h('div', {class: 'row'}, K.field(T('Change freeze starts'), f.fs), K.field(T('Change freeze ends'), f.fe)))));
      mount.appendChild(K.card(T('SLA targets (minutes)'), h('div', {class: 'slatable'}, h('div', {class: 'slarow head'}, h('b', null, T('Priority')), h('b', null, T('Response')), h('b', null, T('Resolution'))), [1, 2, 3, 4, 5].map(function (p) {
        var r = slaIn.filter(function (x) { return x.s.priority === p && x.s.kind === 'response'; })[0], s = slaIn.filter(function (x) { return x.s.priority === p && x.s.kind === 'resolution'; })[0];
        return h('div', {class: 'slarow'}, SD.prio(p), r ? r.el : '-', s ? s.el : '-');
      }))));
      var row = h('div', {class: 'btnrow'}, K.btn(T('Save settings'), 'primary', function () {
        SD.post('settings/save', {company: f.company.value, auto_close_days: f.auto.value, freeze_start: f.fs.value, freeze_end: f.fe.value, sla: slaIn.map(function (x) { return {priority: x.s.priority, kind: x.s.kind, minutes: parseInt(x.el.value, 10) || 0}; })}).then(function () { SD.cache = null; SD.done(T('Saved')); }).catch(K.fail);
      }), K.btn(T('Close resolved incidents now'), 'ghost', function () { SD.post('autoclose', {}).then(function (r) { K.toast(r.closed + ' ' + T('closed')); }).catch(K.fail); }, 'check'));
      mount.appendChild(row);
    }).catch(K.fail);
  };
  A.activity = function (mount) {
    mount.appendChild(SD.title(T('Activity log'), T('Every change, who made it and when.')));
    SD.get('activity').then(function (rows) {
      mount.appendChild(K.card('', K.table({cols: [{key: 'at', label: T('When'), render: function (r) { return SD.stamp(r.at); }}, {key: 'actor', label: T('Who'), render: function (r) { return r.actor || T('System'); }}, {key: 'action', label: T('Action')}, {key: 'subject', label: T('Subject')}, {key: 'detail', label: T('Detail')}], rows: rows, search: true, pageSize: 15})));
    }).catch(K.fail);
  };
})();
