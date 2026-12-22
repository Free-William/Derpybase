// SPDX-License-Identifier: Apache-2.0
// DERPYBase Studio HUD Shell: reusable viewport chrome, 4-look switcher, sound/motion/fallback controls,
// always-visible primary visualization stage, and right-hand collapsible inspector drawer.
(function (root) {
  'use strict';
  var StudioHud = root.StudioHud = root.StudioHud || {};

  function mountShell(mountEl, opts) {
    var el = StudioHud.Core.el;
    var prefs = StudioHud.Core.initialPrefs();
    var looks = StudioHud.Core.looksList();

    mountEl.textContent = '';

    // 1. Ambient Backdrop Canvas Container (WebGL2 or Canvas 2D fallback)
    var backdropWrap = el('div', { className: 'hud-backdrop-wrap', 'aria-hidden': 'true' });
    document.body.insertBefore(backdropWrap, document.body.firstChild);
    var backdrop = StudioHud.WebGL.createBackdrop(backdropWrap);

    // 2. Main App Shell
    var app = el('div', { className: 'hud-app' });

    // Top Command Bar
    var topbar = el('header', { className: 'hud-topbar' });
    var brand = el('div', { className: 'hud-brand' }, [
      el('h1', { text: opts.title || 'Studio HUD' }),
      el('p', { className: 'hud-sub', id: 'hud-sub', text: opts.subtitle || '' })
    ]);
    if (opts.syntheticHref) {
      brand.appendChild(el('a', {
        id: 'hud-synthetic',
        className: 'hud-tag',
        href: opts.syntheticHref,
        text: 'synthetic sample',
        hidden: ''
      }));
    }
    topbar.appendChild(brand);

    // 4-Look Switcher
    var lookBar = el('nav', { className: 'hud-look-bar', 'aria-label': 'Studio HUD look switcher' });
    var lookBtns = {};
    looks.forEach(function (lk, idx) {
      var btn = el('button', {
        type: 'button',
        className: 'hud-look-btn',
        'data-look': lk.look,
        'aria-pressed': String(lk.look === prefs.look),
        title: lk.name + ' (' + lk.mode_badge + ') · Press ' + (idx + 1)
      }, [
        el('span', { text: (idx + 1) + ' ' + lk.short_name }),
        el('span', { className: 'hud-chip-mini', text: lk.gpu_required === 'no' ? 'NO-GPU' : 'GL2' })
      ]);
      btn.addEventListener('click', function () { setLook(lk.look); });
      lookBtns[lk.look] = btn;
      lookBar.appendChild(btn);
    });
    topbar.appendChild(lookBar);

    // Controls: Search, Renderer Pill, Fallback Toggle, Reduced Motion, Sound, Fold Drawer
    var controls = el('div', { className: 'hud-controls' });

    var searchInput = el('input', {
      id: 'hud-q',
      type: 'search',
      placeholder: opts.searchPlaceholder || 'Filter (/ to focus)',
      autocomplete: 'off',
      'aria-label': 'Filter visualization'
    });
    searchInput.addEventListener('input', function () {
      if (opts.onSearch) opts.onSearch(searchInput.value);
    });
    controls.appendChild(el('label', { className: 'hud-search' }, [
      el('span', { text: 'Find' }),
      searchInput
    ]));

    var modePill = el('span', { className: 'hud-mode-pill', id: 'hud-renderer-pill', text: 'SVG' });
    controls.appendChild(modePill);

    var fallbackBtn = el('button', {
      type: 'button',
      className: 'hud-btn hud-btn-warn',
      id: 'hud-fallback-btn',
      'aria-pressed': String(prefs.forceFallback),
      title: 'Force Software Canvas 2D/SVG fallback (no WebGL2) · Shortcut G',
      text: '2D Fallback'
    });
    fallbackBtn.addEventListener('click', function () { setForceFallback(!prefs.forceFallback); });
    controls.appendChild(fallbackBtn);

    var motionBtn = el('button', {
      type: 'button',
      className: 'hud-btn',
      id: 'hud-motion-btn',
      'aria-pressed': String(isCalm()),
      title: 'Less motion (stops all sweeps, pulses and shader motion) · Shortcut L',
      text: 'Less Motion'
    });
    motionBtn.addEventListener('click', function () { setLessMotion(!prefs.lessMotion); });
    controls.appendChild(motionBtn);

    var soundBtn = el('button', {
      type: 'button',
      className: 'hud-btn',
      id: 'hud-sound-btn',
      'aria-pressed': String(prefs.sound),
      title: 'Toggle subtle synthesized HUD audio (muted by default) · Shortcut M',
      text: prefs.sound ? '\u266a Sound: On' : '\u266a Sound: Off'
    });
    soundBtn.addEventListener('click', function () { setSound(!prefs.sound); });
    controls.appendChild(soundBtn);

    var foldBtn = el('button', {
      type: 'button',
      className: 'hud-btn',
      id: 'hud-fold-btn',
      'aria-expanded': String(!prefs.drawerFolded),
      title: 'Fold or open right-hand inspector panel · Shortcut ]',
      text: prefs.drawerFolded ? '\u21e4 Inspector' : 'Fold \u21e5'
    });
    foldBtn.addEventListener('click', function () { setDrawerFolded(!prefs.drawerFolded); });
    controls.appendChild(foldBtn);

    topbar.appendChild(controls);
    app.appendChild(topbar);

    // Workspace: Always-Visible Viz Stage (left/center) + Right Foldable Drawer
    var workspace = el('main', { className: 'hud-workspace' + (prefs.drawerFolded ? ' drawer-folded' : '') });
    var stage = el('section', { className: 'hud-stage', id: 'hud-stage', 'aria-label': opts.stageLabel || 'Visualization stage' });
    var drawer = el('aside', { className: 'hud-drawer', id: 'hud-drawer', 'aria-label': 'Inspector panel', 'aria-live': 'polite' });

    var drawerHead = el('div', { className: 'hud-drawer-head' });
    var tabBar = el('nav', { className: 'hud-drawer-tabs', role: 'tablist' });
    var tabButtons = {};
    (opts.tabs || [{ id: 'members', label: 'Members' }, { id: 'detail', label: 'Detail' }, { id: 'about', label: 'About' }]).forEach(function (t, i) {
      var tb = el('button', {
        type: 'button',
        role: 'tab',
        className: 'hud-tab-btn',
        'data-tab': t.id,
        'aria-selected': String(i === 0),
        text: t.label
      });
      tb.addEventListener('click', function () { selectTab(t.id); });
      tabButtons[t.id] = tb;
      tabBar.appendChild(tb);
    });
    var innerFoldBtn = el('button', {
      type: 'button',
      className: 'hud-btn',
      title: 'Fold right panel (])',
      'aria-label': 'Fold inspector panel',
      text: '\u21e5'
    });
    innerFoldBtn.addEventListener('click', function () { setDrawerFolded(true); });
    drawerHead.appendChild(tabBar);
    drawerHead.appendChild(innerFoldBtn);

    var drawerBody = el('div', { className: 'hud-drawer-body', id: 'hud-pane' });

    // Slim Folded Rail on the right edge (lets user reopen in 1 click without obscuring viz)
    var drawerRail = el('div', { className: 'hud-drawer-rail' });
    var reopenBtn = el('button', {
      type: 'button',
      className: 'hud-btn',
      title: 'Expand right inspector panel (])',
      'aria-label': 'Expand inspector panel',
      text: '\u21e4'
    });
    reopenBtn.addEventListener('click', function () { setDrawerFolded(false); });
    drawerRail.appendChild(reopenBtn);
    drawerRail.appendChild(el('span', { className: 'hud-rail-label', text: 'Inspector' }));

    drawer.appendChild(drawerHead);
    drawer.appendChild(drawerBody);
    drawer.appendChild(drawerRail);

    workspace.appendChild(stage);
    workspace.appendChild(drawer);
    app.appendChild(workspace);

    // Captions bar
    var captionBar = el('div', { className: 'hud-caption-bar', id: 'hud-caption', 'aria-live': 'polite' });
    app.appendChild(captionBar);
    mountEl.appendChild(app);

    StudioHud.Audio.configure({
      enabled: prefs.sound,
      captions: prefs.captions,
      volume: prefs.volume,
      look: prefs.look,
      captionEl: captionBar
    });

    function isCalm() {
      return !!(prefs.lessMotion || StudioHud.Core.osReducedMotion());
    }

    function syncBodyClasses() {
      if (document.body) {
        document.body.classList.toggle('hud-calm', isCalm());
      }
      motionBtn.setAttribute('aria-pressed', String(isCalm()));
      fallbackBtn.setAttribute('aria-pressed', String(prefs.forceFallback));
    }

    function updateRendererPill(activeBackdropRenderer) {
      var lk = StudioHud.Core.lookById(prefs.look) || {};
      var label;
      if (lk.gpu_required === 'no') {
        label = lk.mode_badge || 'NO-GPU · SVG';
      } else if (activeBackdropRenderer === 'webgl2') {
        label = 'WEBGL2 ACTIVE';
      } else {
        label = prefs.forceFallback ? '2D FALLBACK (FORCED)' : '2D FALLBACK (AUTO)';
      }
      modePill.textContent = label;
      modePill.setAttribute('data-active-renderer', activeBackdropRenderer);
    }

    function applyState(reason) {
      StudioHud.Core.applyLookTokens(prefs.look);
      syncBodyClasses();
      StudioHud.Audio.configure({ look: prefs.look, enabled: prefs.sound });
      Object.keys(lookBtns).forEach(function (id) {
        lookBtns[id].setAttribute('aria-pressed', String(id === prefs.look));
      });
      var renderer = backdrop.update({
        look: prefs.look,
        reducedMotion: isCalm(),
        forceFallback: prefs.forceFallback,
        series: opts.getBackdropSeries ? opts.getBackdropSeries() : []
      });
      updateRendererPill(renderer);
      if (opts.onRender && reason !== 'init') opts.onRender({
        look: prefs.look,
        reducedMotion: isCalm(),
        forceFallback: prefs.forceFallback,
        activeRenderer: renderer,
        reason: reason
      }, api);
    }

    function setLook(id) {
      if (!StudioHud.Core.lookById(id) || StudioHud.Core.lookById(id).look !== id) return;
      prefs.look = id;
      StudioHud.Core.store.set('derpy-hud-look', id);
      StudioHud.Audio.configure({ look: id });
      StudioHud.Audio.play('look', 'Look: ' + StudioHud.Core.lookById(id).name);
      applyState('look');
    }

    function setSound(on) {
      prefs.sound = !!on;
      StudioHud.Core.store.set('derpy-hud-sound', prefs.sound ? 'on' : 'off');
      soundBtn.setAttribute('aria-pressed', String(prefs.sound));
      soundBtn.textContent = prefs.sound ? '\u266a Sound: On' : '\u266a Sound: Off';
      StudioHud.Audio.configure({ enabled: prefs.sound });
      if (prefs.sound) StudioHud.Audio.play('select', 'Sound on (soft 12%)');
    }

    function setLessMotion(on) {
      prefs.lessMotion = !!on;
      StudioHud.Core.store.set('derpy-hud-motion', prefs.lessMotion ? 'less' : 'normal');
      applyState('motion');
      StudioHud.Audio.play('drawer', isCalm() ? 'Less motion on' : 'Motion restored');
    }

    function setForceFallback(on) {
      prefs.forceFallback = !!on;
      StudioHud.Core.store.set('derpy-hud-fallback', prefs.forceFallback ? 'on' : 'off');
      applyState('fallback');
      StudioHud.Audio.play('filter', prefs.forceFallback ? 'Software 2D fallback active' : 'Auto GPU renderer');
    }

    function setDrawerFolded(folded) {
      prefs.drawerFolded = !!folded;
      StudioHud.Core.store.set('derpy-hud-drawer', prefs.drawerFolded ? 'folded' : 'open');
      workspace.classList.toggle('drawer-folded', prefs.drawerFolded);
      foldBtn.setAttribute('aria-expanded', String(!prefs.drawerFolded));
      foldBtn.textContent = prefs.drawerFolded ? '\u21e4 Inspector' : 'Fold \u21e5';
      StudioHud.Audio.play('drawer', prefs.drawerFolded ? 'Inspector folded' : 'Inspector open');
      if (opts.onDrawerToggle) opts.onDrawerToggle(prefs.drawerFolded);
    }

    function selectTab(tabId) {
      if (prefs.drawerFolded) setDrawerFolded(false);
      Object.keys(tabButtons).forEach(function (k) {
        tabButtons[k].setAttribute('aria-selected', String(k === tabId));
      });
      if (opts.onTabChange) opts.onTabChange(tabId);
    }

    // Keyboard shortcuts (gamer check discoverability)
    root.addEventListener('keydown', function (ev) {
      var tag = (ev.target && ev.target.tagName) || '';
      var typing = tag === 'INPUT' || tag === 'TEXTAREA';
      if (typing) {
        if (ev.key === 'Escape') { searchInput.blur(); }
        return;
      }
      if (ev.key >= '1' && ev.key <= String(looks.length)) {
        setLook(looks[Number(ev.key) - 1].look);
      } else if (ev.key === ']') {
        setDrawerFolded(!prefs.drawerFolded);
      } else if (ev.key === '/') {
        ev.preventDefault();
        searchInput.focus();
      } else if (ev.key === 'm' || ev.key === 'M') {
        setSound(!prefs.sound);
      } else if (ev.key === 'l' || ev.key === 'L') {
        setLessMotion(!prefs.lessMotion);
      } else if (ev.key === 'g' || ev.key === 'G') {
        setForceFallback(!prefs.forceFallback);
      } else if (ev.key === 'Escape') {
        if (opts.onClear) opts.onClear();
      }
    });

    // Subtle pointer parallax focus for WebGL2 Holodeck (disabled when reduced motion)
    root.addEventListener('pointermove', function (ev) {
      if (isCalm()) return;
      backdrop.setFocus(ev.clientX / Math.max(1, root.innerWidth), 1.0 - ev.clientY / Math.max(1, root.innerHeight));
    });

    var api = {
      stage: stage,
      drawerBody: drawerBody,
      backdrop: backdrop,
      setSubtitle: function (txt) { var s = document.getElementById('hud-sub'); if (s) s.textContent = txt; },
      setSynthetic: function (show) { var t = document.getElementById('hud-synthetic'); if (t) t.hidden = !show; },
      setLook: setLook,
      setSound: setSound,
      setLessMotion: setLessMotion,
      setForceFallback: setForceFallback,
      setDrawerFolded: setDrawerFolded,
      selectTab: selectTab,
      refresh: function () { applyState('refresh'); },
      getState: function () {
        return {
          look: prefs.look,
          reducedMotion: isCalm(),
          forceFallback: prefs.forceFallback,
          drawerFolded: prefs.drawerFolded,
          sound: prefs.sound,
          activeRenderer: backdrop.getRenderer()
        };
      }
    };

    applyState('init');
    return api;
  }

  StudioHud.Shell = { mount: mountShell };
})(window);
