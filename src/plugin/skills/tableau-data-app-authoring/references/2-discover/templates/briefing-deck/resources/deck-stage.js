/*
 * deck-stage.js: the chrome of a Slide Deck data app (template `briefing-deck`).
 *
 * A classic script, not a module (the package is served from origin null, so
 * module loading fails). Load it after the stylesheets and before app.js:
 *
 *   const deck = DeckStage.mount(document.getElementById('deck'));
 *   deck.root.addEventListener('deck:change', (e) => renderSlide(e.detail.index));
 *
 * It wires the markup in deck-stage.html: views (presentation, slide, grid),
 * the menu (button and right-click), the bottom nav, speaker notes, keyboard
 * navigation, transitions, and the 1920x1080 scaling. Slides are authored in
 * canvas px and scaled as a whole; they never reflow per device.
 *
 * API     deck.go(i, reason) · next() · prev() · setView(view) · setNotes(on)
 *         deck.zoomBy(step) · zoomTo(scale) · refreshThumbnails(i?) · layoutPieces(container)
 *         deck.loadNotes(map) · notesMap() · setNotesEditable(on) · setNotesStatus(text, tone)
 *         deck.index · deck.view · deck.slides · deck.keys · deck.notes · deck.scale
 * Events  (on deck.root)
 *         deck:change {index, previous, reason, slide}  reason: init|keyboard|click|reset|api
 *         deck:view   {view}
 *         deck:notes  {index, key, text, notes}  an edit; notes is notesMap()
 *
 * Speaker notes are keyed by each slide's id (or data-slide-id), so they stay
 * with their slide when slides are reordered. The deck does not store them:
 * deck-tableau.js loads them from and saves them to the workbook settings.
 * They are read-only unless data-notes-editable="true" or setNotesEditable(true).
 *
 * DOM is built with createElement and textContent only, never innerHTML.
 */
