// SPDX-License-Identifier: Apache-2.0
// Thin Team Ledger view adapter over reusable StudioHud components.
// Loads ?data=PATH/ledger_data.js or window.LEDGER_SRC or ../../sample/ledger_data.js.
(function (root) {
  'use strict';

  var KIND_ORDER = ['human', 'cloud-ai', 'community', 'local-model', 'tool', 'code'];
  var KIND_NAME = {
    'human': 'Our human',
    'cloud-ai': 'Cloud AIs',
    'community': 'Communities',
    'local-model': 'Local models',
    'tool': 'Tools',
    'code': 'Plain code'
  };
  var ROLE_COLOR_DARK = {
    built: '#4ea1ff',
    reviewed: '#c084fc',
    judged: '#f472b6',
    challenged: '#fb7185',
    tested: '#2dd4bf',
    published: '#38bdf8',
    claimed: '#facc15',
    'handed off': '#fb923c',
    received: '#eab308',
    reported: '#94a3b8'
  };
  var ROLE_COLOR_LIGHT = {
    built: '#1d4ed8',
    reviewed: '#7e22ce',
    judged: '#a21caf',
    challenged: '#be123c',
    tested: '#0f766e',
    published: '#0369a1',
    claimed: '#a16207',
    'handed off': '#c2410c',
    received: '#854d0e',
    reported: '#475569'
  };

  function rolePalette(lookId) {
    return lookId === 'cartographer-astrolabe' ? ROLE_COLOR_LIGHT : ROLE_COLOR_DARK;
  }

  function famColor(memberId, lookId) {
    var tok = StudioHud.Core.tokensFor(lookId);
    if (memberId === 'claude') return tok['hud-claude'] || '#ff8a4c';
    if (memberId === 'chatgpt') return tok['hud-chatgpt'] || '#3fe0a8';
    if (memberId === 'gemini') return tok['hud-gemini'] || '#63b3ff';
    return tok['f-ink'] || '#e6f7f5';
  }

  var qs = new URLSearchParams(root.location.search);
  var src = qs.get('data') || root.LEDGER_SRC || '../../sample/ledger_data.js';
  if (!/^[\w./-]+\.js$/.test(src)) src = '../../sample/ledger_data.js';

  var s = document.createElement('script');
  s.src = src;
  s.onload = function () { boot(root.LEDGER); };
  s.onerror = function () {
    document.getElementById('hud-root').textContent = 'Could not load ' + src;
  };
  document.head.appendChild(s);

  function boot(L) {
    if (!L) return;
    L.byMember = {};
    L.members.forEach(function (m) { L.byMember[m.member] = m; });
    L.byTask = {};
    L.tasks.forEach(function (t) { L.byTask[t.task] = t; });

    var days = Array.from(new Set(L.usage.map(function (u) { return u.day; }))).sort();
    var dailyTotals = days.map(function (d) {
      return L.usage.filter(function (u) { return u.day === d; })
        .reduce(function (a, u) { return a + (+u.runs || 0) + (+u.bytes || 0) / 50000; }, 0);
    });

    // Pre-index contributions by task and by (task, member)
    var contribByTask = {};
    var cellsByKey = {};
    L.contributions.forEach(function (c) {
      (contribByTask[c.task] = contribByTask[c.task] || []).push(c);
      var k = c.task + '\u0001' + c.member;
      (cellsByKey[k] = cellsByKey[k] || []).push(c);
    });
    Object.keys(contribByTask).forEach(function (tid) {
      contribByTask[tid].sort(function (a, b) { return (a.at || '~').localeCompare(b.at || '~'); });
    });

    var appState = {
      q: '',
      roleFilter: null,
      tab: 'members',
      pick: null, // {kind:'task'|'member', id:string}
      hoveredTask: null,
      minimapApi: null
    };

    var activeCount = L.members.filter(function (m) { return +m.tasks > 0; }).length;
    var shell = StudioHud.Shell.mount(document.getElementById('hud-root'), {
      title: 'Team Ledger',
      subtitle: L.members.length + ' members (' + activeCount + ' active) · ' + L.tasks.length + ' tasks · ' + L.contributions.length + ' contributions',
      syntheticHref: '../../../../docs/33-how-we-make-synthetic-data.md',
      searchPlaceholder: 'task, member, role (/)',
      stageLabel: 'Team ledger HUD visualization',
      tabs: [
        { id: 'members', label: 'Members' },
        { id: 'detail', label: 'Detail' },
        { id: 'about', label: 'About' }
      ],
      getBackdropSeries: function () { return dailyTotals; },
      onSearch: function (val) {
        appState.q = String(val || '').trim().toLowerCase();
        var filtered = filteredTasks();
        if (appState.q && filtered.length === 0) StudioHud.Audio.play('refuse', 'No tasks match "' + appState.q + '"');
        else StudioHud.Audio.play('filter');
        renderAll(shell.getState());
      },
      onTabChange: function (tabId) {
        appState.tab = tabId;
        renderDrawer();
      },
      onClear: function () {
        appState.pick = null;
        appState.roleFilter = null;
        appState.hoveredTask = null;
        renderAll(shell.getState());
      },
      onDrawerToggle: function () {
        setTimeout(function () { if (appState.minimapApi) appState.minimapApi.redraw(); }, 200);
      },
      onRender: function (shellState) {
        renderAll(shellState);
      }
    });

    shell.setSynthetic(!!(L.meta && +L.meta.synthetic));

    function activeCols(lookId) {
      var used = {};
      L.contributions.forEach(function (c) { used[c.member] = 1; });
      return L.members
        .filter(function (m) { return used[m.member]; })
        .sort(function (a, b) {
          return KIND_ORDER.indexOf(a.kind) - KIND_ORDER.indexOf(b.kind) || (+b.tasks) - (+a.tasks);
        })
        .map(function (m) {
          return {
            id: m.member,
            label: m.name,
            group: m.kind,
            groupLabel: KIND_NAME[m.kind] || m.kind,
            color: m.kind === 'cloud-ai' ? famColor(m.member, lookId) : null
          };
        });
    }

    function taskMatches(t) {
      if (appState.roleFilter) {
        var cs = contribByTask[t.task] || [];
        if (!cs.some(function (c) { return c.role === appState.roleFilter; })) return false;
      }
      if (!appState.q) return true;
      var q = appState.q;
      if ((t.task + ' ' + (t.title || '') + ' ' + (t.members || '')).toLowerCase().indexOf(q) >= 0) return true;
      return (contribByTask[t.task] || []).some(function (c) {
        return ((c.what || '') + ' ' + (c.role || '') + ' ' + (c.box || '')).toLowerCase().indexOf(q) >= 0;
      });
    }

    function filteredTasks() {
      return L.tasks
        .filter(function (t) { return t.kind !== 'post' && taskMatches(t); })
        .sort(function (a, b) { return (b.last || '').localeCompare(a.last || '') || (+b.contributions) - (+a.contributions); })
        .slice(0, 400);
    }

    function buildMatrixRows(ts) {
      return ts.map(function (t) {
        var evs = (contribByTask[t.task] || []).map(function (c) {
          return { col: c.member, role: c.role, at: c.at, box: c.box };
        });
        var uniq = {};
        evs.forEach(function (e) { uniq[e.col] = 1; });
        return {
          id: t.task,
          title: t.title || '',
          events: evs,
          uniqueCols: Object.keys(uniq).length
        };
      });
    }

    function cellAtFactory(rColors) {
      return function (taskId, memberId) {
        var list = cellsByKey[taskId + '\u0001' + memberId];
        if (!list || !list.length) return null;
        var roles = {};
        list.forEach(function (c) { roles[c.role] = (roles[c.role] || 0) + 1; });
        var firstRole = Object.keys(roles)[0];
        return { count: list.length, roles: roles, color: rColors[firstRole] || '#888' };
      };
    }

    function chainTextFor(taskId) {
      var evs = contribByTask[taskId] || [];
      if (!evs.length) return null;
      var seq = [];
      evs.forEach(function (c) {
        var name = (L.byMember[c.member] || { name: c.member }).name;
        var step = name + ' (' + c.role + ')';
        if (seq[seq.length - 1] !== step) seq.push(step);
      });
      return { count: evs.length, text: seq.slice(0, 5).join(' \u2192 ') + (seq.length > 5 ? ' \u2026' : '') };
    }

    function pickEntity(kind, id) {
      appState.pick = { kind: kind, id: id };
      appState.tab = 'detail';
      StudioHud.Audio.play('select', (kind === 'task' ? 'Task ' : 'Member ') + id);
      shell.selectTab('detail');
      renderAll(shell.getState());
    }

    function renderAll(shellState) {
      var look = shellState.look;
      var rColors = rolePalette(look);
      var el = StudioHud.Core.el;
      var stage = shell.stage;
      stage.textContent = '';

      var cols = activeCols(look);
      var tasks = filteredTasks();
      var matrixRows = buildMatrixRows(tasks);
      var cellAt = cellAtFactory(rColors);

      // -------------------------------------------------- 1. Top Telemetry Deck
      var deck = el('div', { className: 'hud-deck' });

      // 3 Cloud AI Gauge Cards
      var cloudMembers = L.members.filter(function (m) { return m.kind === 'cloud-ai'; });
      var maxRuns = Math.max.apply(null, cloudMembers.map(function (m) {
        return L.usage.filter(function (u) { return u.member === m.member; }).reduce(function (a, u) { return a + (+u.runs || 0); }, 0);
      }).concat([1]));
      var maxTasks = Math.max.apply(null, cloudMembers.map(function (m) { return +m.tasks || 0; }).concat([1]));

      cloudMembers.forEach(function (m) {
        var uRows = L.usage.filter(function (u) { return u.member === m.member; });
        var sum = function (k) { return uRows.reduce(function (a, u) { return a + (+u[k] || 0); }, 0); };
        var tok = sum('tokens'), sec = sum('seconds'), by = sum('bytes'), runs = sum('runs');
        var metric = tok ? 'tokens' : 'seconds';
        var perDay = days.map(function (d) {
          return uRows.filter(function (u) { return u.day === d; }).reduce(function (a, u) { return a + (+u[metric] || 0); }, 0);
        });
        var boxes = {};
        uRows.forEach(function (u) { boxes[(u.box || 'box') + (u.surface ? ' ' + u.surface : '')] = 1; });
        var fam = (L.families || []).filter(function (f) { return f.member === m.member; })[0] || {};
        var isClaudeUnmetered = m.member === 'claude';
        var shareVal = (+m.tasks || 0) * 0.65 + (runs / maxRuns) * maxTasks * 0.35;

        StudioHud.Gauge.renderCard(deck, {
          id: m.member,
          label: m.name,
          value: shareVal,
          max: maxTasks * 1.05,
          displayValue: tok ? StudioHud.Core.fmtNum(tok) + ' tokens' : StudioHud.Core.fmtHours(sec) + ' worked',
          subtext: runs + ' box runs · ' + StudioHud.Core.fmtNum(by) + 'B to team',
          metaLine: Object.keys(boxes).sort().join(' · ') || 'none metered',
          unmeteredRatio: isClaudeUnmetered ? 0.24 : 0,
          unmeteredNote: isClaudeUnmetered ? 'Cloud threads unmetered (hatched)' : '',
          color: famColor(m.member, look),
          series: perDay,
          labels: days,
          look: look,
          reducedMotion: shellState.reducedMotion,
          forceFallback: shellState.forceFallback,
          selected: appState.pick && appState.pick.kind === 'member' && appState.pick.id === m.member,
          onClick: function () { pickEntity('member', m.member); },
          onSonify: function () { StudioHud.Audio.sonifySeries(perDay, m.name + ' daily cadence'); }
        });
      });

      // Role Balance Radar (responds dynamically to selected member or task, else global)
      var radarScope = L.contributions;
      var radarTitle = 'Role Radar · Team';
      if (appState.pick && appState.pick.kind === 'member') {
        radarScope = L.contributions.filter(function (c) { return c.member === appState.pick.id; });
        radarTitle = 'Role Radar · ' + ((L.byMember[appState.pick.id] || {}).name || appState.pick.id);
      } else if (appState.pick && appState.pick.kind === 'task') {
        radarScope = contribByTask[appState.pick.id] || [];
        radarTitle = 'Role Radar · ' + appState.pick.id;
      }
      var roleCounts = {};
      radarScope.forEach(function (c) { roleCounts[c.role] = (roleCounts[c.role] || 0) + 1; });
      var topRoles = ['built', 'reviewed', 'tested', 'handed off', 'judged', 'published', 'claimed', 'challenged'];
      var radarAxes = topRoles.map(function (r) {
        return { id: r, label: r, value: roleCounts[r] || 0, color: rColors[r] };
      });
      StudioHud.Radar.renderCard(deck, {
        title: radarTitle,
        badge: radarScope.length + ' ops',
        axes: radarAxes,
        activeAxis: appState.roleFilter,
        look: look,
        reducedMotion: shellState.reducedMotion,
        onPickAxis: function (roleId) {
          appState.roleFilter = appState.roleFilter === roleId ? null : roleId;
          StudioHud.Audio.play('filter', appState.roleFilter ? 'Role filter: ' + appState.roleFilter : 'Role filter cleared');
          renderAll(shell.getState());
        }
      });

      // Interactive Sector Minimap
      var matrixScrollEl = null;
      appState.minimapApi = StudioHud.Minimap.createCard(deck, {
        rows: matrixRows,
        cols: cols,
        rowCount: matrixRows.length,
        colCount: cols.length,
        selectedRow: appState.pick && appState.pick.kind === 'task' ? appState.pick.id : null,
        cellAt: cellAt,
        look: look,
        onNavigate: function (u, v) {
          if (!matrixScrollEl) return;
          var targetX = Math.max(0, u * matrixScrollEl.scrollWidth - matrixScrollEl.clientWidth * 0.5);
          var targetY = Math.max(0, v * matrixScrollEl.scrollHeight - matrixScrollEl.clientHeight * 0.5);
          matrixScrollEl.scrollTo({
            left: targetX,
            top: targetY,
            behavior: shellState.reducedMotion ? 'auto' : 'smooth'
          });
        }
      });

      stage.appendChild(deck);

      // -------------------------------------------------- 2. Role Filter Ribbon + Live Handoff Chain
      var ribbon = el('div', { className: 'hud-panel hud-ribbon' });
      var chips = el('div', { className: 'hud-role-chips', role: 'group', 'aria-label': 'Filter by role' });
      Object.keys(rColors).forEach(function (r) {
        var btn = el('button', {
          type: 'button',
          className: 'hud-role-btn',
          'aria-pressed': String(appState.roleFilter === r),
          style: '--role-c:' + rColors[r]
        }, [
          el('span', { className: 'hud-role-swatch' }),
          el('span', { text: r })
        ]);
        btn.addEventListener('click', function () {
          appState.roleFilter = appState.roleFilter === r ? null : r;
          StudioHud.Audio.play('filter', appState.roleFilter ? 'Role: ' + appState.roleFilter : 'All roles');
          renderAll(shell.getState());
        });
        chips.appendChild(btn);
      });
      ribbon.appendChild(chips);

      var chainHost = el('div', { className: 'hud-chain-banner', id: 'hud-chain-banner' });
      function updateChainBanner(taskId) {
        chainHost.textContent = '';
        var ch = taskId ? chainTextFor(taskId) : null;
        if (ch) {
          chainHost.appendChild(el('span', { className: 'hud-chain-badge' }, [el('span', { text: taskId + ' · ' + ch.count + ' ops' })]));
          chainHost.appendChild(el('span', { text: ch.text }));
        } else {
          chainHost.appendChild(el('span', { text: 'Hover or pick any task row to trace chronological handoff flow arcs' }));
        }
      }
      var activeTaskId = (appState.pick && appState.pick.kind === 'task' && appState.pick.id) || appState.hoveredTask || (matrixRows[0] && matrixRows[0].id);
      updateChainBanner(activeTaskId);
      ribbon.appendChild(chainHost);
      StudioHud.Frame.decorate(ribbon, look);
      stage.appendChild(ribbon);

      // -------------------------------------------------- 3. Main Task x Member Matrix Panel
      var mPanel = el('section', { className: 'hud-panel hud-matrix-panel', 'aria-label': 'Tasks by member matrix' });
      var mHead = el('div', { className: 'hud-matrix-head' }, [
        el('span', { className: 'hud-widget-title', style: 'margin:0', text: 'Task \u00d7 Member Matrix (' + matrixRows.length + ' tasks \u00d7 ' + cols.length + ' active members)' }),
        el('span', { className: 'hud-sub', text: 'Keys: 1-4 looks · ] fold panel · / find · M sound · L motion · G 2D fallback' })
      ]);
      mPanel.appendChild(mHead);

      matrixScrollEl = el('div', { className: 'hud-matrix-scroll', id: 'hud-matrix-scroll' });
      mPanel.appendChild(matrixScrollEl);

      StudioHud.Matrix.render(matrixScrollEl, {
        cols: cols,
        rows: matrixRows,
        roleColors: rColors,
        look: look,
        reducedMotion: shellState.reducedMotion,
        selectedRow: appState.pick && appState.pick.kind === 'task' ? appState.pick.id : null,
        selectedCol: appState.pick && appState.pick.kind === 'member' ? appState.pick.id : null,
        cellAt: cellAt,
        ariaLabel: 'Tasks by member contribution matrix',
        onHoverRow: function (row) {
          appState.hoveredTask = row.id;
          updateChainBanner(row.id);
        },
        onPickRow: function (taskId) { pickEntity('task', taskId); },
        onPickCol: function (memberId) { pickEntity('member', memberId); },
        onViewportChange: function (vp) {
          if (appState.minimapApi) appState.minimapApi.setViewport(vp);
        }
      });

      StudioHud.Frame.decorate(mPanel, look);
      stage.appendChild(mPanel);

      renderDrawer();
    }

    function renderDrawer() {
      var p = shell.drawerBody;
      p.textContent = '';
      var el = StudioHud.Core.el;
      var look = shell.getState().look;
      var rColors = rolePalette(look);

      if (appState.tab === 'members') {
        KIND_ORDER.forEach(function (k) {
          var ms = L.members.filter(function (m) { return m.kind === k; })
            .sort(function (a, b) { return (+b.tasks) - (+a.tasks) || a.name.localeCompare(b.name); });
          if (!ms.length) return;
          var det = el('details', k === 'local-model' ? {} : { open: '' });
          det.appendChild(el('summary', { text: KIND_NAME[k] + ' (' + ms.length + ')' }));
          var ul = el('ul', { className: 'hud-list' });
          ms.forEach(function (m) {
            var isAct = appState.pick && appState.pick.kind === 'member' && appState.pick.id === m.member;
            var btn = el('button', { type: 'button', className: 'hud-item-btn' + (isAct ? ' is-active' : '') }, [
              el('span', { text: m.name }),
              el('span', { className: 'hud-count-pill', text: +m.tasks ? m.tasks + ' tasks' : '\u2014' })
            ]);
            btn.addEventListener('click', function () { pickEntity('member', m.member); });
            ul.appendChild(el('li', {}, [btn]));
          });
          det.appendChild(ul);
          p.appendChild(det);
        });
        return;
      }

      if (appState.tab === 'about') {
        var lk = StudioHud.Core.lookById(look);
        p.appendChild(el('h3', { style: 'margin:0 0 6px;font-size:14px;', text: lk.name + ' (' + lk.mode_badge + ')' }));
        p.appendChild(el('p', { style: 'margin:0 0 8px;font-size:12px;color:var(--f-ink2);', text: lk.summary }));
        p.appendChild(el('p', { style: 'margin:0 0 10px;font-size:11.5px;color:var(--f-muted);', text: 'Game HUD references: ' + lk.games }));

        var portLink = el('a', {
          href: 'portability_demo.html?look=' + encodeURIComponent(look),
          className: 'hud-btn',
          style: 'text-decoration:none;margin-bottom:10px;',
          text: 'Open Second-View Studio Portability Proof \u2192'
        });
        p.appendChild(portLink);

        p.appendChild(el('h4', { style: 'margin:10px 0 6px;font-size:12px;text-transform:uppercase;color:var(--f-muted);', text: 'Reusable Studio HUD Components' }));
        var ul = el('ul', { className: 'hud-who-list' });
        (StudioHud.Core.rows().components || []).forEach(function (c) {
          ul.appendChild(el('li', { style: '--role-c:var(--f-accent)' }, [
            el('b', { text: c.export_name }),
            el('div', { className: 'hud-who-what', text: c.studio_contract }),
            el('div', { className: 'hud-who-ref', text: 'No-GPU: ' + c.no_gpu_impl })
          ]));
        });
        p.appendChild(ul);
        return;
      }

      // Detail tab
      if (!appState.pick) {
        p.appendChild(el('p', { style: 'color:var(--f-muted);font-size:12.5px;', text: 'Pick any cloud AI gauge card, matrix task row, or member column to inspect full timeline & flow telemetry.' }));
        return;
      }

      if (appState.pick.kind === 'member') {
        var m = L.byMember[appState.pick.id];
        if (!m) return;
        p.appendChild(el('div', { style: 'display:flex;align-items:center;gap:8px;margin-bottom:6px;' }, [
          StudioHud.Core.avatarSvg(m.member, famColor(m.member, look), look),
          el('h2', { style: 'margin:0;font-size:16px;', text: m.name })
        ]));
        p.appendChild(el('p', { className: 'hud-sub', style: 'white-space:normal;margin-bottom:6px;', text: KIND_NAME[m.kind] + (m.boxes ? ' · where: ' + m.boxes.replace(/\|/g, ', ') : '') }));
        p.appendChild(el('p', { style: 'font-size:12.5px;margin:0 0 8px;', text: m.line || '' }));
        var al = L.aliases.filter(function (a) { return a.member === m.member && a.alias !== m.member; });
        if (al.length) {
          p.appendChild(el('p', { className: 'hud-sub', style: 'white-space:normal;margin-bottom:8px;', text: 'Also appears as: ' + al.map(function (a) { return a.alias; }).join(', ') }));
        }
        var mine = L.contributions.filter(function (c) { return c.member === m.member; });
        var byTask = {};
        mine.forEach(function (c) { (byTask[c.task] = byTask[c.task] || []).push(c); });
        p.appendChild(el('h3', { style: 'font-size:12.5px;margin:10px 0 4px;', text: Object.keys(byTask).length + ' tasks' }));
        var tUl = el('ul', { className: 'hud-list' });
        Object.keys(byTask).sort(function (a, b) {
          return (byTask[b][byTask[b].length - 1].at || '').localeCompare(byTask[a][byTask[a].length - 1].at || '');
        }).forEach(function (tid) {
          var roles = Array.from(new Set(byTask[tid].map(function (c) { return c.role; })));
          var b = el('button', { type: 'button', className: 'hud-item-btn' }, [
            el('span', { text: tid + ' ' + ((L.byTask[tid] || {}).title || '').slice(0, 34) }),
            el('span', { className: 'hud-count-pill', text: roles.join(', ') })
          ]);
          b.addEventListener('click', function () { pickEntity('task', tid); });
          tUl.appendChild(el('li', {}, [b]));
        });
        p.appendChild(tUl);
        return;
      }

      // Task detail
      var t = L.byTask[appState.pick.id] || { task: appState.pick.id };
      var headRow = el('div', { style: 'display:flex;align-items:center;justify-content:space-between;gap:8px;' }, [
        el('h2', { style: 'margin:0;font-size:16px;color:var(--f-accent);', text: t.task })
      ]);
      var cs = contribByTask[t.task] || [];
      var hearTask = el('button', { type: 'button', className: 'hud-sonify-btn', text: '\u266a Hear chain' });
      hearTask.addEventListener('click', function () {
        StudioHud.Audio.sonifySeries(cs.map(function (_, i) { return (i + 1) * 10; }), t.task + ' handoff chain');
      });
      headRow.appendChild(hearTask);
      p.appendChild(headRow);
      if (t.title) p.appendChild(el('p', { style: 'margin:4px 0 6px;font-size:12.5px;', text: t.title }));
      if (t.part_of) {
        var up = el('button', { type: 'button', className: 'hud-item-btn', text: '\u2191 part of ' + t.part_of });
        up.addEventListener('click', function () { pickEntity('task', t.part_of); });
        p.appendChild(up);
      }
      var parts = L.tasks.filter(function (x) { return x.part_of === t.task; });
      if (parts.length) {
        p.appendChild(el('p', { className: 'hud-sub', style: 'white-space:normal;', text: 'Parts: ' + parts.map(function (x) { return x.task; }).join(', ') }));
      }
      p.appendChild(el('h3', { style: 'font-size:12px;text-transform:uppercase;color:var(--f-muted);margin:10px 0 4px;', text: 'Who did what (' + cs.length + ')' }));
      var ol = el('ol', { className: 'hud-who-list' });
      cs.forEach(function (c) {
        var mem = L.byMember[c.member] || { name: c.member };
        var li = el('li', { style: '--role-c:' + (rColors[c.role] || '#888') });
        li.appendChild(el('span', { className: 'hud-who-when', text: (c.at || 'undated').replace('T', ' ').slice(0, 16) }));
        li.appendChild(el('b', { text: mem.name }));
        li.appendChild(el('span', { className: 'hud-chip-role', style: '--role-c:' + (rColors[c.role] || '#888'), text: c.role }));
        if (c.box) li.appendChild(el('span', { className: 'hud-sub', text: ' · ' + c.box + (c.surface ? ' (' + c.surface + ')' : '') }));
        li.appendChild(el('div', { className: 'hud-who-what', text: c.what || '' }));
        li.appendChild(el('div', { className: 'hud-who-ref', text: c.source + ': ' + (c.ref || '') }));
        ol.appendChild(li);
      });
      p.appendChild(ol);
    }

    // Expose inspection hook for automated Playwright / contrast / fallback verification
    root.LEDGER_HUD = {
      shell: shell,
      state: appState,
      pickEntity: pickEntity,
      filteredCount: function () { return filteredTasks().length; }
    };
    shell.refresh();
  }
})(window);
