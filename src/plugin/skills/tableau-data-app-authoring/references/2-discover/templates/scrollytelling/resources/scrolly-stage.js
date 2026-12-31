/*
 * scrolly-stage.js: the shell of a Scrollytelling data app (template `scrollytelling`).
 *
 * A classic script, not a module (the package is served from origin null, so
 * module loading fails). Load it after the stylesheets and before app.js:
 *
 *   const story = ScrollyStage.mount(document.getElementById('story'));
 *   story.root.addEventListener('scrolly:step', (e) => draw(e.detail.index));
 *
 * It wires the markup in scrolly-stage.html: the scroll container, the sticky
 * graphic, the steps, the layouts (full, partial, inline), the keyboard skip
 * menu, the "Read as a page" switch, the live region, and show-and-play media.
 * It never queries data and never draws the chart: app.js does, from the
 * active step.
 *
 * Scroll is the only way through the story. There are no previous or next
 * buttons: the reader scrolls with the wheel, touch, or the native keys (Space,
 * Page Up/Down, arrows, Home/End) once the scroll container has focus.
 *
 * Root attributes (on .scrolly)
 *   data-technique   graphic-sequence | animated-transition | pan-and-zoom | show-and-play
 *                    Picks the preset below; default animated-transition
 *   data-layout      full | partial | inline   Overrides the preset's layout
 *   data-side        left | right   Partial: the text column's side. Full: the card lane's side
 *   data-control     duration | scroll   Overrides the preset's animation control
 *   data-lane        on | off   Full: keep the plot clear of the card lane (default on)
 *   data-offset      0.1–0.9   The trigger line, as a share of the scroll container's height (0.5;
 *                    0.78 in the full layout on a narrow pane, where the cards rest in the bottom lane)
 *   data-narrow      px   Container width below which partial becomes full (900)
 *   data-short       px   Container height below which every layout becomes inline (480)
 *   data-mode        passage   A scroller inside another page (a report): the page scrolls, not the story
 *   data-announce    off   Turns the live region off
 * Step attributes (on .scrolly-step)
 *   id               required and stable: deep links (#id), the skip menu, inline view ids
 *   data-transition  swap | transform | highlight | play   What this step does to the graphic
 *   data-label       Short name for the skip menu and the live region (else the step heading)
 *   data-describe    What the graphic shows at this step, for screen readers
 *   data-announce    Extra text for the live region, only for a change the step text doesn't say
 *
 * API     story.goTo(i | id, reason?, {smooth, focus}) · refresh() · setReaderMode(on)
 *         story.graphicBox() · inlineSlots()
 *         story.index · progress · layout · fit · technique · control · reducedMotion
 *         story.root · scroller · graphic · steps
 * Events  (on story.root)
 *         scrolly:step     {index, previous, direction, reason, step}
 *                          reason: load | scroll | focus | link | resize | layout | api
 *         scrolly:progress {index, progress}   only when control is scroll and motion is allowed
 *         scrolly:layout   {layout, previous, fit, reason}   reason: load | resize | reader | author
 *         scrolly:resize   {width, height, graphic: {width, height}}
 *         scrolly:play     {element, playing}   show-and-play elements that are not <video>
 *         scrolly:motion   {reduced}
 *
 * The active step is found from geometry (which step box holds the trigger
 * line) on a passive, frame-throttled scroll listener on the scroll container.
 * It never uses an IntersectionObserver on the implicit root: inside Tableau's
 * cross-origin extension frame, rootMargin is ignored there and offsets break.
 * Sizes come from the container's measured height in px (a ResizeObserver),
 * never from vh, so they follow the Tableau zone.
 *
 * DOM is built with createElement and textContent only, never innerHTML.
 */
