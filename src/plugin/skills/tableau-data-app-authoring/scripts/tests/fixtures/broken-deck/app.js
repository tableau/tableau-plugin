/*
 * Test fixture for test_preview_app.py. FIXED = false draws the three failures
 * seen in a published deck; the test flips it to true for the version that
 * follows chart-design.md and should check clean.
 *   1. ranked bars: two-line labels in tight rows, a negative value label on the category labels
 *   2. columns: value labels under negative bars on the x-axis labels
 *   3. text piece: more copy than the cell holds
 *   4. chart tooltip: a browser-default sans with a heavy black border, over the mark
 */
const FIXED = false;
const SVG = 'http://www.w3.org/2000/svg';

function el(name, attrs, text) {
  const n = document.createElementNS(SVG, name);
  Object.keys(attrs).forEach((k) => n.setAttribute(k, attrs[k]));
  if (text != null) n.textContent = text;
  return n;
}
function money(v) { return (v < 0 ? '−$' : '$') + Math.abs(v).toLocaleString('en-US'); }
function typeVar(node, name) { return parseFloat(getComputedStyle(node).getPropertyValue(name)) || 26; }

/* Truncate to a width with "…", measuring the real text. */
function fitText(t, text, width) {
  t.textContent = text;
  if (t.getComputedTextLength() <= width) return;
  let s = text;
  while (s.length > 1 && t.getComputedTextLength() > width) { s = s.slice(0, -1); t.textContent = s.trimEnd() + '…'; }
}

function bars(mount, rows) {
  const w = mount.clientWidth, h = mount.clientHeight;
  const svg = el('svg', { width: w, height: h, role: 'img', 'aria-label': 'Profit by sub-category' });
  if (FIXED) svg.style.display = 'block';  // an inline svg adds baseline space below itself
  mount.appendChild(svg);
  const size = FIXED ? typeVar(mount, '--type-label') : 38;
  const labelW = FIXED ? w * 0.34 : w * 0.2;
  const min = Math.min(0, ...rows.map((r) => r.v)), max = Math.max(0, ...rows.map((r) => r.v));
  const gutter = FIXED ? size * 5 : 0;  // room for a value label past each end
  const x0 = labelW + gutter, x1 = w - gutter;
  const x = (v) => x0 + ((v - min) / (max - min)) * (x1 - x0);
  const band = h / rows.length;
  rows.forEach((r, i) => {
    const y = i * band;
    if (FIXED) {
      const t = el('text', { x: 0, y: y + band / 2, 'dominant-baseline': 'middle', 'font-size': size });
      svg.appendChild(t);
      fitText(t, r.k, labelW - size);
    } else {
      // Two lines per label at 38px in a band that holds one.
      const words = r.k.split(' ');
      const half = Math.ceil(words.length / 2);
      [words.slice(0, half).join(' '), words.slice(half).join(' ')].forEach((line, j) => {
        svg.appendChild(el('text', { x: 0, y: y + band / 2 + (j - 0.5) * size * 1.15, 'dominant-baseline': 'middle', 'font-size': size }, line));
      });
    }
    const a = x(Math.min(0, r.v)), b = x(Math.max(0, r.v));
    svg.appendChild(interactive(el('rect', { x: a, y: y + band * 0.2, width: b - a, height: band * 0.6, fill: 'var(--da-color-accent, #4e79a7)' }), r.k, money(r.v)));
    const end = r.v < 0 ? a - 8 : b + 8;
    svg.appendChild(el('text', { x: end, y: y + band / 2, 'dominant-baseline': 'middle', 'text-anchor': r.v < 0 ? 'end' : 'start', 'font-size': size }, money(r.v)));
  });
}

function columns(mount, rows) {
  const w = mount.clientWidth, h = mount.clientHeight;
  const svg = el('svg', { width: w, height: h, role: 'img', 'aria-label': 'Profit by discount' });
  if (FIXED) svg.style.display = 'block';
  mount.appendChild(svg);
  const size = FIXED ? typeVar(mount, '--type-label') : 30;
  const meta = FIXED ? typeVar(mount, '--type-meta') : 30;
  const min = Math.min(0, ...rows.map((r) => r.v)), max = Math.max(0, ...rows.map((r) => r.v));
  const axisH = meta * 1.6;
  const gutter = FIXED ? size * 1.6 : 0;  // room for a value label past each bar end
  const top = gutter, bottom = h - axisH - gutter;
  const y = (v) => top + ((max - v) / (max - min)) * (bottom - top);
  const band = w / rows.length;
  rows.forEach((r, i) => {
    const cx = i * band + band / 2;
    const a = y(Math.max(0, r.v)), b = y(Math.min(0, r.v));
    svg.appendChild(interactive(el('rect', { x: cx - band * 0.3, y: a, width: band * 0.6, height: b - a, fill: 'var(--da-color-accent, #4e79a7)' }), r.k, money(r.v)));
    const ly = r.v < 0 ? b + size * 0.9 : a - size * 0.35;
    svg.appendChild(el('text', { x: cx, y: ly, 'text-anchor': 'middle', 'font-size': size }, money(r.v)));
    svg.appendChild(el('text', { x: cx, y: h - axisH * 0.3, 'text-anchor': 'middle', 'font-size': meta }, r.k));
  });
}

