/*
 * tableau-stub.js: a stand-in for the Tableau Extensions API, used only by
 * preview_app.py to render a data app outside Tableau. Never packaged.
 *
 * preview_app.py loads it in place of tableau.extensions.*.js, after setting
 * window.__PREVIEW__ = { fixtures: [...], mode, scenario, datasources: [...] }.
 *
 * Each fixture is a saved query-datasource result:
 *   { "datasource": "<caption>", "query": { "fields": [...], ... }, "data": [ rows ] }
 * queryAsync(q) returns the fixture whose query equals q, else the one with the
 * same field captions. With no match it rejects, and the miss is reported.
 * scenario "empty" returns no rows; "error" rejects every query.
 */
(function () {
  'use strict';
  var cfg = window.__PREVIEW__ || {};
  var fixtures = cfg.fixtures || [];
  var scenario = cfg.scenario || 'data';
  var misses = (window.__PREVIEW_MISSES__ = []);
  var errors = (window.__PREVIEW_ERRORS__ = []);

  window.addEventListener('error', function (e) {
    errors.push(String((e.error && e.error.stack) || e.message));
  });
  window.addEventListener('unhandledrejection', function (e) {
    var r = e.reason;
    errors.push('Unhandled rejection: ' + String((r && (r.stack || r.message)) || r));
  });

  function norm(v) {
    if (Array.isArray(v)) return v.map(norm);
    if (v && typeof v === 'object') {
      var o = {};
      Object.keys(v).sort().forEach(function (k) { o[k] = norm(v[k]); });
      return o;
    }
    return v;
  }
  function same(a, b) { return JSON.stringify(norm(a)) === JSON.stringify(norm(b)); }
  function captions(q) {
    return ((q && q.fields) || []).map(function (f) {
      return String(f.fieldCaption || f.fieldName || f.fieldAlias || '');
    }).sort().join(' | ');
  }
  function copy(v) { return JSON.parse(JSON.stringify(v)); }

  var names = cfg.datasources && cfg.datasources.length ? cfg.datasources.slice() : [];
  fixtures.forEach(function (f) {
    if (f.datasource && names.indexOf(f.datasource) < 0) names.push(f.datasource);
  });
  if (!names.length) names.push('Datasource');

  function makeDataSource(name, index) {
    var mine = fixtures.filter(function (f) { return (f.datasource || names[0]) === name; });
    var fieldNames = [];
    mine.forEach(function (f) {
      ((f.query && f.query.fields) || []).forEach(function (fl) {
        var n = fl.fieldCaption || fl.fieldName;
        if (n && fieldNames.indexOf(n) < 0) fieldNames.push(n);
      });
    });
    var fields = fieldNames.map(function (n) {
      return { name: n, id: n, description: '', isHidden: false, isCalculatedField: false };
    });
    return {
      name: name,
      id: 'preview-datasource-' + index,
      isExtract: false,
      fields: fields,
      getFieldsAsync: function () { return Promise.resolve(fields); },
      getActiveTablesAsync: function () { return Promise.resolve([]); },
      getConnectionSummariesAsync: function () { return Promise.resolve([]); },
      refreshAsync: function () { return Promise.resolve(); },
      queryAsync: function (q) {
        if (scenario === 'error') {
          return Promise.reject(new Error('Preview: simulated query failure (scenario "error").'));
        }
        var hit = null;
        mine.some(function (f) { if (same(f.query, q)) { hit = f; return true; } return false; });
        if (!hit) {
          var key = captions(q);
          mine.some(function (f) { if (captions(f.query) === key) { hit = f; return true; } return false; });
        }
        if (!hit) {
          misses.push({ datasource: name, fields: captions(q), query: copy(q || {}) });
          return Promise.reject(new Error('Preview: no fixture for a query on "' + name + '" with fields: ' + captions(q)));
        }
        return Promise.resolve({ data: scenario === 'empty' ? [] : copy(hit.data || []) });
      }
    };
  }

  var dataSources = names.map(makeDataSource);
  function allDataSources() { return Promise.resolve(dataSources.slice()); }

  var store = copy(cfg.settings || {});
  var settingsListeners = [];
  var settings = {
    get: function (k) { return Object.prototype.hasOwnProperty.call(store, k) ? store[k] : undefined; },
    getAll: function () { return copy(store); },
    set: function (k, v) { store[k] = String(v); },
    erase: function (k) { delete store[k]; },
    saveAsync: function () { return Promise.resolve(copy(store)); },
    isModified: false,
    addEventListener: function (type, fn) {
      settingsListeners.push(fn);
      return function () { settingsListeners.splice(settingsListeners.indexOf(fn), 1); };
    }
  };

  function noopListener() { return function () {}; }
  var worksheet = {
    name: 'Sheet 1',
    getDataSourcesAsync: allDataSources,
    getAllDataSourcesAsync: allDataSources,
    getSummaryDataAsync: function () { return Promise.resolve({ data: [], columns: [], totalRowCount: 0 }); },
    getVisualSpecificationAsync: function () { return Promise.resolve({ marksSpecifications: [] }); },
    addEventListener: noopListener
  };

  window.tableau = window.tableau || {};
  window.tableau.TableauEventType = {
    SettingsChanged: 'settings-changed',
    SummaryDataChanged: 'summary-data-changed',
    WorksheetFormattingChanged: 'worksheet-formatting-changed',
    FilterChanged: 'filter-changed',
    MarkSelectionChanged: 'mark-selection-changed',
    ParameterChanged: 'parameter-changed'
  };
  window.tableau.extensions = {
    initializeAsync: function () { return Promise.resolve(); },
    environment: {
      mode: cfg.mode || 'viewing',
      apiVersion: '1.12.0',
      context: 'desktop',
      language: 'en',
      locale: 'en-us',
      operatingSystem: 'preview',
      tableauVersion: 'preview'
    },
    settings: settings,
    worksheetContent: { worksheet: worksheet },
    workbook: { getAllDataSourcesAsync: allDataSources },
    ui: {
      displayDialogAsync: function () { return Promise.reject(new Error('Preview: dialogs are not available.')); },
      closeDialog: function () {}
    },
    setClickThroughAsync: function () { return Promise.resolve(); }
  };
})();