(function () {
  'use strict';

  const W = 1920;
  const H = 1080;
  const VIEWS = ['presentation', 'slide', 'grid'];
  const TRANSITIONS = ['none', 'fade', 'push', 'move'];
  const GRID_ZOOM = [0.08, 0.1, 0.125, 0.15, 0.2, 0.25, 0.33, 0.5];
  const GRID_ZOOM_DEFAULT = 3;
  const WHEEL_ZOOM_RATE = 0.0015;  // 100px of scroll = about 14% size change
  const IDLE_MS = 2500;
  // Pieces per line before wrapping: per row for columns, per column for rows.
  const MAX_PER_LINE = { 'layout-top-columns': 5, 'layout-top-rows': 5, 'layout-left-rows': 3 };

  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text != null) node.textContent = text;
    return node;
  }

  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }

  // Resolve a duration custom property (which may be a calc() of tokens) to ms.
  function cssMs(node, name, fallback) {
    const probe = document.createElement('span');
    probe.style.transitionDuration = 'var(' + name + ')';
    node.appendChild(probe);
    const raw = getComputedStyle(probe).transitionDuration;
    probe.remove();
    const n = parseFloat(raw);
    if (!n) return fallback;
    return /ms$/.test(raw) ? n : n * 1000;
  }

  function isTyping(t) {
    return !!t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName));
  }

  function slideKey(slide, i) {
    return slide.id || slide.dataset.slideId || 'slide-' + (i + 1);
  }

  function slideTitle(slide, i) {
    const heading = slide.querySelector('.slide-title, h1, h2, h3');
    const text = slide.getAttribute('aria-label') || (heading && heading.textContent);
    return (text || 'Slide ' + (i + 1)).trim();
  }

  /*
   * Equal cells, evenly distributed: lines = ceil(n / max), cells per line =
   * ceil(n / lines). Columns: 5 -> 5x1, 6 -> 3x2, 7 -> 4+3, 8 -> 4x2.
   * Rows (max 5): 6 -> 2 columns of 3. Left rows (max 3): 4 -> 2x2, 5 -> 3+2.
   * data-max on .slide-pieces overrides max (data-max="3" with 5 pieces -> 3+2).
   * The last line is partial and starts at the left (columns) or top (rows).
   */
  function layoutPieces(container) {
    const slide = container.closest('.slide');
    const n = container.children.length;
    const kind = slide && Object.keys(MAX_PER_LINE).find((k) => slide.classList.contains(k));
    if (!kind || !n) return;
    const max = parseInt(container.dataset.max, 10) || MAX_PER_LINE[kind];
    const lines = Math.ceil(n / max);
    const perLine = Math.ceil(n / lines);
    const byColumn = kind !== 'layout-top-columns';
    container.style.setProperty('--cols', byColumn ? lines : perLine);
    container.style.setProperty('--rows', byColumn ? perLine : lines);
  }

  class DeckStage {
    constructor(root) {
      this.root = root;
      this.screen = root.querySelector('.deck-screen');
      this.viewport = root.querySelector('.deck-viewport');
      this.stage = root.querySelector('.deck-stage');
      this.rail = root.querySelector('.deck-rail');
      this.menu = root.querySelector('.deck-menu');
      this.menuButton = root.querySelector('.deck-menu-button');
      this.page = root.querySelector('.deck-page');
      this.prevButton = root.querySelector('[data-action="prev"]');
      this.nextButton = root.querySelector('[data-action="next"]');
      this.zoomReadout = root.querySelector('.deck-zoom-readout');
      this.notesPanel = root.querySelector('.deck-notes');
      this.notesField = this.notesPanel.querySelector('textarea');
      // Viewers get plain text, not a read-only field: no caret, no focus stop.
      this.notesRead = el('div', 'deck-notes-read');
      this.notesField.after(this.notesRead);
      this.notesStatus = root.querySelector('.deck-notes-status');
      this.hintBox = root.querySelector('.deck-hint');
      this.live = root.querySelector('.deck-live');

      this.slides = Array.from(this.stage.querySelectorAll('.slide'));
      this.frames = [];
      this.thumbs = [];
      this.index = 0;
      this.view = 'presentation';
      this.notesOn = false;
      this.zoom = GRID_ZOOM[GRID_ZOOM_DEFAULT];
      this.scale = 1;
      this._anims = [];
      this._leaving = null;
      this.notesEditable = root.dataset.notesEditable === 'true';

      this.keys = this.slides.map(slideKey);
      this.notes = this.slides.map((s) => {
        const aside = s.querySelector('.slide-notes');
        // One line per paragraph: drop the HTML indentation, keep the line breaks.
        return aside ? aside.textContent.split('\n').map((l) => l.trim()).join('\n').trim() : '';
      });

      this.slides.forEach((s) => s.querySelectorAll('.slide-pieces').forEach(layoutPieces));
      this._buildSections();
      this._buildRail();
      this._wire();

      new ResizeObserver(() => this._fit()).observe(this.viewport);
      this.setView(VIEWS.includes(root.dataset.view) ? root.dataset.view : 'presentation');
      this.setNotes(root.dataset.notes === 'on');
      this.setNotesEditable(this.notesEditable);
      this._applyZoom();
      this.go(0, 'init');
      this._wake();
      this.hint([
        { keys: ['←', '→'], label: 'Move' },
        { keys: ['Home', 'End'], label: 'Jump' },
        { keys: ['R'], label: 'Restart' },
      ]);
    }

    /* ---- Structure ------------------------------------------------------ */

    // Wrap each slide in a frame, and group consecutive slides that share a
    // data-section. Stage views flatten the groups; the grid shows them.
    _buildSections() {
      let section = null;
      let current;
      this.slides.forEach((slide, i) => {
        const name = slide.dataset.section || '';
        if (!section || name !== current) {
          current = name;
          section = el('div', 'deck-section');
          if (name) section.appendChild(el('h2', 'deck-section-title', name));
          section.appendChild(el('div', 'deck-section-slides'));
          this.stage.appendChild(section);
        }
        const frame = el('div', 'slide-frame');
        frame.dataset.index = String(i);
        frame.tabIndex = -1;
        frame.setAttribute('aria-label', 'Slide ' + (i + 1) + ': ' + slideTitle(slide, i));
        const box = el('div', 'slide-box');
        box.appendChild(slide);
        const number = el('span', 'slide-number', String(i + 1));
        const notes = el('textarea', 'slide-notes-edit');
        notes.value = this.notes[i];
        notes.rows = 3;
        notes.placeholder = 'Speaker notes';
        notes.setAttribute('aria-label', 'Speaker notes for slide ' + (i + 1));
        notes.addEventListener('input', () => this._setNote(i, notes.value, notes));
        const read = el('div', 'slide-notes-read');
        read.setAttribute('aria-label', 'Speaker notes for slide ' + (i + 1));
        frame.append(box, number, notes, read);
        section.lastChild.appendChild(frame);
        this.frames.push(frame);
      });
    }

    _buildRail() {
      this.stage.querySelectorAll('.deck-section').forEach((section) => {
        const group = el('div', 'deck-rail-section');
        const title = section.querySelector('.deck-section-title');
        if (title) group.appendChild(el('h3', 'deck-rail-title', title.textContent));
        const list = el('ol', 'deck-rail-list');
        section.querySelectorAll('.slide-frame').forEach((frame) => {
          const i = Number(frame.dataset.index);
          const button = el('button', 'deck-thumb');
          button.type = 'button';
          button.setAttribute('aria-label', 'Slide ' + (i + 1) + ': ' + slideTitle(this.slides[i], i));
          button.append(el('span', 'deck-thumb-number', String(i + 1)), el('span', 'deck-thumb-box'));
          button.addEventListener('click', () => this.go(i, 'click'));
          const item = el('li');
          item.appendChild(button);
          list.appendChild(item);
          this.thumbs[i] = button;
        });
        group.appendChild(list);
        this.rail.appendChild(group);
      });
      this.refreshThumbnails();
    }

    // Thumbnails are inert copies. Call after a slide's charts render.
    refreshThumbnails(only) {
      this.slides.forEach((slide, i) => {
        if (only != null && only !== i) return;
        const copy = slide.cloneNode(true);
        copy.removeAttribute('id');
        copy.querySelectorAll('[id]').forEach((n) => { if (!n.closest('svg')) n.removeAttribute('id'); });
        copy.classList.add('is-thumb');
        copy.setAttribute('aria-hidden', 'true');
        copy.inert = true;
        const from = slide.querySelectorAll('canvas');
        copy.querySelectorAll('canvas').forEach((c, k) => {
          try { c.getContext('2d').drawImage(from[k], 0, 0); } catch (e) { /* tainted or empty */ }
        });
        this.thumbs[i].querySelector('.deck-thumb-box').replaceChildren(copy);
      });
    }

    layoutPieces(container) { layoutPieces(container); }

    /* ---- Navigation ----------------------------------------------------- */

    go(target, reason = 'api') {
      const i = clamp(target, 0, this.slides.length - 1);
      const previous = this.index;
      if (i === previous && reason !== 'init' && reason !== 'reset') return;
      this._finishAnims();
      this.index = i;

      this.frames.forEach((f, k) => {
        f.classList.toggle('is-active', k === i);
        f.tabIndex = this.view === 'grid' && k === i ? 0 : -1;
      });
      this.thumbs.forEach((t, k) => {
        if (k === i) t.setAttribute('aria-current', 'true'); else t.removeAttribute('aria-current');
      });
      if (this.view === 'slide') this.thumbs[i].scrollIntoView({ block: 'nearest' });
      if (this.view === 'grid') {
        this.frames[i].scrollIntoView({ block: 'nearest', inline: 'nearest' });
        if (reason === 'keyboard' || reason === 'reset') this.frames[i].focus({ preventScroll: true });
      } else if (i !== previous) {
        this._transition(previous, i);
      }

      this._paintPanel();
      this.notesField.setAttribute('aria-label', 'Speaker notes for slide ' + (i + 1));
      this._updateNav();
      this.live.textContent = 'Slide ' + (i + 1) + ' of ' + this.slides.length + ': ' + slideTitle(this.slides[i], i);
      this._emit('deck:change', { index: i, previous, reason, slide: this.slides[i] });
    }

    next(reason = 'api') { this.go(this.index + 1, reason); }
    prev(reason = 'api') { this.go(this.index - 1, reason); }

    _updateNav() {
      const n = this.slides.length;
      const current = el('span', 'deck-page-current', String(this.index + 1));
      this.page.replaceChildren(current, document.createTextNode(' / ' + n));
      this.prevButton.disabled = this.index === 0;
      this.nextButton.disabled = this.index === n - 1;
    }

    /* ---- Transitions ---------------------------------------------------- */

    _transitionFor(i) {
      const type = this.slides[i].dataset.transition || this.root.dataset.transition || 'none';
      return TRANSITIONS.includes(type) ? type : 'none';
    }

    // The incoming slide's transition plays; direction follows the move.
    _transition(from, to) {
      const type = this._transitionFor(to);
      if (type === 'none' || reducedMotion.matches) return;
      const dir = to > from ? 1 : -1;
      const incoming = this.frames[to];
      const outgoing = this.frames[from];
      const ease = getComputedStyle(this.root).getPropertyValue('--da-ease-out').trim() || 'ease-out';
      const fadeMs = cssMs(this.root, '--deck-fade-duration', 800);
      const moveMs = cssMs(this.root, '--deck-move-duration', 500);
      const offscreen = (d) => 'translateX(' + d * 100 + '%)';

      outgoing.classList.add('is-leaving');
      this._leaving = outgoing;
      const anims = [];
      if (type === 'fade') {
        anims.push(incoming.animate([{ opacity: 0 }, { opacity: 1 }], { duration: fadeMs, easing: 'ease-in-out' }));
      } else {
        anims.push(incoming.animate([{ transform: offscreen(dir) }, { transform: 'none' }], { duration: moveMs, easing: ease }));
        if (type === 'push') {
          anims.push(outgoing.animate([{ transform: 'none' }, { transform: offscreen(-dir) }], { duration: moveMs, easing: ease }));
        }
      }
      this._anims = anims;
      Promise.all(anims.map((a) => a.finished)).then(() => {
        if (this._anims === anims) this._finishAnims();
      }, () => {});
    }

    _finishAnims() {
      this._anims.forEach((a) => a.finish());
      this._anims = [];
      if (this._leaving) this._leaving.classList.remove('is-leaving');
      this._leaving = null;
    }

    /* ---- Views, notes, zoom --------------------------------------------- */

    setView(view) {
      if (!VIEWS.includes(view)) return;
      this._finishAnims();
      this.view = view;
      this.root.dataset.view = view;
      this.menu.querySelectorAll('[data-view]').forEach((b) => {
        b.setAttribute('aria-checked', String(b.dataset.view === view));
      });
      this.frames.forEach((f, k) => { f.tabIndex = view === 'grid' && k === this.index ? 0 : -1; });
      this._syncNotes();
      if (view === 'slide') {
        this.refreshThumbnails();
        this.thumbs[this.index].scrollIntoView({ block: 'nearest' });
      }
      if (view === 'grid') this.frames[this.index].scrollIntoView({ block: 'center', inline: 'nearest' });
      this._emit('deck:view', { view });
    }

    // The preference is kept across views, but Presentation view never shows
    // notes: there the menu item reads off and is disabled.
    setNotes(on) {
      this.notesOn = !!on;
      this._syncNotes();
    }

    _syncNotes() {
      const allowed = this.view !== 'presentation';
      const shown = allowed && this.notesOn;
      this.root.dataset.notes = shown ? 'on' : 'off';
      this.notesPanel.hidden = !shown;
      const item = this.menu.querySelector('[data-action="notes"]');
      if (item) {
        // Nothing to read and nothing to write: no notes item at all.
        item.hidden = !this.notesEditable && !this.notes.some(Boolean);
        // Presentation view: greyed out, notes are never on the slide.
        item.setAttribute('aria-checked', String(shown));
        item.setAttribute('aria-disabled', String(!allowed));
        item.title = allowed ? '' : 'Speaker notes are hidden in Presentation view';
      }
      this._fit();
    }

    // The menu item or N. Presentation view never shows notes on the slide.
    _toggleNotes() {
      if (this.view !== 'presentation') this.setNotes(!this.notesOn);
    }

    // Buttons and keys step to the next preset size.
    zoomBy(step) {
      const z = this.zoom;
      const next = step > 0
        ? GRID_ZOOM.find((v) => v > z + 1e-3)
        : GRID_ZOOM.slice().reverse().find((v) => v < z - 1e-3);
      this.zoomTo(next == null ? z : next);
      this.frames[this.index].scrollIntoView({ block: 'nearest', inline: 'nearest' });
    }

    // Any size between the smallest and largest preset (used by Ctrl/⌘+scroll).
    zoomTo(scale) {
      this.zoom = clamp(scale, GRID_ZOOM[0], GRID_ZOOM[GRID_ZOOM.length - 1]);
      this._applyZoom();
    }

    _applyZoom() {
      this.root.style.setProperty('--deck-grid-scale', String(this.zoom));
      if (this.view === 'grid') this.root.style.setProperty('--deck-scale', String(this.zoom));
      if (this.zoomReadout) this.zoomReadout.textContent = Math.round(this.zoom * 100) + '%';
    }

    // Presentation and slide views: scale the 1920x1080 stage to fit, centered.
    _fit() {
      if (this.view === 'grid') {
        this.stage.style.transform = '';
        this.root.style.setProperty('--deck-scale', String(this.zoom));
        return;
      }
      const cs = getComputedStyle(this.viewport);
      const padL = parseFloat(cs.paddingLeft);
      const padT = parseFloat(cs.paddingTop);
      const w = this.viewport.clientWidth - padL - parseFloat(cs.paddingRight);
      const h = this.viewport.clientHeight - padT - parseFloat(cs.paddingBottom);
      const s = Math.max(0.01, Math.min(w / W, h / H));
      this.scale = s;
      // Screen px per canvas px, for content drawn outside the stage (a chart
      // tooltip): chart-design.md, Chart tooltip.
      this.root.style.setProperty('--deck-scale', String(s));
      this.stage.style.transform =
        'translate(' + (padL + (w - W * s) / 2) + 'px, ' + (padT + (h - H * s) / 2) + 'px) scale(' + s + ')';
    }

    _setNote(i, text, source) {
      if (!this.notesEditable) return;
      this.notes[i] = text;
      this._paintNote(i, source);
      this._emit('deck:notes', { index: i, key: this.keys[i], text, notes: this.notesMap() });
    }

    // Write notes[i] into its fields and aside, skipping the one being typed in.
    _paintNote(i, skip) {
      const text = this.notes[i];
      const gridField = this.frames[i].querySelector('.slide-notes-edit');
      if (gridField !== skip && gridField !== document.activeElement) gridField.value = text;
      const gridRead = this.frames[i].querySelector('.slide-notes-read');
      gridRead.textContent = text;
      gridRead.hidden = !text;
      if (i === this.index) this._paintPanel(skip);
      const aside = this.slides[i].querySelector('.slide-notes');
      if (aside) aside.textContent = text;
    }

    // The Slide-view panel shows the active slide's notes.
    _paintPanel(skip) {
      const text = this.notes[this.index];
      if (this.notesField !== skip && this.notesField !== document.activeElement) this.notesField.value = text;
      this.notesRead.textContent = text || 'No speaker notes for this slide';
      this.notesRead.classList.toggle('is-empty', !text);
    }

    // Saved notes, {slideKey: text}, over the authored <aside> text. Unknown
    // keys are ignored. Does not fire deck:notes.
    loadNotes(map) {
      if (!map || typeof map !== 'object') return;
      this.keys.forEach((key, i) => {
        if (Object.prototype.hasOwnProperty.call(map, key) && typeof map[key] === 'string') {
          this.notes[i] = map[key];
          this._paintNote(i);
        }
      });
      this._syncNotes();
    }

    // Every slide, empty notes included, so a cleared note stays cleared.
    notesMap() {
      const map = {};
      this.keys.forEach((key, i) => { map[key] = this.notes[i]; });
      return map;
    }

    setNotesEditable(on) {
      this.notesEditable = !!on;
      this.root.dataset.notesEditable = String(this.notesEditable);
      const fields = [this.notesField].concat(this.frames.map((f) => f.querySelector('.slide-notes-edit')));
      fields.forEach((f) => {
        f.readOnly = !this.notesEditable;
        f.hidden = !this.notesEditable;
        if (!this.notesEditable && f === document.activeElement) f.blur();
      });
      this.notes.forEach((_, i) => this._paintNote(i));
      this._syncNotes();
    }

    // tone: info | ok | error. Empty text hides the status.
    setNotesStatus(text, tone = 'info') {
      if (!this.notesStatus) return;
      this.notesStatus.textContent = text || '';
      this.notesStatus.dataset.tone = tone;
      this.notesStatus.hidden = !text;
    }

    /* ---- Menu ----------------------------------------------------------- */

    _menuItems() { return Array.from(this.menu.querySelectorAll('[role^="menuitem"]')).filter((b) => !b.hidden); }

    openMenu(x, y) {
      this.menu.hidden = false;
      this.root.classList.add('is-menu-open');
      this.menuButton.setAttribute('aria-expanded', 'true');
      if (x == null) {
        this.menu.style.left = this.menu.style.top = '';
      } else {
        const r = this.root.getBoundingClientRect();
        const m = this.menu.getBoundingClientRect();
        this.menu.style.left = clamp(x - r.left, 8, r.width - m.width - 8) + 'px';
        this.menu.style.top = clamp(y - r.top, 8, r.height - m.height - 8) + 'px';
      }
      const items = this._menuItems();
      (items.find((b) => b.getAttribute('aria-checked') === 'true') || items[0]).focus();
    }

    closeMenu(returnFocus) {
      if (this.menu.hidden) return;
      this.menu.hidden = true;
      this.root.classList.remove('is-menu-open');
      this.menuButton.setAttribute('aria-expanded', 'false');
      if (returnFocus) this.menuButton.focus();
    }

    _onMenuKey(e) {
      const items = this._menuItems();
      const at = items.indexOf(document.activeElement);
      let to = null;
      if (e.key === 'ArrowDown') to = (at + 1) % items.length;
      else if (e.key === 'ArrowUp') to = (at - 1 + items.length) % items.length;
      else if (e.key === 'Home') to = 0;
      else if (e.key === 'End') to = items.length - 1;
      else if (e.key === 'Escape') { e.preventDefault(); this.closeMenu(true); return; }
      else if (e.key === 'Tab') { this.closeMenu(false); return; }
      if (to != null) { e.preventDefault(); items[to].focus(); }
    }

    _onMenuClick(e) {
      const item = e.target.closest('[role^="menuitem"]');
      if (!item || item.getAttribute('aria-disabled') === 'true') return;
      if (item.dataset.view) this.setView(item.dataset.view);
      if (item.dataset.action === 'notes') this._toggleNotes();
      this.closeMenu(true);
    }

    /* ---- Input ---------------------------------------------------------- */

    _onKey(e) {
      if (e.key === 'Tab') this._wake();
      if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey) return;
      if (!this.menu.hidden || isTyping(e.target)) return;
      const onControl = !!(e.target.closest && e.target.closest('button, a, [role^="menuitem"]'));
      const k = e.key;
      const grid = this.view === 'grid';
      let handled = true;
      if (k === 'ArrowRight' || k === 'PageDown' || (k === ' ' && !onControl)) this.next('keyboard');
      else if (k === 'ArrowLeft' || k === 'PageUp') this.prev('keyboard');
      else if (k === 'Home') this.go(0, 'keyboard');
      else if (k === 'End') this.go(this.slides.length - 1, 'keyboard');
      else if (k === 'r' || k === 'R') {
        this.go(0, 'reset');
        this.hint([{ keys: ['R'], label: 'Back to slide 1' }], 1800);
      }
      else if (k === 'n' || k === 'N') this._toggleNotes();
      else if (grid && k === 'Enter' && !onControl) this.setView('presentation');
      else if (grid && (k === '+' || k === '=')) this.zoomBy(1);
      else if (grid && (k === '-' || k === '_')) this.zoomBy(-1);
      else handled = false;
      if (handled) e.preventDefault();
    }

    _wake() {
      this.root.classList.remove('is-idle');
      clearTimeout(this._idleTimer);
      this._idleTimer = setTimeout(() => this.root.classList.add('is-idle'), IDLE_MS);
    }

    // A small, self-dismissing keyboard hint. items: [{keys: ['R'], label: 'Restart'}]
    hint(items, duration = 3500) {
      const parts = [];
      items.forEach((item, n) => {
        if (n) parts.push(el('span', 'deck-hint-sep', '·'));
        item.keys.forEach((key) => parts.push(el('kbd', null, key)));
        parts.push(el('span', null, item.label));
      });
      this.hintBox.replaceChildren(...parts);
      this.hintBox.classList.add('is-shown');
      clearTimeout(this._hintTimer);
      this._hintTimer = setTimeout(() => this.hintBox.classList.remove('is-shown'), duration);
    }

    _wire() {
      document.addEventListener('keydown', (e) => this._onKey(e));
      this.root.addEventListener('pointermove', () => this._wake());
      this.root.addEventListener('pointerdown', () => this._wake());

      this.prevButton.addEventListener('click', () => this.prev('click'));
      this.nextButton.addEventListener('click', () => this.next('click'));
      this.root.querySelectorAll('[data-action="zoom-in"]').forEach((b) => b.addEventListener('click', () => this.zoomBy(1)));
      this.root.querySelectorAll('[data-action="zoom-out"]').forEach((b) => b.addEventListener('click', () => this.zoomBy(-1)));

      this.menuButton.addEventListener('click', () => (this.menu.hidden ? this.openMenu() : this.closeMenu(true)));
      this.menu.addEventListener('keydown', (e) => this._onMenuKey(e));
      this.menu.addEventListener('click', (e) => this._onMenuClick(e));
      document.addEventListener('pointerdown', (e) => {
        if (!this.menu.hidden && !this.menu.contains(e.target) && !this.menuButton.contains(e.target)) this.closeMenu(false);
      });

      // Right-click on any slide, in any view, opens the same menu at the pointer.
      this.screen.addEventListener('contextmenu', (e) => {
        if (isTyping(e.target)) return; // keep the native menu in the notes fields
        const frame = e.target.closest('.slide-frame');
        e.preventDefault();
        if (frame && this.view === 'grid') this.go(Number(frame.dataset.index), 'click');
        this.openMenu(e.clientX, e.clientY);
      });

      // Grid: click selects, double-click (or Enter) presents that slide.
      this.frames.forEach((frame, i) => {
        frame.querySelector('.slide-box').addEventListener('click', () => { if (this.view === 'grid') this.go(i, 'click'); });
        frame.querySelector('.slide-box').addEventListener('dblclick', () => {
          if (this.view !== 'grid') return;
          this.go(i, 'click');
          this.setView('presentation');
        });
      });
      this.viewport.addEventListener('wheel', (e) => {
        if (this.view !== 'grid' || !(e.ctrlKey || e.metaKey)) return;
        e.preventDefault();
        // Proportional to the scroll distance, so a wheel notch or a trackpad
        // pinch changes the size gently instead of jumping a preset per event.
        const delta = e.deltaMode === 1 ? e.deltaY * 16 : e.deltaY;
        this.zoomTo(this.zoom * Math.exp(-clamp(delta, -100, 100) * WHEEL_ZOOM_RATE));
      }, { passive: false });

      this.notesField.addEventListener('input', () => this._setNote(this.index, this.notesField.value, this.notesField));
    }

    _emit(name, detail) { this.root.dispatchEvent(new CustomEvent(name, { detail })); }
  }

  DeckStage.mount = (root) => new DeckStage(root);
  DeckStage.layoutPieces = layoutPieces;
  window.DeckStage = DeckStage;
})();