function takeaway(mount) {
  const lines = FIXED
    ? ['Every discount above 30% lost money.', 'The 50% tier lost the most: −$3,840.']
    : Array.from({ length: 9 }, (_, i) => `Point ${i + 1}: discounts above thirty percent turned profitable orders into losses across every region, and the deepest tiers lost the most money of all the tiers we looked at in the review.`);
  lines.forEach((line) => { const p = document.createElement('p'); p.textContent = line; mount.appendChild(p); });
}

/* One chart tooltip for the deck, shown on a mark's focus and hover. */
let tip = null;
function showTip(mark, name, value) {
  const deck = document.getElementById('deck');
  if (!tip) {
    tip = document.createElement('div');
    tip.setAttribute('role', 'tooltip');
    if (FIXED) tip.className = 'chart-tooltip';
    else tip.style.cssText = 'position:fixed;z-index:30;pointer-events:none;background:#fff;color:#000;' +
      'border:2px solid #000;box-shadow:0 6px 16px rgba(0,0,0,.4);padding:8px 12px;font:13px Helvetica, Arial, sans-serif;';
    deck.appendChild(tip);
  }
  tip.replaceChildren();
  const title = document.createElement('p');
  title.textContent = name;
  const rows = document.createElement('dl');
  const row = document.createElement('div');
  const dt = document.createElement('dt'), dd = document.createElement('dd');
  dt.textContent = 'Profit';
  dd.textContent = value;
  row.append(dt, dd);
  rows.appendChild(row);
  if (FIXED) { title.className = 'chart-tooltip-title'; rows.className = 'chart-tooltip-rows'; }
  else title.style.cssText = 'margin:0 0 4px;font-weight:bold';
  tip.append(title, rows);
  tip.hidden = false;
  const r = mark.getBoundingClientRect(), t = tip.getBoundingClientRect();
  if (FIXED) {
    // Above the mark (below when there's no room), never over it, inside the pane.
    let top = r.top - t.height - 8;
    if (top < 4) top = r.bottom + 8;
    const left = Math.min(Math.max(4, r.left + r.width / 2 - t.width / 2), innerWidth - t.width - 4);
    tip.style.left = left + 'px';
    tip.style.top = Math.min(top, innerHeight - t.height - 4) + 'px';
  } else {
    tip.style.left = (r.left + r.width / 2 - t.width / 2) + 'px';
    tip.style.top = (r.top + r.height / 2 - t.height / 2) + 'px';
  }
}
function hideTip() { if (tip) tip.hidden = true; }
document.addEventListener('keydown', (e) => { if (e.key === 'Escape') hideTip(); });

function interactive(mark, name, value) {
  mark.setAttribute('tabindex', '0');
  mark.setAttribute('aria-label', name + ': ' + value);
  const show = () => showTip(mark, name, value);
  mark.addEventListener('focus', show);
  mark.addEventListener('mouseenter', show);
  mark.addEventListener('blur', hideTip);
  mark.addEventListener('mouseleave', hideTip);
  return mark;
}

function rowsOf(result, key) {
  return result.data.map((r) => ({ k: r[key], v: r['SUM(Profit)'] }));
}

tableau.extensions.initializeAsync().then(async () => {
  const deck = DeckStage.mount(document.getElementById('deck'));
  const ds = (await tableau.extensions.worksheetContent.worksheet.getAllDataSourcesAsync()).find((d) => d.name === 'Superstore');
  const [products, discounts] = await Promise.all([
    ds.queryAsync({ fields: [{ fieldCaption: 'Sub-Category' }, { fieldCaption: 'Profit', function: 'SUM' }] }),
    ds.queryAsync({ fields: [{ fieldCaption: 'Discount' }, { fieldCaption: 'Profit', function: 'SUM' }] })
  ]);
  await document.fonts.ready;
  bars(document.getElementById('bars'), rowsOf(products, 'Sub-Category').sort((p, q) => q.v - p.v));
  columns(document.getElementById('columns'), rowsOf(discounts, 'Discount'));
  takeaway(document.getElementById('takeaway'));
  if (FIXED) document.querySelector('#answer .slide-title').textContent = 'Machines and deep discounts drove the loss';
  return deck;
});
