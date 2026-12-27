/* ServeDesk web app, part 3: the IT console, service operations (workspace, incidents, problems, changes, requests, approvals). */
(function () {
  'use strict';
  var h = K.h, SD = window.SD, A = SD.A, T = SD.T;
  K.registerIcon('bulb', 'M9 18h6M10 21h4M12 3a6 6 0 00-4 10.500V16h8v-2.500A6 6 0 0012 3z');

  /* The list reads worst first: breached, then warning, then the rest, and inside each band the
     ticket with the least time left comes first, then the oldest. */
  SD.byUrgency = function (rows) {
    function band(r) {
      if (r.state === 'solved') return 4;
      var m = {breached: 0, warn: 1, paused: 2, ok: 3, met: 4};
      return m[r.sla] === undefined ? 3 : m[r.sla];
    }
    return (rows || []).slice().sort(function (a, b) {
      var d = band(a) - band(b);
      if (d) return d;
      var la = typeof a.sla_left_min === 'number' ? a.sla_left_min : 1e9;
      var lb = typeof b.sla_left_min === 'number' ? b.sla_left_min : 1e9;
      if (la !== lb) return la - lb;
      return String(a.opened) < String(b.opened) ? -1 : String(a.opened) > String(b.opened) ? 1 : 0;
    });
  };

  SD.incTable = function (rows, opt) {
    opt = opt || {};
    return K.table({cols: [
      {key: 'priority', label: T('Priority'), render: function (r) { return SD.prio(r.priority); }},
      {key: 'number', label: T('Number'), render: function (r) { return h('span', {style: {whiteSpace: 'nowrap'}}, r.number, r.major ? h('b', {class: 'majtag'}, ' MAJOR') : null); }},
      {key: 'short', label: T('Short description')},
      {key: 'caller', label: T('Caller'), render: function (r) { return h('span', null, r.caller, r.caller_vip ? h('i', {class: 'vip'}, ' VIP') : null); }},
      {key: 'state', label: T('State'), render: function (r) { return SD.state(r.state); }},
      {key: 'assignee', label: T('Assigned to'), render: function (r) { return r.assignee || h('em', {class: 'muted'}, T('Unassigned')); }},
      {key: 'sla', label: T('SLA'), render: function (r) { return r.state === 'solved' ? '-' : SD.sla(r.sla, r.sla_left); }},
      {key: 'opened', label: T('Age'), render: function (r) { return h('span', {style: {whiteSpace: 'nowrap'}}, SD.ago(r.opened)); }}], rows: SD.byUrgency(rows), search: true, pageSize: opt.pageSize || 12, onRow: function (r) { SD.go('a/incident/' + r.id); }, empty: T('No incidents match.')});
  };

  /* ------------------------------------------------------------ workspace */
  A.workspace = function (mount) {
    SD.get('workspace').then(function (d) {
      mount.appendChild(SD.title(T('My workspace'), (SD.me ? SD.me.name + ' \u00B7 ' : '') + T('Your queue and what needs you first.'), K.btn(T('New incident'), 'primary', function () { SD.newIncident(); }, 'plus')));
      mount.appendChild(h('div', {class: 'kpis'}, SD.kpi(T('Assigned to me'), d.mine_total, '', '#14766B'), SD.kpi(T('Group queue'), d.queue_total, T('unassigned'), '#2D8FDD'), SD.kpi(T('SLA at risk or breached'), d.breaching_total, '', '#D13B3B', d.breaching_total ? 'down' : ''), SD.kpi(T('Waiting for my approval'), d.approvals, '', '#F08A24'), SD.kpi(T('Unread'), d.unread, '', '#8952A1')));
      if (d.on_call.length) mount.appendChild(h('div', {class: 'notice'}, K.icon('shield', 18), ' ', T('You are on call:') + ' ' + d.on_call.map(function (o) { return o.group_name + ' ' + SD.day(o.starts) + ' - ' + SD.day(o.ends); }).join(', ')));
      mount.appendChild(K.card(T('Assigned to me'), d.mine.length ? SD.incTable(d.mine, {pageSize: 8}) : SD.empty('check', T('Nothing assigned'), T('Pick something from the group queue.'))));
      mount.appendChild(K.card(T('Group queue (unassigned)'), d.queue.length ? K.table({cols: [{key: 'priority', label: T('Priority'), render: function (r) { return SD.prio(r.priority); }}, {key: 'number', label: T('Number')}, {key: 'short', label: T('Short description')}, {key: 'group_name', label: T('Group')}, {key: 'opened', label: T('Opened'), render: function (r) { return SD.ago(r.opened); }},
        {key: 'x', label: '', render: function (r) { return K.btn(T('Take it'), 'primary', function (e) { e.stopPropagation(); SD.post('incident/assign', {id: r.id, group_id: r.group_id, assignee_id: SD.user()}).then(function () { SD.done(r.number + ' ' + T('is yours')); }).catch(K.fail); }); }}], rows: d.queue, pageSize: 8, onRow: function (r) { SD.go('a/incident/' + r.id); }}) : h('p', {class: 'muted'}, T('The queue is empty.'))));
      if (d.changes.length) mount.appendChild(K.card(T('My changes'), h('div', {class: 'list'}, d.changes.map(function (c) { return h('a', {class: 'item', href: '#/a/change/' + c.id}, K.icon('flash', 18), h('div', {class: 'grow'}, h('b', null, c.number + '  ' + c.title), h('small', null, SD.stamp(c.start_at))), SD.state(c.state)); }))));
    }).catch(K.fail);
  };

  /* ------------------------------------------------------------ incident list */
  A.incidents = function (mount) {
    var holder = h('div'), view = 'active', L = null;
    var views = [['active', T('All active')], ['mine', T('Assigned to me')], ['unassigned', T('Unassigned')], ['P1', T('Critical (P1/P2)')], ['breached', T('SLA breached')], ['hold', T('Pending')], ['resolved', T('Solved')]];
    mount.appendChild(SD.title(T('Incidents'), T('Every ticket, filtered the way you work.'), K.btn(T('New incident'), 'primary', function () { SD.newIncident(); }, 'plus')));
    mount.appendChild(SD.chips(views, view, function (v) { view = v; load(); }));
    mount.appendChild(holder);
    function load() {
      var p = {};
      if (view === 'active' || view === 'unassigned' || view === 'breached' || view === 'P1' || view === 'mine') p.state = 'active';
      if (view === 'hold') p.state = 'pending';
      if (view === 'resolved') p.state = 'solved';
      if (view === 'mine') p.assignee = SD.user();
      if (view === 'breached') p.sla = 'breached';
      SD.get('incidents', p).then(function (rows) {
        if (view === 'unassigned') rows = rows.filter(function (r) { return !r.assignee_id; });
        if (view === 'P1') rows = rows.filter(function (r) { return r.priority <= 2; });
        K.clear(holder); holder.appendChild(K.card(rows.length + ' ' + T('incidents'), SD.incTable(rows), K.btn(T('Export CSV'), 'ghost', function () { K.csv('incidents.csv', [{key: 'number', label: 'Number'}, {key: 'short', label: 'Short description'}, {key: 'priority', label: 'Priority'}, {key: 'state', label: 'State'}, {key: 'caller', label: 'Caller'}, {key: 'group_name', label: 'Group'}, {key: 'assignee', label: 'Assignee'}, {key: 'opened', label: 'Opened'}], rows); }, 'download')));
      }).catch(K.fail);
    }
    load();
  };

  /* One click from the stock replies into the reply box. */
  SD.cannedPicker = function (list, note) {
    if (!list || !list.length) return null;
    var sel = K.select([['', T('Canned reply') + ' \u2026']].concat(list.map(function (c) { return [c.id, c.title]; })), '', {onchange: function () {
      var c = list.filter(function (x) { return String(x.id) === String(sel.value); })[0];
      if (!c) return;
      note.value = c.body;
      note.focus();
      sel.value = '';
    }});
    return h('div', {class: 'cannedrow'}, sel);
  };

  /* ------------------------------------------------------------ incident form */
  A.incident = function (mount) {
    SD.lookups().then(function (L) { return SD.get('incident', {id: SD.arg(2)}).then(function (i) { draw(mount, L, i); }); }).catch(K.fail);
  };
  var FLOW = ['new', 'open', 'pending', 'solved'];
  function draw(mount, L, i) {
    var closed = i.state === 'solved' && (i.stage === 'closed' || i.stage === 'canceled');
    mount.appendChild(h('a', {class: 'btn ghost back', href: '#/a/incidents'}, K.icon('chevl', 16), T('Incidents')));
    mount.appendChild(h('div', {class: 'ticket-head'}, h('div', null, h('small', null, i.number + (i.major ? '  \u00B7  MAJOR INCIDENT' : '')), h('h2', null, i.short)), h('div', {class: 'chips2'}, SD.prio(i.priority), SD.state(i.state))));
    if (i.major) mount.appendChild(h('div', {class: 'notice bad'}, K.icon('alert', 18), ' ', T('Major incident: group leads and managers were notified. It cannot be put on hold.')));
    var idx = FLOW.indexOf(i.state);
    mount.appendChild(h('div', {class: 'ribbon'}, FLOW.map(function (s, k) { return h('div', {class: 'rb ' + (i.stage === 'canceled' ? '' : k < idx ? 'done' : k === idx ? 'now' : '')}, SD.stateLabel(s)); })));
    var acts = h('div', {class: 'btnrow'});
    i.next_states.forEach(function (s) {
      var label = {open: i.state === 'solved' ? T('Reopen') : T('Start work'), pending: T('Put on hold'), solved: T('Resolve')}[s] || s;
      acts.appendChild(K.btn(label, s === 'solved' ? 'primary' : 'ghost', function () { stateAction(i, s); }));
    });
    if (i.state !== 'solved') acts.appendChild(K.btn(T('Cancel incident'), 'ghost danger', function () { stateAction(i, 'cancel'); }));
    mount.appendChild(acts);
    var cols = h('div', {class: 'cols2 tk'}), main = h('div'), side = h('div');
    function sel(opts, v) { return K.select(opts, v); }
    var grp = sel([['', '-']].concat(L.groups.map(function (g) { return [g.id, g.name]; })), i.group_id || '');
    var asg = sel([['', T('Unassigned')]].concat(L.agents.map(function (a) { return [a.id, a.name]; })), i.assignee_id || '');
    var imp = sel([[1, '1 - ' + T('High')], [2, '2 - ' + T('Medium')], [3, '3 - ' + T('Low')]], i.impact), urg = sel([[1, '1 - ' + T('High')], [2, '2 - ' + T('Medium')], [3, '3 - ' + T('Low')]], i.urgency);
    var form = h('div', {class: 'form snform'},
      h('div', {class: 'row'}, K.field(T('Caller'), h('input', {value: i.caller, disabled: true})), K.field(T('Category'), h('input', {value: i.category || '-', disabled: true}))),
      h('div', {class: 'row'}, K.field(T('Impact'), imp), K.field(T('Urgency'), urg)),
      h('div', {class: 'row'}, K.field(T('Assignment group'), grp), K.field(T('Assigned to'), asg)),
      h('div', {class: 'row'}, K.field(T('Asset'), h('input', {value: i.asset ? i.asset_tag + ' ' + i.asset : '-', disabled: true})), K.field(T('Channel'), h('input', {value: i.channel, disabled: true}))),
      K.field(T('Description'), h('textarea', {rows: 3, disabled: true}, i.description)));
    function saveAssign() { SD.post('incident/assign', {id: i.id, group_id: parseInt(grp.value, 10) || null, assignee_id: parseInt(asg.value, 10) || null}).then(function () { SD.done(T('Saved')); }).catch(K.fail); }
    function savePrio() { SD.post('incident/priority', {id: i.id, impact: parseInt(imp.value, 10), urgency: parseInt(urg.value, 10)}).then(function () { SD.done(T('Priority updated')); }).catch(K.fail); }
    var quick = h('div', {class: 'btnrow'},
      K.btn(T('Update priority'), 'ghost', savePrio), K.btn(T('Save assignment'), 'ghost', saveAssign),
      K.btn(T('Assign to me'), 'ghost', function () { asg.value = SD.user(); saveAssign(); }), K.btn(T('Auto-assign'), 'ghost', function () { SD.post('incident/auto-assign', {id: i.id}).then(function () { SD.done(T('Assigned to the least loaded person')); }).catch(K.fail); }, 'flash'));
    if (closed) { K.$$('select', form).forEach(function (s) { s.disabled = true; }); quick = h('div'); }
    main.appendChild(K.card(T('Incident'), h('div', null, form, quick)));
    var kind = 'work_note', note = h('textarea', {rows: 3, placeholder: T('Write a work note (only IT sees it)')}), canned = SD.cannedPicker(i.canned, note), kindTabs = SD.tabs([['work_note', T('Work note (internal)')], ['comment', T('Customer comment')]], kind, function (k) { kind = k; note.placeholder = k === 'work_note' ? T('Write a work note (only IT sees it)') : T('Write a reply the caller will see'); });
    var stream = h('div', {class: 'stream'});
    i.updates.forEach(function (u) { stream.appendChild(h('div', {class: 'su ' + u.kind}, K.avatar(u.author, 30), h('div', null, h('div', {class: 'su-top'}, h('b', null, u.kind === 'system' ? T('System') : u.author), h('small', null, (u.kind === 'work_note' ? T('Work note') : u.kind === 'comment' ? T('Customer comment') : T('System')) + ' \u00B7 ' + SD.stamp(u.created))), h('p', null, u.body)))); });
    main.appendChild(K.card(T('Activity'), h('div', null, closed ? null : h('div', {class: 'reply'}, kindTabs, canned, note, K.btn(T('Post'), 'primary', function () { SD.post('incident/comment', {id: i.id, body: note.value, kind: kind}).then(function () { SD.done(T('Posted')); }).catch(K.fail); })), stream)));
    if (i.resolution_notes) main.appendChild(K.card(T('Resolution'), h('div', null, h('p', null, h('b', null, i.resolution_code), ' \u00B7 ' + SD.stamp(i.resolved)), h('p', null, i.resolution_notes), (i.state === 'resolved' || i.state === 'closed') && !i.kb_id ? K.btn(T('Create knowledge article'), 'ghost', function () { SD.post('incident/kb', {id: i.id}).then(function (a) { K.toast(a.number + ' ' + T('drafted')); SD.go('a/kbedit/' + a.id); }).catch(K.fail); }, 'book') : i.kb_id ? h('a', {href: '#/a/kbedit/' + i.kb_id}, T('Open the article')) : null)));
    side.appendChild(K.card(T('SLA clocks'), h('div', null, i.clocks.map(SD.slaBar))));
    side.appendChild(K.card(T('Caller'), h('div', {class: 'callercard'}, K.avatar(i.caller, 44), h('div', null, h('b', null, i.caller, i.caller_vip ? h('i', {class: 'vip'}, ' VIP') : null), h('small', null, i.caller_dept + ' \u00B7 ' + (i.caller_location || ''))))));
    var rel = h('div', {class: 'list'});
    if (i.problem_number) rel.appendChild(h('a', {class: 'item', href: '#/a/problem/' + i.problem_id}, K.icon('wrench', 16), h('div', {class: 'grow'}, h('b', null, i.problem_number), h('small', null, T('Linked problem')))));
    if (i.parent_id) rel.appendChild(h('a', {class: 'item', href: '#/a/incident/' + i.parent_id}, K.icon('chain', 16), h('div', {class: 'grow'}, h('b', null, T('Parent incident')))));
    i.children.forEach(function (c) { rel.appendChild(h('a', {class: 'item', href: '#/a/incident/' + c.id}, SD.prio(c.priority), h('div', {class: 'grow'}, h('b', null, c.number), h('small', null, c.short)), SD.state(c.state))); });
    var relBtns = h('div', {class: 'btnrow'});
    if (!closed) {
      relBtns.appendChild(K.btn(T('Link problem'), 'ghost', function () { linkProblem(i); }, 'wrench'));
      relBtns.appendChild(K.btn(T('Link parent'), 'ghost', function () { var v = K.input({placeholder: 'INC0000123 id'}); var m = K.modal(T('Link to a parent incident'), K.field(T('Parent incident id (number from the list URL)'), v), [K.btn(T('Link'), 'primary', function () { SD.post('incident/parent', {id: i.id, parent_id: parseInt(v.value, 10)}).then(function () { m.close(); SD.done(T('Linked')); }).catch(K.fail); })]); }, 'chain'));
    }
    side.appendChild(K.card(T('Related'), h('div', null, rel.childNodes.length ? rel : h('p', {class: 'muted'}, T('Nothing linked yet.')), relBtns)));
    if ((i.related_kb || []).length) side.appendChild(K.card(T('Suggested knowledge'), h('div', {class: 'list'}, i.related_kb.map(function (a) { return h('a', {class: 'item', href: '#/a/kbedit/' + a.id}, K.icon('book', 16), h('div', {class: 'grow'}, a.title)); }))));
    if (i.survey) side.appendChild(K.card(T('Customer rating'), h('p', null, '\u2605'.repeat(i.survey.score) + ' ' + (i.survey.comment || ''))));
    cols.appendChild(main); cols.appendChild(side); mount.appendChild(cols);
  }
  function linkProblem(i) {
    SD.get('problems').then(function (ps) {
      var s = K.select(ps.filter(function (p) { return ['resolved', 'closed'].indexOf(p.state) < 0; }).map(function (p) { return [p.id, p.number + '  ' + p.title]; }), '');
      var m = K.modal(T('Link to a problem'), K.field(T('Problem'), s), [K.btn(T('Link'), 'primary', function () { SD.post('incident/problem', {id: i.id, problem_id: parseInt(s.value, 10)}).then(function () { m.close(); SD.done(T('Linked')); }).catch(K.fail); })]);
    }).catch(K.fail);
  }
  function stateAction(i, s) {
    if (s === 'cancel') {
      var why2 = K.input({placeholder: T('Why is it being cancelled?')});
      var mc = K.modal(T('Cancel incident'), h('div', null, h('p', {class: 'muted'}, T('A cancelled ticket lands in Solved with its reason kept on the record.')), K.field(T('Reason'), why2)), [K.btn(T('Cancel'), 'ghost', function () { mc.close(); }), K.btn(T('Cancel incident'), 'danger', function () { mc.close(); SD.post('incident/state', {id: i.id, cancel: true, note: why2.value}).then(function () { SD.done(T('Updated')); }).catch(K.fail); })]);
    } else if (s === 'pending') {
      var why = K.select([['awaiting_caller', T('Awaiting caller')], ['awaiting_vendor', T('Awaiting vendor')], ['awaiting_change', T('Awaiting change')], ['awaiting_problem', T('Awaiting problem')]], 'awaiting_caller');
      var m = K.modal(T('Put on hold'), h('div', null, h('p', {class: 'muted'}, T('The SLA clocks pause while it is on hold.')), K.field(T('Reason'), why)), [K.btn(T('Put on hold'), 'primary', function () { SD.post('incident/state', {id: i.id, state: 'on_hold', reason: why.value}).then(function () { m.close(); SD.done(T('On hold')); }).catch(K.fail); })]);
    } else if (s === 'solved') {
      var code = K.select([['', T('Choose a code')]].concat(['Fixed by agent', 'Restarted service', 'Replaced hardware', 'User training', 'Password reset', 'Configuration change', 'Workaround given', 'Vendor fix', 'Cannot reproduce'].map(function (c) { return [c, c]; })), ''), notes = h('textarea', {rows: 4, placeholder: T('What fixed it? The caller will read this.')});
      var m2 = K.modal(T('Resolve incident'), h('div', null, K.field(T('Resolution code'), code), K.field(T('Resolution notes'), notes)), [K.btn(T('Resolve'), 'primary', function () { SD.post('incident/state', {id: i.id, state: 'resolved', code: code.value, notes: notes.value}).then(function () { m2.close(); SD.done(T('Resolved')); }).catch(K.fail); })]);
    } else {
      SD.post('incident/state', {id: i.id, state: s}).then(function () { SD.done(T('Updated')); }).catch(K.fail);
    }
  }

  /* ------------------------------------------------------------ problems */
  A.problems = function (mount) {
    mount.appendChild(SD.title(T('Problems'), T('Find the root cause behind repeated incidents.'), K.btn(T('New problem'), 'primary', function () {
      var t = K.input({placeholder: T('Problem title')}), d = h('textarea', {rows: 3}), m = K.modal(T('New problem'), h('div', null, K.field(T('Title'), t), K.field(T('Description'), d)), [K.btn(T('Create'), 'primary', function () { SD.post('problem/create', {title: t.value, description: d.value}).then(function (p) { m.close(); SD.go('a/problem/' + p.id); }).catch(K.fail); })]);
    }, 'plus')));
    SD.get('problems').then(function (rows) {
      mount.appendChild(K.card('', K.table({cols: [{key: 'priority', label: T('Priority'), render: function (r) { return SD.prio(r.priority); }}, {key: 'number', label: T('Number')}, {key: 'title', label: T('Title')}, {key: 'state', label: T('State'), render: function (r) { return SD.state(r.state); }}, {key: 'incidents', label: T('Incidents')}, {key: 'group_name', label: T('Group')}, {key: 'assignee', label: T('Assigned to')}], rows: rows, search: true, pageSize: 12, onRow: function (r) { SD.go('a/problem/' + r.id); }})));
    }).catch(K.fail);
  };
  A.problem = function (mount) {
    SD.get('problem', {id: SD.arg(2)}).then(function (p) {
      mount.appendChild(h('a', {class: 'btn ghost back', href: '#/a/problems'}, K.icon('chevl', 16), T('Problems')));
      mount.appendChild(h('div', {class: 'ticket-head'}, h('div', null, h('small', null, p.number), h('h2', null, p.title)), h('div', {class: 'chips2'}, SD.prio(p.priority), SD.state(p.state))));
      var flow = ['new', 'analysis', 'known_error', 'resolved', 'closed'], idx = flow.indexOf(p.state);
      mount.appendChild(h('div', {class: 'ribbon'}, flow.map(function (s, k) { return h('div', {class: 'rb ' + (k < idx ? 'done' : k === idx ? 'now' : '')}, SD.stateLabel(s)); })));
      var root = h('textarea', {rows: 3}, p.root_cause), work = h('textarea', {rows: 3}, p.workaround), st = K.select(flow.map(function (s) { return [s, SD.stateLabel(s)]; }), p.state);
      mount.appendChild(K.card(T('Analysis'), h('div', {class: 'form'}, K.field(T('State'), st), K.field(T('Root cause'), root), K.field(T('Workaround'), work), h('p', {class: 'muted'}, T('A known error needs a workaround. A resolved problem needs a root cause.')), K.btn(T('Save'), 'primary', function () { SD.post('problem/save', {id: p.id, state: st.value, root_cause: root.value, workaround: work.value}).then(function () { SD.done(T('Saved')); }).catch(K.fail); }))));
      mount.appendChild(K.card(T('Linked incidents') + ' (' + p.incidents.length + ')', p.incidents.length ? h('div', {class: 'list'}, p.incidents.map(function (c) { return h('a', {class: 'item', href: '#/a/incident/' + c.id}, SD.prio(c.priority), h('div', {class: 'grow'}, h('b', null, c.number), h('small', null, c.short)), SD.state(c.state)); })) : h('p', {class: 'muted'}, T('None yet.'))));
    }).catch(K.fail);
  };

  /* ------------------------------------------------------------ changes */
  A.changes = function (mount) {
    mount.appendChild(SD.title(T('Changes'), T('Plan risky work, get it approved, then do it.'), K.btn(T('New change'), 'primary', function () { changeForm(null); }, 'plus')));
    SD.get('changes').then(function (rows) {
      var open = rows.filter(function (c) { return ['closed', 'canceled'].indexOf(c.state) < 0; });
      mount.appendChild(K.card(T('Change calendar'), h('div', {class: 'chgcal'}, open.slice(0, 10).map(function (c) { return h('a', {class: 'chg k-' + c.kind, href: '#/a/change/' + c.id}, h('b', null, SD.stamp(c.start_at)), h('span', null, c.title), h('small', null, c.number + ' \u00B7 ' + T(c.risk) + ' ' + T('risk'))); }))));
      mount.appendChild(K.card(T('All changes'), K.table({cols: [{key: 'number', label: T('Number')}, {key: 'title', label: T('Title')}, {key: 'kind', label: T('Type'), render: function (r) { return K.badge(T(r.kind), r.kind === 'emergency' ? 'bad' : r.kind === 'standard' ? 'ok' : 'info'); }}, {key: 'risk', label: T('Risk'), render: function (r) { return K.badge(T(r.risk), r.risk === 'high' ? 'bad' : r.risk === 'moderate' ? 'warn' : 'ok'); }}, {key: 'state', label: T('State'), render: function (r) { return SD.state(r.state); }}, {key: 'asset', label: T('Asset')}, {key: 'start_at', label: T('Planned start'), render: function (r) { return SD.stamp(r.start_at); }}], rows: rows, search: true, pageSize: 12, onRow: function (r) { SD.go('a/change/' + r.id); }})));
    }).catch(K.fail);
  };
  function changeForm(c) {
    SD.lookups().then(function (L) {
      c = c || {kind: 'normal', risk: 'moderate', title: '', description: '', start_at: '', end_at: '', backout_plan: '', test_plan: '', asset_id: '', group_id: ''};
      var f = {title: K.input({value: c.title}), kind: K.select([['standard', T('Standard')], ['normal', T('Normal')], ['emergency', T('Emergency')]], c.kind), risk: K.select([['low', T('Low')], ['moderate', T('Moderate')], ['high', T('High')]], c.risk),
        start: K.input({value: c.start_at, placeholder: '2026-12-05 22:00'}), end: K.input({value: c.end_at, placeholder: '2026-12-05 23:30'}), desc: h('textarea', {rows: 3}, c.description), back: h('textarea', {rows: 2}, c.backout_plan), test: h('textarea', {rows: 2}, c.test_plan),
        asset: K.select([['', '-']].concat(L.assets.map(function (a) { return [a.id, a.tag + ' ' + a.name]; })), c.asset_id || ''), group: K.select([['', '-']].concat(L.groups.map(function (g) { return [g.id, g.name]; })), c.group_id || '')};
      var m = K.modal(c.id ? T('Edit change') : T('New change'), h('div', {class: 'form'}, K.field(T('Title'), f.title), h('div', {class: 'row'}, K.field(T('Type'), f.kind), K.field(T('Risk'), f.risk)), h('div', {class: 'row'}, K.field(T('Planned start'), f.start), K.field(T('Planned end'), f.end)), h('div', {class: 'row'}, K.field(T('Asset'), f.asset), K.field(T('Group'), f.group)), K.field(T('Description'), f.desc), K.field(T('Backout plan'), f.back), K.field(T('Test plan'), f.test)),
        [K.btn(T('Save'), 'primary', function () { SD.post('change/save', {id: c.id || 0, title: f.title.value, kind: f.kind.value, risk: f.risk.value, start_at: f.start.value, end_at: f.end.value, description: f.desc.value, backout_plan: f.back.value, test_plan: f.test.value, asset_id: parseInt(f.asset.value, 10) || null, group_id: parseInt(f.group.value, 10) || null}).then(function (r) { m.close(); K.toast(r.number + ' ' + T('saved')); SD.go('a/change/' + r.id); K.refresh(); }).catch(K.fail); })], {wide: true});
    });
  }
  A.change = function (mount) {
    SD.get('change', {id: SD.arg(2)}).then(function (c) {
      mount.appendChild(h('a', {class: 'btn ghost back', href: '#/a/changes'}, K.icon('chevl', 16), T('Changes')));
      mount.appendChild(h('div', {class: 'ticket-head'}, h('div', null, h('small', null, c.number + ' \u00B7 ' + T(c.kind)), h('h2', null, c.title)), h('div', {class: 'chips2'}, K.badge(T(c.risk) + ' ' + T('risk'), c.risk === 'high' ? 'bad' : c.risk === 'moderate' ? 'warn' : 'ok'), SD.state(c.state))));
      var flow = ['draft', 'authorize', 'scheduled', 'implement', 'review', 'closed'], idx = flow.indexOf(c.state === 'assess' ? 'draft' : c.state);
      mount.appendChild(h('div', {class: 'ribbon'}, flow.map(function (s, k) { return h('div', {class: 'rb ' + (k < idx ? 'done' : k === idx ? 'now' : '')}, SD.stateLabel(s)); })));
      if (c.conflicts.length) mount.appendChild(h('div', {class: 'notice bad'}, K.icon('alert', 18), ' ', c.conflicts.join('. ')));
      var btns = h('div', {class: 'btnrow'}), nextLabel = {draft: T('Submit for approval'), assess: T('Submit for approval'), scheduled: T('Start implementation'), implement: T('Send to review'), review: T('Close with outcome')}[c.state];
      if (nextLabel) btns.appendChild(K.btn(nextLabel, 'primary', function () {
        if (c.state === 'review') { var o = K.input({placeholder: T('Successful, partial or failed')}), m = K.modal(T('Close change'), K.field(T('Outcome'), o), [K.btn(T('Close'), 'primary', function () { SD.post('change/advance', {id: c.id, outcome: o.value}).then(function () { m.close(); SD.done(T('Closed')); }).catch(K.fail); })]); return; }
        SD.post('change/advance', {id: c.id}).then(function () { SD.done(T('Updated')); }).catch(K.fail);
      }));
      if (['draft', 'assess'].indexOf(c.state) >= 0) btns.appendChild(K.btn(T('Edit'), 'ghost', function () { changeForm(c); }));
      if (['closed', 'canceled'].indexOf(c.state) < 0) btns.appendChild(K.btn(T('Cancel change'), 'ghost danger', function () { SD.post('change/advance', {id: c.id, target: 'canceled'}).then(function () { SD.done(T('Canceled')); }).catch(K.fail); }));
      mount.appendChild(btns);
      var cols = h('div', {class: 'cols2'});
      cols.appendChild(K.card(T('Plan'), h('div', {class: 'kv'}, [[T('Planned start'), SD.stamp(c.start_at)], [T('Planned end'), SD.stamp(c.end_at)], [T('Asset'), c.asset || '-'], [T('Group'), c.group_name || '-'], [T('Assigned to'), c.assignee || '-'], [T('Requested by'), c.requester], [T('Backout plan'), c.backout_plan || '-'], [T('Test plan'), c.test_plan || '-'], [T('Outcome'), c.outcome || '-']].map(function (kv) { return h('div', null, h('small', null, kv[0]), h('b', null, kv[1])); }))));
      var ap = h('div', {class: 'list'}, c.approvals.map(function (a) { return h('div', {class: 'item'}, K.avatar(a.approver, 30), h('div', {class: 'grow'}, h('b', null, a.approver), h('small', null, a.comment || (a.decided ? SD.stamp(a.decided) : T('Waiting')))), K.badge(SD.stateLabel(a.state === 'requested' ? 'pending' : a.state), a.state === 'approved' ? 'ok' : a.state === 'rejected' ? 'bad' : 'warn')); }));
      cols.appendChild(K.card(T('Approvals') + ' (' + c.needed + ' ' + T('needed') + ')', c.approvals.length ? ap : h('p', {class: 'muted'}, c.kind === 'standard' ? T('Standard changes are pre-approved by policy.') : T('Approvals are requested when you submit.'))));
      mount.appendChild(cols);
      var tl = h('div', {class: 'list'}, c.tasks.map(function (t) { return h('label', {class: 'item chk'}, h('input', {type: 'checkbox', checked: !!t.done, onchange: function () { SD.post('change/tick', {id: t.id}).then(function () { K.refresh(); }).catch(K.fail); }}), h('div', {class: 'grow'}, h('b', null, t.title), h('small', null, t.assignee || ''))); }));
      var nt = K.input({placeholder: T('Add a task')});
      mount.appendChild(K.card(T('Tasks'), h('div', null, tl, h('div', {class: 'row'}, nt, K.btn(T('Add'), 'ghost', function () { SD.post('change/task', {id: c.id, title: nt.value}).then(function () { K.refresh(); }).catch(K.fail); })))));
    }).catch(K.fail);
  };

  /* ------------------------------------------------------------ requests and approvals */
  A.requests = function (mount) {
    var holder = h('div'), view = 'open';
    mount.appendChild(SD.title(T('Requests'), T('Catalog orders waiting for fulfilment.')));
    mount.appendChild(SD.chips([['open', T('Open')], ['awaiting_approval', T('Awaiting approval')], ['approved', T('Approved')], ['in_progress', T('In progress')], ['fulfilled', T('Fulfilled')], ['', T('All')]], view, function (v) { view = v; load(); }));
    mount.appendChild(holder);
    function load() { SD.get('requests', {state: view}).then(function (r) { K.clear(holder); holder.appendChild(K.card('', SD.requestTable(r, 'a/request/'))); }).catch(K.fail); }
    load();
  };
  A.request = function (mount) { SD.get('request', {id: SD.arg(2)}).then(function (r) { mount.appendChild(SD.requestView(r, 'a/requests', true)); }).catch(K.fail); };
  A.approvals = function (mount) {
    mount.appendChild(SD.title(T('Approvals'), T('Requests and changes waiting for your decision.')));
    SD.get('approvals').then(function (d) {
      mount.appendChild(K.card(T('Waiting for me'), d.open.length ? h('div', {class: 'list'}, d.open.map(function (a) {
        var cm = K.input({placeholder: T('Comment (needed to reject)')});
        return h('div', {class: 'item apr'}, h('div', {class: 'grow'}, h('b', null, a.title), h('small', null, a.detail)), cm, K.btn(T('Approve'), 'primary', function () { SD.post('approval/decide', {id: a.id, approve: true, comment: cm.value}).then(function () { SD.done(T('Approved')); SD.loadMe(); }).catch(K.fail); }), K.btn(T('Reject'), 'ghost danger', function () { SD.post('approval/decide', {id: a.id, approve: false, comment: cm.value}).then(function () { SD.done(T('Rejected')); }).catch(K.fail); }));
      })) : SD.empty('check', T('Nothing to approve'), T('You are all caught up.'))));
      mount.appendChild(K.card(T('Decided'), d.done.length ? h('div', {class: 'list'}, d.done.slice(0, 12).map(function (a) { return h('div', {class: 'item'}, h('div', {class: 'grow'}, h('b', null, a.title), h('small', null, a.comment || SD.stamp(a.decided))), K.badge(SD.stateLabel(a.state), a.state === 'approved' ? 'ok' : 'bad')); })) : h('p', {class: 'muted'}, T('No decisions yet.'))));
    }).catch(K.fail);
  };
})();
