/*
 * layout-check.js: finds text that is cut off, spills out of its view, overlaps
 * other text, or is smaller than the floor, in a rendered data app. Used only by
 * preview_app.py (references/4-build/verify-app.md). Never packaged.
 *
 *   LayoutCheck.run(root?)   -> [problem, ...]   check what is rendered now
 *   LayoutCheck.autorun(opts) -> Promise<report> wait for the app to settle,
 *                                                render every deck slide, check,
 *                                                and publish the report
 *       opts: { goTo: N (show deck slide N, for a screenshot), tooltip: true
 *               (with goTo, or alone on a page: show the first chart's tooltip
 *               for a screenshot), finalView, quietMs, maxMs }
 *
 * A problem is { type, view, target, text, detail }. Types:
 *   clipped      text cut off by an ancestor that hides overflow (overflow: hidden, an <svg>)
 *   overflow     a box whose content is bigger than the box (scrollWidth/Height > client)
 *   outside      text that extends past its view (the piece, slide, or data-tableau-view region)
 *   overlap      two pieces of text that cover each other
 *   too-small    text below the floor (--type-floor on the container, else 11px)
 *   budget       more lines than allowed (.slide-title, .slide-subtext, [data-max-lines])
 *   empty-view   a chart mount (.piece-chart .piece-body, [data-tableau-view]) with nothing drawn
 *   tooltip-missing  focusing (then hovering) a chart's first focusable mark shows no tooltip
 *   tooltip-style    the chart tooltip isn't styled from the tokens: a family that is not a
 *                    --da-font-* family (the shell's or a browser default), text under 12
 *                    screen px, a border over 1px, a background other than --da-color-panel
 *                    or --da-color-surface, or a border color other than --da-color-border
 *   tooltip-covers   the tooltip covers the mark it describes
 *   tooltip-outside  the tooltip extends past the viewport
 *
 * The tooltip pass (autorun, skipped for screenshot runs) focuses the first
 * [tabindex] mark of each chart mount that has an <svg> or <canvas> and isn't
 * inside [data-interaction="static"], slide by slide on a deck
 * (chart-design.md, Chart tooltip and Default interactivity).
 *
 * The shell (everything inside [data-shell] outside its data-shell-content
 * containers, except chart tooltips; on a deck, everything in .deck outside the
 * slides) is not content and is not checked.
 *
 * Works for any template. Hidden deck slides use visibility: hidden, which keeps
 * their layout, so every slide is checked in one pass. Thumbnail copies
 * (.is-thumb) and elements with no layout (display: none) are skipped.
 */