(function () {
  'use strict';

  const PRESETS = {
    'graphic-sequence':    { layout: 'full',    control: 'duration' },
    'animated-transition': { layout: 'partial', control: 'duration' },
    'pan-and-zoom':        { layout: 'full',    control: 'scroll' },
    'show-and-play':       { layout: 'inline',  control: 'duration' }
  };
  const LAYOUTS = ['full', 'partial', 'inline'];
  const OFFSET = 0.5;
  const NARROW = 900;
  const SHORT = 480;
  const NARROW_LANE_OFFSET = 0.78;   // full layout on a narrow pane: the active card rests in the bottom lane
  const ANNOUNCE_MS = 600;
  const LOCK_MS = 900;          // after goTo, ignore scroll-driven changes until the scroll settles
  const PLAY_RATIO = 0.5;       // show-and-play: share of the element in view that plays it

  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text != null) node.textContent = text;
    return node;
  }
  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
  function num(v, fallback) { const n = parseFloat(v); return isNaN(n) ? fallback : n; }
  function text(node) { return node ? node.textContent.replace(/\s+/g, ' ').trim() : ''; }

  function isDocScroller(node) {
    return node === document.scrollingElement || node === document.documentElement || node === document.body;
  }
  function scrollParent(node) {
    for (let p = node.parentElement; p; p = p.parentElement) {
      const oy = getComputedStyle(p).overflowY;
      if (/(auto|scroll)/.test(oy)) return p;
    }
    return document.scrollingElement || document.documentElement;
  }

  let uid = 0;

  function Stage(root, options) {
    const d = root.dataset;
    this.root = root;
    this.technique = PRESETS[d.technique] ? d.technique : 'animated-transition';
    const preset = PRESETS[this.technique];
    this.authorLayout = LAYOUTS.indexOf(d.layout) >= 0 ? d.layout : preset.layout;
    this.side = d.side === 'right' ? 'right' : 'left';
    this.control = d.control === 'scroll' || d.control === 'duration' ? d.control : preset.control;
    this.offset = clamp(num(options.offset != null ? options.offset : d.offset, OFFSET), 0.1, 0.9);
    this.narrowAt = num(d.narrow, NARROW);
    this.shortAt = num(d.short, SHORT);
    this.passage = d.mode === 'passage' || !!options.root;
    this.scroller = options.root || (this.passage ? scrollParent(root) : root.querySelector('.scrolly-scroller'));
    if (!this.scroller) throw new Error('ScrollyStage: no .scrolly-scroller inside the story root');
    this.docScroller = isDocScroller(this.scroller);
    this.figure = root.querySelector('.scrolly-graphic');
    this.graphic = root.querySelector('.scrolly-graphic-body');
    this.index = 0;
    this.progress = 0;
    this.layout = null;
    this.fit = 'wide';
    this.readerMode = false;
    this.reducedMotion = reducedMotion.matches;
    this._id = root.id || ('scrolly-' + (++uid));
    this._frame = 0;
    this._lockUntil = 0;
    this._announceTimer = 0;
    this._resizeFrame = 0;

    root.dataset.side = this.side;
    root.dataset.technique = this.technique;
    root.dataset.control = this.control;
    if (!d.lane) root.dataset.lane = 'on';
    root.dataset.motion = this.reducedMotion ? 'reduce' : 'full';
    this.lineAt = this.offset;      // the trigger line in use; _measure moves it for the narrow lane
    root.style.setProperty('--scrolly-offset', String(this.offset));

    this._buildStatus();
    this._buildDescription();
    this._collectSteps();
    this._buildJump();
    this._wire();
    this._measure('load');

    const fromHash = this._indexOf(decodeURIComponent((location.hash || '').slice(1)));
    if (fromHash >= 0) this.goTo(fromHash, 'link', { smooth: false, focus: false });
    else this._setActive(this._resolve(), 'load', true);
  }

  /* ---- Build ------------------------------------------------------------- */

  Stage.prototype._collectSteps = function () {
    this.steps = Array.prototype.slice.call(this.root.querySelectorAll('.scrolly-step'));
    const viewBase = (this.graphic && this.graphic.getAttribute('data-tableau-view')) || this._id;
    this.steps.forEach((step, i) => {
      if (!step.id) step.id = this._id + '-step-' + (i + 1);
      if (!step.hasAttribute('tabindex')) step.setAttribute('tabindex', '-1');  // a goTo focus target, not a tab stop
      const heading = step.querySelector('h2, h3, h4');
      if (heading && !step.hasAttribute('aria-labelledby')) {
        if (!heading.id) heading.id = step.id + '-title';
        step.setAttribute('aria-labelledby', heading.id);
      }
      // One figure per step for the inline layout (and for show-and-play).
      if (!step.querySelector(':scope > .scrolly-inline')) {
        const fig = el('figure', 'scrolly-inline');
        const body = el('div', 'scrolly-inline-body');
        body.setAttribute('data-tableau-view', viewBase + '-' + step.id);
        fig.appendChild(body);
        step.insertBefore(fig, step.firstChild);
      }
    });
  };

  Stage.prototype._buildStatus = function () {
    let status = this.root.querySelector('.scrolly-status');
    if (!status) {
      status = el('div', 'scrolly-status scrolly-sr-only');
      this.root.appendChild(status);
    }
    status.setAttribute('role', 'status');
    status.setAttribute('aria-live', 'polite');
    this.status = status;
  };

  Stage.prototype._buildDescription = function () {
    if (!this.figure) return;
    let desc = this.figure.querySelector('.scrolly-graphic-desc');
    if (!desc) {
      desc = el('p', 'scrolly-graphic-desc scrolly-sr-only');
      desc.id = this._id + '-graphic-desc';
      this.figure.appendChild(desc);
    }
    this.figure.setAttribute('aria-describedby', desc.id);
    this.description = desc;
  };

  Stage.prototype._buildJump = function () {
    let nav = this.root.querySelector(':scope > .scrolly-jump');
    if (nav) nav.remove();
    nav = el('nav', 'scrolly-jump');
    nav.setAttribute('aria-label', 'Jump within the story');
    const list = el('ul');
    const end = this.root.querySelector('.scrolly-after') ||
      (this.passage ? this.root.nextElementSibling : null);
    if (end) {
      if (!end.id) end.id = this._id + '-end';
      if (!end.hasAttribute('tabindex')) end.setAttribute('tabindex', '-1');
      const item = el('li');
      const a = el('a', 'scrolly-jump-link', this.passage ? 'Skip past this sequence' : 'Skip to the end of the story');
      a.href = '#' + end.id;
      a.addEventListener('click', (e) => { e.preventDefault(); this._jumpTo(end); });
      item.appendChild(a);
      list.appendChild(item);
    }
    this.steps.forEach((step, i) => {
      const item = el('li');
      const a = el('a', 'scrolly-jump-link', (i + 1) + '. ' + this._label(i));
      a.href = '#' + step.id;
      a.addEventListener('click', (e) => { e.preventDefault(); this.goTo(i, 'link', { focus: true }); });
      item.appendChild(a);
      list.appendChild(item);
    });
    nav.appendChild(list);
    const mode = el('button', 'scrolly-mode', 'Read as a page');
    mode.type = 'button';
    mode.setAttribute('data-scrolly-action', 'reader');
    nav.appendChild(mode);
    this.root.insertBefore(nav, this.root.firstChild);
    this.jump = nav;
  };

  /* ---- Wire -------------------------------------------------------------- */

  Stage.prototype._wire = function () {
    const target = this.docScroller ? window : this.scroller;
    target.addEventListener('scroll', () => this._onScroll(), { passive: true });
    if ('onscrollend' in window) target.addEventListener('scrollend', () => { this._lockUntil = 0; this._onScroll(); });

    // Focus moving into a step (a link, the data toggle) makes it the active step.
    this.root.addEventListener('focusin', (e) => {
      const step = e.target.closest && e.target.closest('.scrolly-step');
      if (!step || e.target === step) return;
      const i = this.steps.indexOf(step);
      if (i >= 0 && i !== this.index && this.layout !== 'inline') this.goTo(i, 'focus', { focus: false });
    });

    this.root.addEventListener('click', (e) => {
      const btn = e.target.closest && e.target.closest('[data-scrolly-action="reader"]');
      if (btn) this.setReaderMode(!this.readerMode);
    });

    if (window.ResizeObserver) {
      const ro = new ResizeObserver(() => this._queueMeasure());
      ro.observe(this.docScroller ? document.documentElement : this.scroller);
      ro.observe(this.root);
      if (this.graphic) ro.observe(this.graphic);
    } else {
      window.addEventListener('resize', () => this._queueMeasure());
    }

    const onMotion = () => {
      this.reducedMotion = reducedMotion.matches;
      this.root.dataset.motion = this.reducedMotion ? 'reduce' : 'full';
      this._updatePlayers();
      this.root.dispatchEvent(new CustomEvent('scrolly:motion', { detail: { reduced: this.reducedMotion } }));
    };
    if (reducedMotion.addEventListener) reducedMotion.addEventListener('change', onMotion);
    else if (reducedMotion.addListener) reducedMotion.addListener(onMotion);

    if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => this._queueMeasure());
  };

  Stage.prototype._onScroll = function () {
    if (this._frame) return;
    this._frame = requestAnimationFrame(() => {
      this._frame = 0;
      if (this._scrollTop() > 8) this.root.classList.add('has-scrolled');
      this._updatePlayers();
      if (performance.now() < this._lockUntil) return;
      this._setActive(this._resolve(), 'scroll');
      this._updateProgress();
    });
  };

  /* ---- Geometry ---------------------------------------------------------- */

  Stage.prototype._height = function () {
    return this.docScroller ? window.innerHeight : this.scroller.clientHeight;
  };
  Stage.prototype._top = function () {
    return this.docScroller ? 0 : this.scroller.getBoundingClientRect().top;
  };
  Stage.prototype._scrollTop = function () {
    return this.docScroller ? (window.scrollY || document.documentElement.scrollTop) : this.scroller.scrollTop;
  };
  Stage.prototype._line = function () {
    return this._top() + this._height() * this.lineAt;
  };

  // The step whose box holds the trigger line. Before the first step, the
  // first; past the last, the last. Derived from geometry every time, so fast
  // scrolling, scrolling back, and deep links all land on the right step.
  Stage.prototype._resolve = function () {
    const n = this.steps.length;
    if (!n) return 0;
    const line = this._line();
    let found = 0;
    for (let i = 0; i < n; i++) {
      const r = this.steps[i].getBoundingClientRect();
      if (r.top <= line) found = i;
      else break;
    }
    return found;
  };

  Stage.prototype._updateProgress = function () {
    if (this.control !== 'scroll' || this.reducedMotion || this.layout === 'inline') return;
    const step = this.steps[this.index];
    if (!step) return;
    const r = step.getBoundingClientRect();
    const p = clamp((this._line() - r.top) / Math.max(1, r.height), 0, 1);
    if (Math.abs(p - this.progress) < 0.002 && p !== 0 && p !== 1) return;
    this.progress = p;
    this.root.dispatchEvent(new CustomEvent('scrolly:progress', { detail: { index: this.index, progress: p } }));
  };

  /* ---- Layout ------------------------------------------------------------ */

  Stage.prototype._queueMeasure = function () {
    if (this._resizeFrame) return;
    this._resizeFrame = requestAnimationFrame(() => { this._resizeFrame = 0; this._measure('resize'); });
  };

  Stage.prototype._measure = function (reason) {
    const h = this._height();
    const w = this.root.clientWidth;
    this.root.style.setProperty('--scrolly-h', Math.round(h) + 'px');

    let layout = this.authorLayout;
    let why = reason;
    if (this.readerMode) { layout = 'inline'; why = 'reader'; }
    else if (this.authorLayout === 'inline') { layout = 'inline'; why = reason === 'load' ? 'load' : 'author'; }
    else if (!this.passage && h < this.shortAt) { layout = 'inline'; }
    else if (this.authorLayout === 'partial' && w < this.narrowAt) { layout = 'full'; }
    const fit = w < this.narrowAt ? 'narrow' : 'wide';
    const forced = !this.readerMode && layout === 'inline';

    const previous = this.layout;
    const changed = layout !== previous || fit !== this.fit;
    this.layout = layout;
    this.fit = fit;
    this.root.dataset.activeLayout = layout;
    this.root.dataset.fit = fit;
    // Full layout on a narrow pane keeps the plot in the top part and the cards
    // in the bottom lane, so the trigger line moves down into the lane.
    const lane = layout === 'full' && fit === 'narrow' && this.root.dataset.lane !== 'off';
    this.lineAt = lane ? Math.max(this.offset, NARROW_LANE_OFFSET) : this.offset;
    this.root.style.setProperty('--scrolly-offset', String(this.lineAt));

    // The hidden half of the layout is not drawn, so the preview check skips it.
    const inline = layout === 'inline';
    if (this.figure) this.figure.toggleAttribute('hidden', inline);
    if (this.figure) this.figure.setAttribute('data-layout-check', inline ? 'off' : 'on');
    this.inlineSlots().forEach((slot) => slot.parentElement.setAttribute('data-layout-check', inline ? 'on' : 'off'));
    this.root.querySelectorAll('[data-scrolly-action="reader"]').forEach((btn) => {
      btn.setAttribute('aria-pressed', String(this.readerMode));
      btn.textContent = this.readerMode ? 'Read as a scrolling story' : 'Read as a page';
      btn.hidden = forced;
    });

    if (changed && previous !== null) {
      this.root.dispatchEvent(new CustomEvent('scrolly:layout', {
        detail: { layout: layout, previous: previous, fit: fit, reason: why }
      }));
      // Keep the reader on the step they were reading.
      if (layout !== previous) this.goTo(this.index, 'layout', { smooth: false, focus: false });
    }
    this.root.dispatchEvent(new CustomEvent('scrolly:resize', {
      detail: { width: w, height: h, graphic: this.graphicBox() }
    }));
    if (reason !== 'load') this._setActive(this._resolve(), 'resize');
    this._updatePlayers();
  };

  Stage.prototype.setReaderMode = function (on) {
    this.readerMode = !!on;
    this._measure('reader');
  };

  /* ---- Active step ------------------------------------------------------- */

  Stage.prototype._setActive = function (i, reason, force) {
    i = clamp(i, 0, Math.max(0, this.steps.length - 1));
    if (i === this.index && !force) return;
    const previous = this.index;
    this.index = i;
    this.progress = 0;
    this.steps.forEach((s, k) => {
      s.classList.toggle('is-active', k === i);
      if (k === i) s.setAttribute('aria-current', 'step'); else s.removeAttribute('aria-current');
    });
    const step = this.steps[i];
    if (this.description && step) this.description.textContent = step.getAttribute('data-describe') || '';
    if (reason === 'scroll' || reason === 'link') this._announce(i);
    this.root.dispatchEvent(new CustomEvent('scrolly:step', {
      detail: {
        index: i,
        previous: previous,
        direction: i > previous ? 'down' : (i < previous ? 'up' : 'none'),
        reason: reason,
        step: step
      }
    }));
  };

  Stage.prototype._label = function (i) {
    const step = this.steps[i];
    if (!step) return '';
    return step.getAttribute('data-label') || text(step.querySelector('h2, h3, h4')) ||
      ('Step ' + (i + 1));
  };

  Stage.prototype._announce = function (i) {
    if (this.root.dataset.announce === 'off' || this.layout === 'inline') return;
    clearTimeout(this._announceTimer);
    this._announceTimer = setTimeout(() => {
      const step = this.steps[i];
      if (!step || i !== this.index) return;
      const extra = step.getAttribute('data-announce');
      this.status.textContent = 'Step ' + (i + 1) + ' of ' + this.steps.length + ': ' + this._label(i) +
        (extra ? '. ' + extra : '');
    }, ANNOUNCE_MS);
  };

  Stage.prototype._indexOf = function (target) {
    if (typeof target === 'number') return target >= 0 && target < this.steps.length ? target : -1;
    if (!target) return -1;
    return this.steps.findIndex((s) => s.id === target);
  };

  // Scroll so the step's center sits on the trigger line (inline: its top at
  // the top), then make it active.
  Stage.prototype.goTo = function (target, reason, opts) {
    const i = this._indexOf(target);
    if (i < 0) return;
    opts = opts || {};
    const step = this.steps[i];
    const r = step.getBoundingClientRect();
    const delta = this.layout === 'inline'
      ? r.top - this._top() - 16
      : r.top + r.height / 2 - this._line();
    const smooth = opts.smooth !== false && !this.reducedMotion;
    const top = Math.max(0, this._scrollTop() + delta);
    this._lockUntil = performance.now() + (smooth ? LOCK_MS : 50);
    (this.docScroller ? window : this.scroller).scrollTo({ top: top, behavior: smooth ? 'smooth' : 'auto' });
    this._setActive(i, reason || 'api', reason === 'load');
    if (opts.focus) step.focus({ preventScroll: true });
  };

  Stage.prototype._jumpTo = function (node) {
    const smooth = !this.reducedMotion;
    node.scrollIntoView({ block: 'start', behavior: smooth ? 'smooth' : 'auto' });
    node.focus({ preventScroll: true });
  };

  /* ---- Show-and-play ----------------------------------------------------- */

  // Elements with data-autoplay play while at least half of them is in view,
  // and pause when the reader scrolls away. Never under reduced motion.
  Stage.prototype._updatePlayers = function () {
    const players = this.root.querySelectorAll('[data-autoplay]');
    if (!players.length) return;
    const top = this._top();
    const bottom = top + this._height();
    players.forEach((node) => {
      const r = node.getBoundingClientRect();
      const seen = Math.max(0, Math.min(r.bottom, bottom) - Math.max(r.top, top));
      const visible = r.height > 0 && seen / r.height >= PLAY_RATIO && node.offsetParent !== null;
      const play = visible && !this.reducedMotion;
      if (node.tagName === 'VIDEO') {
        node.muted = true;
        node.setAttribute('playsinline', '');
        if (this.reducedMotion) node.setAttribute('controls', '');
        if (play && node.paused) { const p = node.play(); if (p && p.catch) p.catch(() => {}); }
        if (!play && !node.paused && !node.hasAttribute('data-user-played')) node.pause();
      } else if (node._scrollyPlaying !== play) {
        node._scrollyPlaying = play;
        this.root.dispatchEvent(new CustomEvent('scrolly:play', { detail: { element: node, playing: play } }));
      }
    });
  };

  /* ---- Public helpers ---------------------------------------------------- */

  // The plot area: the graphic body's size in px. In the full layout the shell
  // keeps it clear of the card lane, so the chart can fill it.
  Stage.prototype.graphicBox = function () {
    const g = this.graphic;
    if (!g || this.layout === 'inline') return { width: 0, height: 0 };
    return { width: g.clientWidth, height: g.clientHeight };
  };

  Stage.prototype.inlineSlots = function () {
    return this.steps.map((s) => s.querySelector(':scope > .scrolly-inline .scrolly-inline-body'));
  };

  // Call after adding, removing, or renaming steps.
  Stage.prototype.refresh = function () {
    this._collectSteps();
    this._buildJump();
    this._measure('resize');
    this._setActive(this._resolve(), 'resize', true);
  };

  window.ScrollyStage = {
    mount: function (root, options) { return new Stage(root, options || {}); },
    presets: PRESETS
  };
})();
