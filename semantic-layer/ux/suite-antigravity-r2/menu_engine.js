/* Pure row-driven right-click likelihood ranking engine & paired UX shell (antigravity-derpy, C-suite R2).
   Zero hardcoded action lists or ranking weights: everything reads window.R2_ROWS compiled from rows/*.csv. */
(function (root) {
  'use strict';

  function parseSignals(str) {
    return String(str || '').split('|').map(function (s) { return s.trim(); }).filter(Boolean);
  }

  function fillTemplate(tpl, sc) {
    return String(tpl || '').replace(/\{(\w+)\}/g, function (_, k) {
      return sc[k] !== undefined && sc[k] !== '' ? sc[k] : '{' + k + '}';
    });
  }

  /* Core pure function: rank all applicable actions for a scenario from menu_actions.csv + menu_likelihood.csv + menu_tiers.csv */
  function rankActions(rows, scenario, opts) {
    opts = opts || {};
    var sigSet = {};
    parseSignals(scenario.signals).forEach(function (s) { sigSet[s] = true; });
    if (opts.newcomer) sigSet.newcomer_mode = true;
    if (opts.repeatFilter) sigSet.repeat_filter = true;

    var applicable = rows.menu_actions.filter(function (a) {
      if (a.on !== scenario.target) return false;
      if (a.when === 'always') return true;
      return a.when.split('&').every(function (w) { return !!sigSet[w.trim()]; });
    });

    var rulesByAction = {};
    rows.menu_likelihood.forEach(function (r) {
      (rulesByAction[r.action_id] = rulesByAction[r.action_id] || []).push(r);
    });

    var scored = applicable.map(function (a) {
      var base = parseFloat(a.base_prob) || 0;
      var total = base;
      var fired = [];
      (rulesByAction[a.id] || []).forEach(function (r) {
        if (sigSet[r.signal]) {
          var d = parseFloat(r.delta) || 0;
          total += d;
          fired.push({ rule_id: r.rule_id, signal: r.signal, delta: d, why: r.why });
        }
      });
      var clamped = Math.max(0.01, Math.min(0.99, Math.round(total * 100) / 100));
      return {
        id: a.id,
        on: a.on,
        group: a.group,
        label: fillTemplate(a.label, scenario),
        preview: fillTemplate(a.preview_template, scenario),
        about: a.about,
        chain_kind: a.chain_kind,
        bo_origin: a.bo_origin,
        hotkey: a.hotkey,
        base_prob: base,
        score: clamped,
        fired: fired
      };
    });

    scored.sort(function (a, b) { return b.score - a.score || b.base_prob - a.base_prob || a.id.localeCompare(b.id); });

    var tiers = {};
    rows.menu_tiers.forEach(function (t) {
      tiers[t.tier] = { min: parseFloat(t.min_score), max: parseInt(t.max_items, 10) };
    });

    var buckets = { hero: [], promoted: [], grouped: [], pruned: [] };
    scored.forEach(function (item) {
      if (item.score >= tiers.hero.min && buckets.hero.length < tiers.hero.max) {
        item.tier = 'hero';
        buckets.hero.push(item);
      } else if (item.score >= tiers.promoted.min && buckets.promoted.length < tiers.promoted.max) {
        item.tier = 'promoted';
        buckets.promoted.push(item);
      } else if (item.score >= tiers.grouped.min && buckets.grouped.length < tiers.grouped.max) {
        item.tier = 'grouped';
        buckets.grouped.push(item);
      } else {
        item.tier = 'pruned';
        buckets.pruned.push(item);
      }
    });

    /* Guarantee at least 3 hero items when 4+ actions exist so top slots stay informative */
    while (buckets.hero.length < 3 && buckets.promoted.length > 0) {
      var up = buckets.promoted.shift();
      up.tier = 'hero';
      buckets.hero.push(up);
    }

    return { scored: scored, buckets: buckets, activeSignals: Object.keys(sigSet) };
  }

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = { rankActions: rankActions, fillTemplate: fillTemplate, parseSignals: parseSignals };
    return;
  }

  /* ---- Browser UI ---- */
  var R = root.R2_ROWS;
  var $ = function (q) { return document.querySelector(q); };
  var qs = new URLSearchParams(location.search);
  var store = window.localStorage || { getItem: function () { return null; }, setItem: function () {} };

  var st = {
    scenarioId: qs.get('sc') || R.menu_scenarios[0].id,
    viewMode: qs.get('mode') || 'adaptive',
    uxMode: qs.get('ux') || 'adaptive_cards',
    newcomer: qs.get('newcomer') === '1',
    inspector: qs.get('inspect') === '1',
    railTab: qs.get('rtab') || 'chain',
    selectedActionId: qs.get('act') || '',
    openGroup: '',
    showPruned: false,
    railFilter: '',
    sound: store.getItem('r2.sound') === '1',
    calm: store.getItem('r2.calm') === '1' || matchMedia('(prefers-reduced-motion: reduce)').matches
  };

  /* ---- Procedural Web Audio from rows/audio.csv (remembered mute) ---- */
  var audioCtx = null;
  function playCue(name) {
    if (!st.sound) return;
    var row = R.audio.find(function (r) { return r.cue === name; });
    if (!row) return;
    try {
      audioCtx = audioCtx || new (window.AudioContext || window.webkitAudioContext)();
      var now = audioCtx.currentTime;
      var osc = audioCtx.createOscillator();
      var gain = audioCtx.createGain();
      osc.type = row.wave || 'sine';
      osc.frequency.setValueAtTime(+row.freq_hz, now);
      osc.frequency.exponentialRampToValueAtTime(+row.end_hz, now + (+row.ms / 1000));
      gain.gain.setValueAtTime(+row.gain, now);
      gain.gain.exponentialRampToValueAtTime(0.0001, now + (+row.ms / 1000));
      osc.connect(gain); gain.connect(audioCtx.destination);
      osc.start(now); osc.stop(now + (+row.ms / 1000) + 0.02);
    } catch (e) {}
  }

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
    });
  }

  var toastT = null;
  function toast(msg) {
    var t = $('#toast');
    t.textContent = msg;
    t.classList.add('on');
    clearTimeout(toastT);
    toastT = setTimeout(function () { t.classList.remove('on'); }, 2600);
  }

  function currentScenario() {
    return R.menu_scenarios.find(function (s) { return s.id === st.scenarioId; }) || R.menu_scenarios[0];
  }

  function drawContextViz(sc) {
    var svg = $('#context-viz');
    var dark = st.uxMode === 'radial_compass';
    var gridCol = dark ? '#243054' : '#e5e9f0';
    var txtCol = dark ? '#9aa7c7' : '#5b6474';
    var bar1 = dark ? '#334155' : '#cbd5e1';
    var barHot = dark ? '#14b8a6' : '#2563eb';
    var warn = dark ? '#f59e0b' : '#b45309';

    if (sc.id === 'time_peak_mark') {
      var dots = [
        [140, 310, 12, bar1, 'India'], [220, 270, 16, bar1, 'Brazil'], [310, 240, 22, bar1, 'China'],
        [430, 195, 14, bar1, 'Japan'], [520, 175, 19, bar1, 'Germany'], [610, 150, 24, bar1, 'USA'],
        [720, 96, 15, barHot, 'Singapore ($93.4k · >2 SD)']
      ];
      svg.innerHTML =
        '<line x1="60" y1="360" x2="820" y2="360" stroke="' + gridCol + '"/>' +
        '<line x1="60" y1="70" x2="60" y2="360" stroke="' + gridCol + '"/>' +
        '<text x="70" y="55" fill="' + txtCol + '" font-size="12" font-weight="700">World Health & Wealth · 2020 (Bubble · Right-clicked: Singapore)</text>' +
        dots.map(function (d, i) {
          var isHot = i === dots.length - 1;
          return '<circle cx="' + d[0] + '" cy="' + d[1] + '" r="' + d[2] + '" fill="' + d[3] + '" fill-opacity="' + (isHot ? '0.92' : '0.62') + '"' + (isHot ? ' stroke="' + warn + '" stroke-width="3"' : '') + '/>' +
            '<text x="' + (d[0] - 8) + '" y="' + (d[1] - d[2] - 8) + '" fill="' + (isHot ? barHot : txtCol) + '" font-size="11.5" font-weight="' + (isHot ? '700' : '500') + '">' + esc(d[4]) + '</text>';
        }).join('');
      return;
    }

    if (sc.id === 'wide_field_pane' || sc.id === 'shelf_pill_ratio') {
      var pills = sc.id === 'wide_field_pane'
        ? ['Membership › Age band', 'Cost › Paid › Paid amount (settled)', 'Cost › Paid › Paid amount (latest row)  [RETIRED · right-clicked]', 'Cost › Ratios › PMPM (non-additive)', 'Care › Claims › Specialty']
        : ['Show: Claims per 1,000 member-years  [RATIO · right-clicked]', 'By: Payer  ·  Month', 'Only: Mature months only', 'Context: Service Month (active) | Paid Month (alternate)'];
      svg.innerHTML =
        '<text x="44" y="54" fill="' + txtCol + '" font-size="12.5" font-weight="700">' + esc(sc.title) + '</text>' +
        pills.map(function (p, i) {
          var hot = (sc.id === 'wide_field_pane' && i === 2) || (sc.id === 'shelf_pill_ratio' && i === 0);
          var y = 84 + i * 54;
          return '<rect x="44" y="' + y + '" width="410" height="38" rx="8" fill="' + (hot ? (dark ? 'rgba(20,184,166,0.22)' : 'rgba(37,99,235,0.14)') : gridCol) + '" stroke="' + (hot ? barHot : 'none') + '" stroke-width="2"/>' +
            '<text x="60" y="' + (y + 23) + '" fill="' + (hot ? barHot : txtCol) + '" font-size="12.5" font-weight="' + (hot ? '700' : '500') + '">' + esc(p) + '</text>';
        }).join('');
      return;
    }

    /* Default: chasm_held_mark bar chart */
    var bars = [
      ['Bluebonnet Mutual', 985, false],
      ['East Calder Medicaid (3 held · right-clicked)', 1184, true],
      ['Heronwood Advantage', 1081, false]
    ];
    svg.innerHTML =
      '<text x="60" y="50" fill="' + txtCol + '" font-size="12.5" font-weight="700">Paid PMPM by Insurer · CUT-2025-H1 (Finance × Care · 3 held chains)</text>' +
      '<line x1="60" y1="360" x2="800" y2="360" stroke="' + gridCol + '"/>' +
      bars.map(function (b, i) {
        var x = 100 + i * 230;
        var h = Math.round((b[1] / 1350) * 250);
        var y = 360 - h;
        return '<rect x="' + x + '" y="' + y + '" width="130" height="' + h + '" rx="6" fill="' + (b[2] ? barHot : bar1) + '"' + (b[2] ? ' stroke="' + warn + '" stroke-width="3"' : '') + '/>' +
          '<text x="' + (x + 65) + '" y="' + (y - 10) + '" text-anchor="middle" fill="' + (b[2] ? barHot : txtCol) + '" font-size="13" font-weight="700">$' + b[1].toLocaleString() + (b[2] ? ' · ⏸ 3' : '') + '</text>' +
          '<text x="' + (x + 65) + '" y="384" text-anchor="middle" fill="' + txtCol + '" font-size="11.5">' + esc(b[0].split(' (')[0]) + '</text>';
      }).join('');
  }

  function renderMenu(sc, ranked) {
    var host = $('#menu-host');
    host.innerHTML = '';

    if (st.viewMode === 'firehose') {
      host.style.left = '260px';
      host.style.top = '18px';
      var card = document.createElement('div');
      card.className = 'menu-card firehose';
      var groups = [];
      ranked.scored.forEach(function (a) { if (groups.indexOf(a.group) < 0) groups.push(a.group); });
      var html = '<div class="mhead"><span class="mtitle">Right-click · ' + esc(sc.v) + '</span><span class="mtag raw">RAW FIREHOSE · ' + ranked.scored.length + ' options</span></div>';
      groups.forEach(function (g) {
        html += '<div class="fh-grp">' + esc(g) + '</div>';
        ranked.scored.filter(function (a) { return a.group === g; }).forEach(function (a) {
          html += '<button class="fh-row" data-act="' + esc(a.id) + '"><span>' + esc(a.label) + '</span><span style="color:var(--muted);font-size:10.5px">' + esc(a.bo_origin) + '</span></button>';
        });
      });
      card.innerHTML = html;
      host.appendChild(card);
    } else if (st.uxMode === 'radial_compass') {
      host.style.left = '48px';
      host.style.top = '28px';
      var wrap = document.createElement('div');
      wrap.className = 'compass-wrap';
      var heroes = ranked.buckets.hero.slice(0, 4);
      var rest = ranked.buckets.promoted.concat(ranked.buckets.grouped, ranked.buckets.pruned);
      var filteredRest = rest.filter(function (a) {
        return !st.railFilter || (a.label + ' ' + a.group + ' ' + a.about).toLowerCase().indexOf(st.railFilter.toLowerCase()) >= 0;
      });
      var dial = '<div class="compass-dial"><div class="compass-hub"><strong>' + esc(sc.v) + '</strong><span>Top ' + heroes.length + ' likely<br>Keys 1–' + heroes.length + '</span></div>' +
        heroes.map(function (a, i) {
          return '<button class="petal p' + i + '" data-act="' + esc(a.id) + '" title="' + esc(a.about) + '">' +
            '<div class="hero-top"><span class="hk">' + (i + 1) + '</span><span class="prob">' + Math.round(a.score * 100) + '%</span></div>' +
            '<div class="hero-lbl">' + esc(a.label) + '</div>' +
            '<div class="hero-prev">' + esc(a.preview) + '</div></button>';
        }).join('') + '</div>';
      var rail = '<div class="overflow-rail">' +
        '<div class="mhead"><span class="mtitle">Overflow Rail</span><span class="mtag ranked">' + rest.length + ' folded</span></div>' +
        '<input id="rail-filter" class="rail-search" type="search" placeholder="Filter remaining ' + rest.length + ' actions (/)" value="' + esc(st.railFilter) + '">' +
        filteredRest.map(function (a) {
          return '<button class="row-btn" data-act="' + esc(a.id) + '"><span>' + esc(a.label) + '</span><span class="r-meta">' + a.tier + ' ' + Math.round(a.score * 100) + '%</span></button>';
        }).join('') + '</div>';
      wrap.innerHTML = dial + rail;
      host.appendChild(wrap);
      var rf = $('#rail-filter');
      if (rf) rf.addEventListener('input', function () { st.railFilter = rf.value; render(); $('#rail-filter').focus(); });
    } else {
      /* Choice A: Adaptive Focus Card */
      host.style.left = '225px';
      host.style.top = '18px';
      var b = ranked.buckets;
      var cardA = document.createElement('div');
      cardA.className = 'menu-card';
      var gMap = {};
      b.grouped.forEach(function (a) { (gMap[a.group] = gMap[a.group] || []).push(a); });
      var gNames = Object.keys(gMap);

      var htmlA = '<div class="mhead"><span class="mtitle">Right-click · ' + esc(sc.v) + '</span><span class="mtag ranked">' + b.hero.length + ' hero · ' + (b.grouped.length + b.pruned.length) + ' pruned/folded</span></div>' +
        '<div class="tier-label"><span>Most likely right now</span><span>Keys 1–' + b.hero.length + '</span></div>' +
        '<div class="hero-grid">' + b.hero.map(function (a, i) {
          return '<button class="hero-btn" data-act="' + esc(a.id) + '" title="' + esc(a.about) + '">' +
            '<div class="hero-top"><span class="hk">' + (i + 1) + '</span><span class="prob">' + Math.round(a.score * 100) + '%</span></div>' +
            '<div class="hero-lbl">' + esc(a.label) + '</div>' +
            '<div class="hero-prev">' + esc(a.preview) + '</div></button>';
        }).join('') + '</div>';

      if (b.promoted.length) {
        htmlA += '<div class="tier-label"><span>Next likely</span><span>' + b.promoted.length + '</span></div><div class="promo-list">' +
          b.promoted.map(function (a) {
            return '<button class="row-btn" data-act="' + esc(a.id) + '" title="' + esc(a.about) + '"><span>' + esc(a.label) + '</span><span class="r-meta">' + Math.round(a.score * 100) + '%</span></button>';
          }).join('') + '</div>';
      }

      if (gNames.length) {
        htmlA += '<div class="tier-label"><span>Folded by domain</span><span>' + b.grouped.length + ' grouped</span></div><div class="group-chips">' +
          gNames.map(function (gn) {
            return '<button class="gchip' + (st.openGroup === gn ? ' open' : '') + '" data-gchip="' + esc(gn) + '">' + esc(gn) + ' (' + gMap[gn].length + ')</button>';
          }).join('') + '</div>';
        if (st.openGroup && gMap[st.openGroup]) {
          htmlA += '<div class="gdrawer">' + gMap[st.openGroup].map(function (a) {
            return '<button class="row-btn" data-act="' + esc(a.id) + '"><span>' + esc(a.label) + '</span><span class="r-meta">' + Math.round(a.score * 100) + '%</span></button>';
          }).join('') + '</div>';
        }
      }

      if (b.pruned.length) {
        htmlA += '<button class="prune-toggle" id="btn-prune-expand">' + (st.showPruned ? 'Hide ' : 'Show ') + b.pruned.length + ' less-likely pruned actions ▾</button>';
        if (st.showPruned) {
          htmlA += '<div class="gdrawer">' + b.pruned.map(function (a) {
            return '<button class="row-btn" data-act="' + esc(a.id) + '"><span>' + esc(a.label) + '</span><span class="r-meta">' + Math.round(a.score * 100) + '%</span></button>';
          }).join('') + '</div>';
        }
      }

      cardA.innerHTML = htmlA;
      host.appendChild(cardA);
      var pe = $('#btn-prune-expand');
      if (pe) pe.onclick = function () { st.showPruned = !st.showPruned; playCue('open'); render(); };
      host.querySelectorAll('[data-gchip]').forEach(function (btn) {
        btn.onclick = function () { st.openGroup = st.openGroup === btn.dataset.gchip ? '' : btn.dataset.gchip; playCue('open'); render(); };
      });
    }

    host.querySelectorAll('[data-act]').forEach(function (btn) {
      btn.onclick = function () {
        st.selectedActionId = btn.dataset.act;
        st.railTab = 'chain';
        playCue(btn.dataset.act === 'ratio_guard' ? 'guard' : 'pick');
        var act = ranked.scored.find(function (x) { return x.id === st.selectedActionId; });
        toast('Chained: ' + (act ? act.label : st.selectedActionId));
        render();
      };
    });
  }

  function renderInspector(ranked) {
    var d = $('#inspector-drawer');
    d.hidden = !st.inspector;
    if (!st.inspector) return;
    $('#inspector-body').innerHTML =
      '<table class="rank-table"><thead><tr><th>Action</th><th>Tier</th><th>Base</th><th>Firing <code>menu_likelihood.csv</code> rules</th><th>Total</th></tr></thead><tbody>' +
      ranked.scored.map(function (a) {
        var rules = a.fired.length
          ? a.fired.map(function (f) { return '<code>' + f.rule_id + '</code> (' + f.signal + ' ' + (f.delta >= 0 ? '+' : '') + f.delta.toFixed(2) + ')'; }).join(', ')
          : '<span style="color:var(--muted)">base prior only</span>';
        return '<tr><td><strong>' + esc(a.label) + '</strong></td><td><span class="tbadge t-' + a.tier + '">' + a.tier + '</span></td><td>' + a.base_prob.toFixed(2) + '</td><td>' + rules + '</td><td><strong>' + a.score.toFixed(2) + '</strong></td></tr>';
      }).join('') + '</tbody></table>';
  }

  function renderRail(sc, ranked) {
    document.querySelectorAll('.rtab').forEach(function (b) {
      var on = b.dataset.rtab === st.railTab;
      b.classList.toggle('on', on);
      b.setAttribute('aria-selected', String(on));
    });
    $('#pane-chain').hidden = st.railTab !== 'chain';
    $('#pane-derpish').hidden = st.railTab !== 'derpish';
    $('#pane-bo').hidden = st.railTab !== 'bo';

    var act = ranked.scored.find(function (a) { return a.id === st.selectedActionId; }) || ranked.buckets.hero[0] || ranked.scored[0];
    var dp = R.derpish_preview.find(function (x) { return x.action_id === act.id; }) || R.derpish_preview[0];

    /* Tab 1: Chained Answer */
    var nextChips = ranked.buckets.hero.concat(ranked.buckets.promoted).filter(function (x) { return x.id !== act.id; }).slice(0, 3);
    $('#pane-chain').innerHTML =
      '<div class="dcard">' +
      '<h3>' + esc(act.label) + '</h3>' +
      '<div class="dmeta"><span class="tbadge t-' + act.tier + '">' + act.tier + ' · ' + Math.round(act.score * 100) + '%</span>' +
      '<span class="sig">' + esc(act.bo_origin) + '</span><span class="sig">chain: ' + esc(act.chain_kind) + '</span></div>' +
      '<p><strong>Preview:</strong> ' + esc(act.preview) + '</p>' +
      '<p class="muted">' + esc(act.about) + '</p>' +
      (act.fired.length ? '<p style="margin-top:8px"><strong>Why promoted here:</strong></p><ul style="margin:4px 0 0 18px;padding:0;font-size:12px">' +
        act.fired.map(function (f) { return '<li><code>' + esc(f.rule_id) + '</code> (' + (f.delta >= 0 ? '+' : '') + f.delta.toFixed(2) + '): ' + esc(f.why) + '</li>'; }).join('') + '</ul>' : '') +
      '<div class="chain-row"><span style="font-size:11.5px;color:var(--muted);align-self:center">Chain next:</span>' +
      nextChips.map(function (n) { return '<button class="cchip" data-chain="' + esc(n.id) + '">' + esc(n.label) + '</button>'; }).join('') +
      '</div></div>' +
      '<div class="dcard"><h3>🐾 Quick Derpish Read-Aloud</h3>' +
      '<div class="pip-box"><strong>Pip (tiny agent):</strong> ' + esc(dp.tiny_pip_utterance) + '</div>' +
      '<div class="gloss-box"><strong>Big-agent gloss (0 invented numbers):</strong> ' + esc(dp.big_agent_gloss) + '</div></div>';

    $('#pane-chain').querySelectorAll('[data-chain]').forEach(function (b) {
      b.onclick = function () { st.selectedActionId = b.dataset.chain; playCue('pick'); render(); };
    });

    /* Tab 2: Derpish + Gloss */
    $('#pane-derpish').innerHTML =
      '<p class="muted" style="margin-top:0">Concrete newcomer-ready Derpish utterances fixing the 4 blind findings on <code>modules/derpish/packs/studio-suite/</code> (no raw <code>{f}/{v}</code> placeholders, no dict-plumbing steps, measure-aware drill, verified zero-invention gloss).</p>' +
      R.derpish_preview.map(function (d) {
        return '<div class="dcard"><h3>' + esc(d.action_id) + '</h3>' +
          '<div class="pip-box"><strong>Pip:</strong> ' + esc(d.tiny_pip_utterance) + '</div>' +
          '<div class="gloss-box"><strong>Gloss:</strong> ' + esc(d.big_agent_gloss) + '</div>' +
          '<p class="muted"><strong>Receipt:</strong> ' + esc(d.exact_rows_checked) + ' · ' + esc(d.newcomer_note) + '</p></div>';
      }).join('');

    /* Tab 3: BO Gap Matrix (25 rows) */
    var studioTot = R.bo_gap_rows.reduce(function (s, r) { return s + (+r.studio_score); }, 0);
    var suiteTot = R.bo_gap_rows.reduce(function (s, r) { return s + (+r.suite_score); }, 0);
    $('#pane-bo').innerHTML =
      '<div class="dcard"><h3>BO Universe Score (25 sealed rows · max 75)</h3>' +
      '<p><strong>Classic studio.html:</strong> ' + studioTot + '/75 &nbsp;·&nbsp; <strong>suite.html:</strong> ' + suiteTot + '/75</p>' +
      '<p class="muted">Docs-based SAP BO 4.x walk-through (BO not installed on box:derpy; box:beast held).</p></div>' +
      R.bo_gap_rows.map(function (r) {
        return '<div class="bo-mini"><div class="btop"><span>' + esc(r.id) + ' · ' + esc(r.bo_capability) + '</span>' +
          '<span class="sc-pill t-promoted">Stu:' + r.studio_score + ' · Sui:' + r.suite_score + '</span></div>' +
          '<div class="muted" style="margin-top:3px"><strong>Above BO:</strong> ' + esc(r.above_bo_opportunity) + '</div></div>';
      }).join('');
  }

  function render() {
    document.body.dataset.ux = st.uxMode;
    document.body.dataset.mode = st.viewMode;
    document.body.dataset.calm = st.calm ? '1' : '0';

    var sc = currentScenario();
    var ranked = rankActions(R, sc, { newcomer: st.newcomer });

    $('#btn-firehose').classList.toggle('on', st.viewMode === 'firehose');
    $('#btn-adaptive').classList.toggle('on', st.viewMode === 'adaptive');
    $('#btn-ux-cards').classList.toggle('on', st.uxMode === 'adaptive_cards');
    $('#btn-ux-compass').classList.toggle('on', st.uxMode === 'radial_compass');
    $('#btn-newcomer').setAttribute('aria-pressed', String(st.newcomer));
    $('#btn-inspector').setAttribute('aria-pressed', String(st.inspector));
    $('#btn-bo').setAttribute('aria-pressed', String(st.railTab === 'bo'));
    $('#btn-sound').setAttribute('aria-pressed', String(st.sound));
    $('#btn-sound').textContent = st.sound ? '🔊 Sound' : '🔇 Sound';
    $('#btn-calm').setAttribute('aria-pressed', String(st.calm));

    $('#scenario-tabs').innerHTML = R.menu_scenarios.map(function (s) {
      return '<button class="sctab' + (s.id === sc.id ? ' on' : '') + '" data-sc="' + esc(s.id) + '" role="tab" aria-selected="' + (s.id === sc.id) + '">' + esc(s.title) + '</button>';
    }).join('');
    $('#scenario-tabs').querySelectorAll('[data-sc]').forEach(function (b) {
      b.onclick = function () { st.scenarioId = b.dataset.sc; st.selectedActionId = ''; st.openGroup = ''; st.showPruned = false; playCue('switch'); render(); };
    });

    var b = ranked.buckets;
    $('#stat-pill').innerHTML = st.viewMode === 'firehose'
      ? 'Showing <strong>all ' + ranked.scored.length + '</strong> unpruned options (cognitive overload)'
      : '<strong>' + b.hero.length + ' hero</strong> · ' + b.promoted.length + ' next · ' + b.grouped.length + ' grouped · <strong>' + b.pruned.length + ' pruned</strong> (of ' + ranked.scored.length + ')';

    $('#sc-title').textContent = sc.title;
    $('#sc-sub').textContent = sc.subtitle;
    $('#signal-chips').innerHTML = ranked.activeSignals.slice(0, 8).map(function (s) {
      var hot = /holds|ambiguous|alt_def|outlier|deprecated|ratio|newcomer/.test(s);
      return '<span class="sig' + (hot ? ' hot' : '') + '">' + esc(s) + '</span>';
    }).join('');

    drawContextViz(sc);
    renderMenu(sc, ranked);
    renderInspector(ranked);
    renderRail(sc, ranked);
  }

  /* ---- Wire toolbar & keyboard ---- */
  $('#btn-firehose').onclick = function () { st.viewMode = 'firehose'; playCue('firehose'); render(); };
  $('#btn-adaptive').onclick = function () { st.viewMode = 'adaptive'; playCue('prune'); render(); };
  $('#btn-ux-cards').onclick = function () { st.uxMode = 'adaptive_cards'; playCue('switch'); render(); };
  $('#btn-ux-compass').onclick = function () { st.uxMode = 'radial_compass'; playCue('switch'); render(); };
  $('#btn-newcomer').onclick = function () { st.newcomer = !st.newcomer; playCue('switch'); toast(st.newcomer ? 'Newcomer Mode ON: Derpish promoted via rule L15' : 'Newcomer Mode OFF'); render(); };
  $('#btn-inspector').onclick = function () { st.inspector = !st.inspector; playCue('open'); render(); };
  $('#close-inspector').onclick = function () { st.inspector = false; render(); };
  $('#btn-bo').onclick = function () { st.railTab = st.railTab === 'bo' ? 'chain' : 'bo'; playCue('open'); render(); };
  $('#btn-sound').onclick = function () { st.sound = !st.sound; store.setItem('r2.sound', st.sound ? '1' : '0'); if (st.sound) playCue('pick'); render(); };
  $('#btn-calm').onclick = function () { st.calm = !st.calm; store.setItem('r2.calm', st.calm ? '1' : '0'); render(); };
  document.querySelectorAll('.rtab').forEach(function (b) {
    b.onclick = function () { st.railTab = b.dataset.rtab; playCue('open'); render(); };
  });

  document.addEventListener('keydown', function (e) {
    if (/INPUT|TEXTAREA/.test((e.target || {}).tagName)) { if (e.key === 'Escape') e.target.blur(); return; }
    if (e.key === 'f' || e.key === 'F') { st.viewMode = st.viewMode === 'firehose' ? 'adaptive' : 'firehose'; playCue(st.viewMode === 'firehose' ? 'firehose' : 'prune'); render(); }
    if (e.key === 'm' || e.key === 'M') { st.uxMode = st.uxMode === 'adaptive_cards' ? 'radial_compass' : 'adaptive_cards'; playCue('switch'); render(); }
    if (e.key === 'r' || e.key === 'R') { st.inspector = !st.inspector; render(); }
    if (e.key === '/' && $('#rail-filter')) { e.preventDefault(); $('#rail-filter').focus(); }
    if (/^[1-4]$/.test(e.key)) {
      var sc = currentScenario(), ranked = rankActions(R, sc, { newcomer: st.newcomer });
      var pick = ranked.buckets.hero[+e.key - 1];
      if (pick) { st.selectedActionId = pick.id; st.railTab = 'chain'; playCue('pick'); toast('Hotkey ' + e.key + ': ' + pick.label); render(); }
    }
  });

  render();
})(typeof window !== 'undefined' ? window : globalThis);