(function () {
  'use strict';

  var VIEW_SELECTOR = '.piece, [data-tableau-view], .slide';
  var VIEW_ROOT_SELECTOR = '.slide, [data-tableau-view]';
  var LINE_BUDGETS = [['.slide-title', 2], ['.slide-subtext', 2]];
  var DEFAULT_FLOOR = 11;
  var MOUNT_SELECTOR = '.piece-chart .piece-body, [data-tableau-view]';
  var TIP_SELECTOR = '[role="tooltip"], .chart-tooltip, [class*="tooltip"]';
  var TIP_FLOOR = 12;
  var FONT_TOKENS = ['--da-font-text', '--da-font-label', '--da-font-title', '--da-font-story', '--da-font-display'];

  function skip(el) {
    if (!el.closest) return false;
    // Screen-reader-only text is clipped to 1px on purpose.
    if (el.closest('.is-thumb, script, style, template, noscript, .slide-notes, ' +
      '.sr-only, .visually-hidden, [class*="sr-only"], [data-layout-check="off"]')) return true;
    // The shell is not content (design-system.md, Style layers). A shell root
    // carries data-shell, and data-shell-content names its content containers
    // (templates/routing.md, Body sections). .deck covers decks built before that.
    if (el.closest(TIP_SELECTOR)) return false;
    var shell = el.closest('[data-shell]');
    if (shell) {
      var content = shell.getAttribute('data-shell-content');
      return !(content && el.closest(content));
    }
    return !!(el.closest('.deck') && !el.closest('.slide'));
  }

  function px(v) { var n = parseFloat(v); return isNaN(n) ? null : n; }

  /* Local (unscaled) px per screen px for an element inside a scaled stage. */
  function stageScale(el) {
    var slide = el.closest && el.closest('.slide');
    if (!slide || !slide.offsetWidth) return 1;
    var r = slide.getBoundingClientRect();
    return r.width / slide.offsetWidth || 1;
  }

  function describe(el) {
    if (!el || el.nodeType !== 1) return '';
    var parts = [];
    var node = el;
    while (node && node.nodeType === 1 && parts.length < 4) {
      var s = node.tagName.toLowerCase();
      if (node.id) { parts.unshift(s + '#' + node.id); break; }
      var cls = (node.getAttribute('class') || '').trim().split(/\s+/).filter(Boolean).slice(0, 2);
      if (cls.length) s += '.' + cls.join('.');
      parts.unshift(s);
      node = node.parentElement;
    }
    return parts.join(' > ');
  }

  function viewOf(el) {
    var v = el.closest && el.closest(VIEW_ROOT_SELECTOR);
    if (!v) return 'page';
    var slide = v.classList && v.classList.contains('slide') ? v : null;
    if (slide) {
      var all = Array.prototype.filter.call(document.querySelectorAll('.slide'), function (s) { return !s.classList.contains('is-thumb'); });
      return 'slide ' + (all.indexOf(slide) + 1) + (slide.id ? ' (#' + slide.id + ')' : '');
    }
    return v.getAttribute('data-tableau-view') || describe(v);
  }

  function snippet(text) {
    var t = String(text || '').replace(/\s+/g, ' ').trim();
    return t.length > 70 ? t.slice(0, 67) + '...' : t;
  }

  /* One box per rendered line of text: HTML text nodes by line, SVG <text> whole. */
  function textBoxes(root) {
    var boxes = [];
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null);
    var node;
    var svgDone = new Set();
    while ((node = walker.nextNode())) {
      if (!node.nodeValue || !node.nodeValue.trim()) continue;
      var el = node.parentElement;
      if (!el || skip(el)) continue;
      var svgText = el.closest('text');
      if (svgText && el.closest('svg')) {
        if (svgDone.has(svgText)) continue;
        svgDone.add(svgText);
        var sr = svgText.getBoundingClientRect();
        if (sr.width && sr.height) boxes.push({ el: svgText, rect: sr, text: svgText.textContent, svg: true });
        continue;
      }
      var cs = getComputedStyle(el);
      if (cs.visibility === 'hidden' && !el.closest('.slide')) continue;
      if (cs.opacity === '0' && !el.closest('.slide')) continue;
      var range = document.createRange();
      range.selectNodeContents(node);
      var rects = range.getClientRects();
      for (var i = 0; i < rects.length; i++) {
        if (rects[i].width > 0.5 && rects[i].height > 0.5) {
          boxes.push({ el: el, rect: rects[i], text: node.nodeValue, svg: false });
        }
      }
    }
    return boxes;
  }

  function inside(inner, outer, tol) {
    return inner.left >= outer.left - tol && inner.right <= outer.right + tol &&
      inner.top >= outer.top - tol && inner.bottom <= outer.bottom + tol;
  }

  /* Text box shrunk to its ink: font boxes include ascent and descent padding. */
  function ink(r) {
    var dy = r.height * 0.15;
    return { left: r.left + 1, right: r.right - 1, top: r.top + dy, bottom: r.bottom - dy };
  }

  function intersects(a, b) {
    var w = Math.min(a.right, b.right) - Math.max(a.left, b.left);
    var h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
    return w > 0.5 && h > 0.5 ? { w: w, h: h } : null;
  }

  function clipsOverflow(cs) {
    return /(hidden|clip)/.test(cs.overflowX + ' ' + cs.overflowY);
  }

  function run(root) {
    root = root || document.body;
    var problems = [];
    var seen = new Set();
    function add(p) {
      var k = p.type + '|' + p.target + '|' + p.text + '|' + (p.detail || '');
      if (seen.has(k)) return;
      seen.add(k);
      problems.push(p);
    }

    var boxes = textBoxes(root);

    /* clipped, outside, too-small */
    boxes.forEach(function (b) {
      var el = b.el;
      var scale = stageScale(el);
      var target = describe(el);
      // An ancestor that hides overflow (or an <svg>, which clips by default) cuts the text off.
      var a = b.svg ? el.closest('svg') : el.parentElement;
      var view = el.closest(VIEW_SELECTOR);
      // Text inside a scroll box (a data table) is reached by scrolling, so it may sit
      // past the box and the view; the overflow pass still flags a scroll box on a slide.
      var scrolled = getComputedStyle(el).textOverflow === 'ellipsis';
      while (a && a !== document.documentElement) {
        if (a.classList && a.classList.contains('deck-viewport')) break;
        var acs = getComputedStyle(a);
        if (!b.svg && /(auto|scroll)/.test(acs.overflowX + ' ' + acs.overflowY)) { scrolled = true; break; }
        var clips = a.tagName.toLowerCase() === 'svg' ? acs.overflow !== 'visible' : clipsOverflow(acs);
        if (clips && !inside(b.rect, a.getBoundingClientRect(), 1)) {
          add({ type: 'clipped', view: viewOf(el), target: target, text: snippet(b.text),
                detail: 'cut off by ' + describe(a) });
          break;
        }
        if (a === view) break;
        a = a.parentElement;
      }
      if (view && !scrolled && !inside(b.rect, view.getBoundingClientRect(), 1)) {
        add({ type: 'outside', view: viewOf(el), target: target, text: snippet(b.text),
              detail: 'extends past ' + describe(view) });
      }
      var cs = getComputedStyle(el);
      var size = px(cs.fontSize);
      if (b.svg) {
        var ctm = el.getScreenCTM && el.getScreenCTM();
        if (ctm && size) size = size * Math.sqrt(ctm.a * ctm.a + ctm.b * ctm.b) / scale;
      }
      var floor = px(cs.getPropertyValue('--type-floor')) || DEFAULT_FLOOR;
      if (size && size < floor - 0.25) {
        add({ type: 'too-small', view: viewOf(el), target: target, text: snippet(b.text),
              detail: size.toFixed(1) + 'px, floor ' + floor + 'px' });
      }
    });

    /* overlap: text over text, within one view */
    var groups = new Map();
    boxes.forEach(function (b) {
      var v = b.el.closest(VIEW_ROOT_SELECTOR) || document.body;
      if (!groups.has(v)) groups.set(v, []);
      groups.get(v).push(b);
    });
    groups.forEach(function (list) {
      for (var i = 0; i < list.length; i++) {
        var ai = ink(list[i].rect);
        for (var j = i + 1; j < list.length; j++) {
          var A = list[i], B = list[j];
          if (A.el === B.el) continue;
          if (A.el.contains(B.el) || B.el.contains(A.el)) {
            if (!A.svg && !B.svg) continue;
          }
          var hit = intersects(ai, ink(B.rect));
          if (hit) {
            add({ type: 'overlap', view: viewOf(A.el), target: describe(A.el), text: snippet(A.text),
                  detail: 'covers "' + snippet(B.text) + '" (' + describe(B.el) + '), ' +
                          Math.round(hit.w) + 'x' + Math.round(hit.h) + ' screen px' });
          }
        }
      }
    });

    /* overflow: boxes whose content is bigger than the box */
    root.querySelectorAll('*').forEach(function (el) {
      if (skip(el) || !el.textContent.trim()) return;
      if (el.tagName.toLowerCase() === 'svg' || el.closest('svg')) return;
      var cs = getComputedStyle(el);
      if (cs.display === 'none' || cs.display === 'inline') return;
      var fixed = clipsOverflow(cs) || /(auto|scroll)/.test(cs.overflowX + ' ' + cs.overflowY);
      if (!fixed || !el.clientHeight) return;
      if (/(auto|scroll)/.test(cs.overflowY) && !el.closest('.slide')) return; // a scrolling page region is fine
      var dx = el.scrollWidth - el.clientWidth, dy = el.scrollHeight - el.clientHeight;
      // One line truncated with an ellipsis is deliberate (chart-design.md, Data tables).
      if (cs.textOverflow === 'ellipsis' && dy <= 1) return;
      if (dx > 1 || dy > 1) {
        add({ type: 'overflow', view: viewOf(el), target: describe(el), text: snippet(el.textContent),
              detail: 'content is ' + Math.max(dx, 0) + 'px wider and ' + Math.max(dy, 0) + 'px taller than the box' });
      }
    });

    /* budget: too many lines */
    var budgeted = LINE_BUDGETS.map(function (pair) {
      return Array.prototype.map.call(root.querySelectorAll(pair[0]), function (el) { return [el, pair[1]]; });
    }).reduce(function (a, b) { return a.concat(b); }, []);
    Array.prototype.forEach.call(root.querySelectorAll('[data-max-lines]'), function (el) {
      budgeted.push([el, parseInt(el.getAttribute('data-max-lines'), 10)]);
    });
    budgeted.forEach(function (pair) {
      var el = pair[0], max = pair[1];
      if (skip(el) || !max) return;
      var range = document.createRange();
      range.selectNodeContents(el);
      var tops = [];
      Array.prototype.forEach.call(range.getClientRects(), function (r) {
        if (r.width < 1) return;
        if (!tops.some(function (t) { return Math.abs(t - r.top) < r.height / 2; })) tops.push(r.top);
      });
      if (tops.length > max) {
        add({ type: 'budget', view: viewOf(el), target: describe(el), text: snippet(el.textContent),
              detail: tops.length + ' lines, budget ' + max });
      }
    });

    /* empty-view: a chart mount with nothing drawn */
    root.querySelectorAll('.piece-chart .piece-body, [data-tableau-view]').forEach(function (el) {
      if (skip(el)) return;
      if (!el.children.length && !el.textContent.trim()) {
        add({ type: 'empty-view', view: viewOf(el), target: describe(el), text: '',
              detail: 'nothing was drawn here' });
      }
    });

    return problems;
  }

  /* ---- Chart tooltips ---------------------------------------------------- */

  function wait(ms) { return new Promise(function (resolve) { setTimeout(resolve, ms); }); }

  function contentSlides() {
    return Array.prototype.filter.call(document.querySelectorAll('.slide'), function (s) { return !s.classList.contains('is-thumb'); });
  }

  function chartMounts(scope) {
    return Array.prototype.filter.call(scope.querySelectorAll(MOUNT_SELECTOR), function (m) {
      return !skip(m) && !m.closest('[data-interaction="static"]') && !!m.querySelector('svg, canvas');
    });
  }

  function visibleTips() {
    return Array.prototype.filter.call(document.querySelectorAll(TIP_SELECTOR), function (t) {
      if (t.closest('svg, .is-thumb')) return false;
      if (t.parentElement && t.parentElement.closest(TIP_SELECTOR)) return false;  // a part of a tooltip
      var cs = getComputedStyle(t), r = t.getBoundingClientRect();
      return cs.display !== 'none' && cs.visibility !== 'hidden' && parseFloat(cs.opacity) > 0.05 &&
        r.width > 1 && r.height > 1 && !!t.textContent.trim();
    });
  }

  function firstFamily(list) {
    return String(list || '').split(',')[0].replace(/["']/g, '').trim().toLowerCase();
  }

  /* A token's color as the browser computes it, or null when the token isn't set. */
  function tokenColor(name) {
    if (!getComputedStyle(document.documentElement).getPropertyValue(name).trim()) return null;
    var p = document.createElement('div');
    p.style.cssText = 'position:absolute;width:0;height:0;visibility:hidden;color:var(' + name + ')';
    document.body.appendChild(p);
    var c = getComputedStyle(p).color;
    document.body.removeChild(p);
    return c;
  }

  function sameColor(a, b) { return String(a).replace(/\s/g, '') === String(b).replace(/\s/g, ''); }

  function pointer(mark, types) {
    var r = mark.getBoundingClientRect();
    var init = { bubbles: true, cancelable: true, clientX: r.left + r.width / 2, clientY: r.top + r.height / 2 };
    types.forEach(function (type) {
      var E = /^pointer/.test(type) && window.PointerEvent ? PointerEvent : MouseEvent;
      var opts = Object.assign({}, init, { bubbles: !/(enter|leave)$/.test(type) });
      mark.dispatchEvent(new E(type, opts));
    });
  }
  function hover(mark) { pointer(mark, ['pointerover', 'pointerenter', 'mouseover', 'mouseenter', 'pointermove', 'mousemove']); }
  function unhover(mark) { pointer(mark, ['pointerout', 'pointerleave', 'mouseout', 'mouseleave']); }

  /* Check the tooltip that appeared for a mark; false when none did. */
  function checkTip(mark, mount, before, add) {
    var tips = visibleTips().filter(function (t) { return before.indexOf(t) < 0; });
    if (!tips.length) return false;
    var tip = tips[0], r = tip.getBoundingClientRect();
    var view = viewOf(mount), target = describe(tip), text = snippet(tip.textContent);
    var root = getComputedStyle(document.documentElement);
    var families = FONT_TOKENS.map(function (v) { return firstFamily(root.getPropertyValue(v)); }).filter(Boolean);
    var shellFont = firstFamily(getComputedStyle(mount.closest('.deck') || document.documentElement).getPropertyValue('--deck-font-ui'));
    var style = [];
    var parts = [tip].concat(Array.prototype.slice.call(tip.querySelectorAll('*')));
    parts.forEach(function (el) {
      var own = Array.prototype.some.call(el.childNodes, function (n) { return n.nodeType === 3 && n.nodeValue.trim(); });
      if (!own) return;
      var cs = getComputedStyle(el), fam = firstFamily(cs.fontFamily);
      if (families.length && families.indexOf(fam) < 0) {
        style.push('font "' + fam + '"' + (shellFont && fam === shellFont ? ' is the shell\'s font' : ' is not a token family'));
      }
      var size = px(cs.fontSize) * stageScale(el);
      if (size && size < TIP_FLOOR - 0.25) style.push('text ' + size.toFixed(1) + 'px, floor ' + TIP_FLOOR + 'px');
    });
    var tcs = getComputedStyle(tip);
    var bw = Math.max(px(tcs.borderTopWidth) || 0, px(tcs.borderLeftWidth) || 0);
    if (bw > 1.5) style.push('border ' + bw + 'px, use 1px color-border');
    var panel = tokenColor('--da-color-panel'), surface = tokenColor('--da-color-surface'), border = tokenColor('--da-color-border');
    if (panel && !sameColor(tcs.backgroundColor, panel) && !(surface && sameColor(tcs.backgroundColor, surface))) style.push('background ' + tcs.backgroundColor + ', not color-panel ' + panel);
    if (border && bw > 0 && !sameColor(tcs.borderTopColor, border)) style.push('border color ' + tcs.borderTopColor + ', not color-border ' + border);
    style.filter(function (d, i) { return style.indexOf(d) === i; }).forEach(function (d) {
      add({ type: 'tooltip-style', view: view, target: target, text: text, detail: d + ' (chart-design.md, Chart tooltip)' });
    });
    if (intersects(r, mark.getBoundingClientRect())) {
      add({ type: 'tooltip-covers', view: view, target: target, text: text, detail: 'covers the mark ' + describe(mark) });
    }
    if (!inside(r, { left: 0, top: 0, right: innerWidth, bottom: innerHeight }, 1)) {
      add({ type: 'tooltip-outside', view: view, target: target, text: text, detail: 'extends past the ' + innerWidth + 'x' + innerHeight + ' viewport' });
    }
    return true;
  }

  function firstMark(mount) { return mount.querySelector('[tabindex]:not([tabindex="-1"])'); }

  function probeMount(mount, add) {
    var mark = firstMark(mount);
    if (!mark) {
      add({ type: 'tooltip-missing', view: viewOf(mount), target: describe(mount), text: '',
            detail: 'no focusable mark: give data marks tabindex="0" and a tooltip on focus (chart-design.md, Default interactivity)' });
      return Promise.resolve();
    }
    var before = visibleTips();
    mark.focus({ preventScroll: true });
    return wait(150).then(function () {
      if (checkTip(mark, mount, before, add)) return;
      hover(mark);
      return wait(150).then(function () {
        var found = checkTip(mark, mount, before, add);
        add({ type: 'tooltip-missing', view: viewOf(mount), target: describe(mark), text: '',
              detail: found ? 'shown on hover but not on keyboard focus' : 'no tooltip on focus or hover (chart-design.md, Chart tooltip)' });
      });
    }).then(function () {
      unhover(mark);
      mark.blur();
      return wait(100);
    });
  }

  function showSlide(n, quiet, max) {
    press('Home');
    for (var i = 1; i < n; i++) press('ArrowRight');
    return settle(quiet, max);
  }

  function tooltipPass(isDeck, quiet, max) {
    var problems = [], seen = new Set();
    function add(p) {
      var k = p.type + '|' + p.view + '|' + p.detail;
      if (!seen.has(k)) { seen.add(k); problems.push(p); }
    }
    var scopes = isDeck
      ? contentSlides().map(function (s, i) { return { el: s, index: i + 1 }; }).filter(function (sc) { return chartMounts(sc.el).length; })
      : [{ el: document.body, index: 0 }];
    var chain = Promise.resolve();
    scopes.forEach(function (sc) {
      chain = chain.then(function () { return isDeck ? showSlide(sc.index, quiet, max) : null; }).then(function () {
        var inner = Promise.resolve();
        chartMounts(sc.el).forEach(function (m) { inner = inner.then(function () { return probeMount(m, add); }); });
        return inner;
      });
    });
    return chain.then(function () { return problems; });
  }

  /* For a screenshot: leave the first chart's tooltip showing. */
  function showTip(scope) {
    var mount = chartMounts(scope)[0], mark = mount && firstMark(mount);
    if (!mark) return Promise.resolve();
    mark.focus({ preventScroll: true });
    hover(mark);
    return wait(200);
  }

  function settle(quietMs, maxMs) {
    return new Promise(function (resolve) {
      var last = Date.now(), start = Date.now();
      var obs = new MutationObserver(function () { last = Date.now(); });
      obs.observe(document.documentElement, { subtree: true, childList: true, attributes: true, characterData: true });
      (function tick() {
        var now = Date.now();
        if (now - last >= quietMs || now - start >= maxMs) { obs.disconnect(); resolve(); return; }
        setTimeout(tick, 50);
      })();
    });
  }

  function clickView(view) {
    var item = document.querySelector('.deck-menu [data-view="' + view + '"]');
    if (item) item.click();
    return !!item;
  }

  function press(key) {
    document.body.dispatchEvent(new KeyboardEvent('keydown', { key: key, bubbles: true, cancelable: true }));
  }

  function publish(report) {
    window.__LAYOUT_REPORT__ = report;
    var out = document.getElementById('__layout_report');
    if (!out) {
      out = document.createElement('script');
      out.type = 'application/json';
      out.id = '__layout_report';
      document.body.appendChild(out);
    }
    out.textContent = JSON.stringify(report);
    document.documentElement.setAttribute('data-layout-report', 'done');
    return report;
  }

  function autorun(opts) {
    opts = opts || {};
    var quiet = opts.quietMs || 600, max = opts.maxMs || 8000;
    var fonts = document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve();
    var isDeck = !!document.querySelector('.deck .slide');
    return fonts.then(function () { return settle(quiet, max); }).then(function () {
      // Grid view renders every slide (template.md, app.js snippet); then back to Presentation.
      if (isDeck && clickView('grid')) return settle(quiet, max).then(function () { clickView(opts.finalView || 'presentation'); return settle(quiet, max); });
    }).then(function () {
      // goTo: show slide N (1-based) for a screenshot, using the deck's own keys.
      if (isDeck && opts.goTo > 1) return showSlide(opts.goTo, quiet, max);
    }).then(function () {
      var problems = run(document.body);
      var shot = opts.goTo || opts.tooltip;
      var tips = shot ? Promise.resolve([]) : tooltipPass(isDeck, Math.min(quiet, 300), max);
      return tips.then(function (tipProblems) {
        if (!opts.tooltip) return tipProblems;
        var scope = isDeck ? contentSlides()[(opts.goTo || 1) - 1] : document.body;
        return (scope ? showTip(scope) : Promise.resolve()).then(function () { return tipProblems; });
      }).then(function (tipProblems) { return problems.concat(tipProblems); });
    }).then(function (problems) {
      var slides = contentSlides();
      return publish({
        url: location.href,
        viewport: { width: innerWidth, height: innerHeight },
        deck: isDeck,
        charts: chartMounts(document.body).length,
        slides: slides.map(function (s, i) {
          var t = s.querySelector('.slide-title');
          return { index: i + 1, id: s.id || null, title: t ? snippet(t.textContent) : null, charts: chartMounts(s).length };
        }),
        problems: problems,
        errors: (window.__PREVIEW_ERRORS__ || []).slice(),
        missingFixtures: (window.__PREVIEW_MISSES__ || []).slice()
      });
    }).catch(function (err) {
      return publish({ url: location.href, problems: [], errors: ['layout-check failed: ' + String(err && err.stack || err)], missingFixtures: [] });
    });
  }

  window.LayoutCheck = { run: run, autorun: autorun };
})();
