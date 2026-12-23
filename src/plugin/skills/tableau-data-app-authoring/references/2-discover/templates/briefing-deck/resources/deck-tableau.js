/*
 * deck-tableau.js: connects a Slide Deck (deck-stage.js) to Tableau.
 *
 * A classic script. Load it after deck-stage.js and before app.js, and call it
 * once the Extensions API has initialized (render first, initialize second):
 *
 *   const deck = DeckStage.mount(document.getElementById('deck'));
 *   // ...render the first slides...
 *   tableau.extensions.initializeAsync().then(() => DeckTableau.connect(deck));
 *
 * Speaker notes live in the workbook settings under one key (default
 * 'deck-notes') as JSON: {slideKey: text}. In authoring mode (Desktop, or Edit
 * on Cloud/Server) the notes are editable, and each edit is saved to the
 * settings after a short pause. The workbook keeps them only when the author
 * saves the workbook. In viewing mode the notes are read-only. In Presentation
 * view the notes are never shown; the menu item is greyed out.
 *
 * Options: key ('deck-notes'), debounceMs (800).
 * Returns {mode, flush()}. flush() saves a pending edit now.
 */
(function () {
  'use strict';

  function errorText(err) {
    return (err && (err.message || err.toString())) || 'unknown error';
  }

  function connect(deck, options = {}) {
    const key = options.key || 'deck-notes';
    const debounceMs = options.debounceMs == null ? 800 : options.debounceMs;
    const ext = window.tableau && window.tableau.extensions;

    if (!ext || !ext.settings || !ext.environment) {
      deck.setNotesEditable(false);
      return { mode: 'none', flush: () => Promise.resolve() };
    }

    const settings = ext.settings;
    const mode = ext.environment.mode; // 'authoring' | 'viewing'
    const editable = mode === 'authoring';

    function readSaved() {
      const raw = settings.get(key);
      if (!raw) return null;
      try {
        const map = JSON.parse(raw);
        return map && typeof map === 'object' && !Array.isArray(map) ? map : null;
      } catch (e) {
        deck.setNotesStatus('Saved speaker notes could not be read', 'error');
        return null;
      }
    }

    const saved = readSaved();
    if (saved) deck.loadNotes(saved);
    deck.setNotesEditable(editable);

    let timer = null;
    let saving = null;   // the save in flight
    let dirty = false;   // an edit is waiting for a save

    // One save at a time: settings.set throws while a save is in progress.
    function save() {
      clearTimeout(timer);
      timer = null;
      if (saving) return saving.then(save);
      if (!dirty) return Promise.resolve();
      dirty = false;
      deck.setNotesStatus('Saving…', 'info');
      try {
        settings.set(key, JSON.stringify(deck.notesMap()));
      } catch (err) {
        dirty = true;
        deck.setNotesStatus("Couldn't save speaker notes: " + errorText(err), 'error');
        return Promise.resolve();
      }
      saving = settings.saveAsync().then(
        () => {
          saving = null;
          if (dirty) return save();
          deck.setNotesStatus('Saved. Save the workbook to keep speaker notes', 'ok');
          return undefined;
        },
        (err) => {
          saving = null;
          dirty = true;
          deck.setNotesStatus("Couldn't save speaker notes: " + errorText(err), 'error');
        }
      );
      return saving;
    }

    if (editable) {
      deck.root.addEventListener('deck:notes', () => {
        dirty = true;
        deck.setNotesStatus('Not saved yet', 'info');
        clearTimeout(timer);
        timer = setTimeout(save, debounceMs);
      });
      window.addEventListener('beforeunload', () => { if (dirty) save(); });
    }

    // Another copy of the extension (or the author) changed the settings.
    const eventType = window.tableau.TableauEventType && window.tableau.TableauEventType.SettingsChanged;
    if (eventType && settings.addEventListener) {
      settings.addEventListener(eventType, () => {
        if (saving || dirty) return; // our own save, or edits that will overwrite it
        const map = readSaved();
        if (map) deck.loadNotes(map);
      });
    }

    return { mode, flush: save };
  }

  window.DeckTableau = { connect };
})();
