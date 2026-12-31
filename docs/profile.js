/* Player profile: one plain JSON document, kept in this browser and readable by
 * any other game on the same origin.
 *
 *   window.NewsCrosswordProfile.get()          the whole profile
 *   window.NewsCrosswordProfile.exportJSON()   the same, pretty printed
 *   window.NewsCrosswordProfile.subscribe(fn)  called on every change
 *   window.NewsCrosswordProfile.record(entry)  add one finished puzzle
 *   window.NewsCrosswordProfile.unlock(id, label)
 *   window.NewsCrosswordProfile.clear()
 *
 * Schema: news-crossword.player/1  (documented in the README)
 */
(function () {
  var KEY = "news-crossword.profile.v1";
  var SCHEMA = "news-crossword.player/1";
  var listeners = [];

  function iso() { return new Date().toISOString(); }

  function empty() {
    return {
      schema: SCHEMA,
      player: {
        id: "p-" + Math.random().toString(36).slice(2, 10),
        onboarded: false,
        interests: [],
        level: null,
        level_set_at: null,
        created_at: iso()
      },
      puzzles: [],
      achievements: [],
      totals: { puzzles: 0, solved: 0, time_ms: 0, wrong_letters: 0, hints_used: 0 },
      updated_at: iso()
    };
  }

  function read() {
    try {
      var raw = localStorage.getItem(KEY);
      if (!raw) return empty();
      var parsed = JSON.parse(raw);
      if (!parsed || parsed.schema !== SCHEMA) return empty();
      return parsed;
    } catch (e) {
      return empty();
    }
  }

  function notify(profile) {
    for (var i = 0; i < listeners.length; i++) {
      try { listeners[i](profile); } catch (e) {}
    }
    try {
      window.dispatchEvent(new CustomEvent("news-crossword-profile", { detail: profile }));
    } catch (e) {}
  }

  function write(profile) {
    profile.updated_at = iso();
    try { localStorage.setItem(KEY, JSON.stringify(profile)); } catch (e) {}
    notify(profile);
    return profile;
  }

  function update(fn) {
    var profile = read();
    fn(profile);
    return write(profile);
  }

  function record(entry) {
    return update(function (p) {
      p.puzzles.push(entry);
      p.totals.puzzles += 1;
      p.totals.solved += entry.solved || 0;
      p.totals.time_ms += entry.duration_ms || 0;
      p.totals.wrong_letters += entry.wrong_letters || 0;
      p.totals.hints_used += entry.hints_used || 0;
    });
  }

  function unlock(id, label) {
    var fresh = false;
    update(function (p) {
      for (var i = 0; i < p.achievements.length; i++) {
        if (p.achievements[i].id === id) return;
      }
      p.achievements.push({ id: id, label: label, at: iso() });
      fresh = true;
    });
    return fresh;
  }

  window.NewsCrosswordProfile = {
    schema: SCHEMA,
    key: KEY,
    get: read,
    set: write,
    update: update,
    record: record,
    unlock: unlock,
    subscribe: function (fn) { listeners.push(fn); return function () { listeners = listeners.filter(function (f) { return f !== fn; }); }; },
    exportJSON: function () { return JSON.stringify(read(), null, 2); },
    clear: function () { try { localStorage.removeItem(KEY); } catch (e) {} notify(empty()); }
  };
})();
