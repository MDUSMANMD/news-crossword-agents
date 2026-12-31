/* The page: onboarding, the five-clue test, the puzzle, tracking, achievements.
 *
 * Everything that decides a level or unlocks an achievement is a rule and a
 * score written in this file. No model is involved here; the creator agent that
 * writes the puzzles lives in ../crossword/.
 */
const SIZE = 9;
const LEVELS = ["beginner", "mid", "expert"];
const LEVEL_LABEL = { beginner: "Beginner", mid: "Mid", expert: "Expert" };
const NEXT_LEVEL = { beginner: "mid", mid: "expert", expert: null };
const PREV_LEVEL = { beginner: null, mid: "beginner", expert: "mid" };
const Profile = window.NewsCrosswordProfile;

const state = {
  level: null,
  puzzle: null,
  words: [],
  byId: {},
  cellWords: {},
  cells: [],
  selected: null,
  direction: "across",
  ticker: null,
  finished: false,
  track: null,
  interests: new Set(),
  test: [],
  testIndex: 0,
  testScore: 0,
  testAnswers: [],
};

const $ = (sel) => document.querySelector(sel);

/* Feeds carry HTML entities; the page should not show them. */
const clean = (text) => {
  let out = String(text || "");
  for (let pass = 0; pass < 3; pass += 1) {
    const next = out
      .replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">")
      .replace(/&quot;/g, '"').replace(/&#0?39;/g, "'").replace(/&nbsp;/g, " ");
    if (next === out) break;
    out = next;
  }
  return out;
};
const key = (r, c) => r + "," + c;

/* ---------------------------------------------------------------- screens */

function show(id) {
  document.querySelectorAll(".screen").forEach((el) => { el.hidden = el.id !== id; });
  document.body.dataset.screen = id;
  const meter = document.querySelector(".meter");
  if (meter) meter.hidden = id === "screen-onboard" || id === "screen-test";
  const foot = document.querySelector(".foot");
  if (foot) foot.hidden = id === "screen-onboard" || id === "screen-test";
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function toast(message) {
  const el = $("#toast");
  el.textContent = message;
  el.classList.add("on");
  clearTimeout(el._t);
  el._t = setTimeout(() => el.classList.remove("on"), 3200);
}

/* ---------------------------------------------------------------- puzzle helpers */

function cellsFor(word) {
  const out = [];
  const dr = word.direction === "down" ? 1 : 0;
  const dc = word.direction === "across" ? 1 : 0;
  let r = word.row - 1, c = word.col - 1;
  while (r < SIZE && c < SIZE && state.puzzle.grid[r][c] !== "#") {
    out.push([r, c]);
    r += dr; c += dc;
  }
  return out;
}

function numberCells() {
  const grid = state.puzzle.grid;
  const numbers = {};
  let n = 0;
  for (let r = 0; r < SIZE; r++) {
    for (let c = 0; c < SIZE; c++) {
      if (grid[r][c] === "#") continue;
      const across = (c === 0 || grid[r][c - 1] === "#") && c + 1 < SIZE && grid[r][c + 1] !== "#";
      const down = (r === 0 || grid[r - 1][c] === "#") && r + 1 < SIZE && grid[r + 1][c] !== "#";
      if (across || down) numbers[key(r, c)] = String(++n);
    }
  }
  return numbers;
}

function prepareWords(puzzle) {
  state.puzzle = puzzle;
  state.words = puzzle.words.map((w) => Object.assign({}, w, { cells: cellsFor(w) }));
  state.byId = {};
  state.cellWords = {};
  state.words.forEach((w) => {
    state.byId[w.id] = w;
    w.cells.forEach(([r, c]) => {
      const k = key(r, c);
      (state.cellWords[k] = state.cellWords[k] || []).push(w.id);
    });
  });
  return state.words;
}

function answerLetter(r, c) {
  return state.puzzle.grid[r][c];
}

function buildGrid() {
  const grid = state.puzzle.grid;
  const numbers = numberCells();
  const el = $("#grid");
  el.innerHTML = "";
  state.cells = [];
  for (let r = 0; r < SIZE; r++) {
    for (let c = 0; c < SIZE; c++) {
      const cell = document.createElement("div");
      cell.className = "cell" + (grid[r][c] === "#" ? " block" : "");
      cell.dataset.r = r;
      cell.dataset.c = c;
      if (grid[r][c] !== "#") {
        if (numbers[key(r, c)]) {
          const num = document.createElement("span");
          num.className = "num";
          num.textContent = numbers[key(r, c)];
          cell.appendChild(num);
        }
        const input = document.createElement("input");
        input.type = "text";
        input.maxLength = 1;
        input.autocomplete = "off";
        input.autocapitalize = "characters";
        input.spellcheck = false;
        input.setAttribute("aria-label", "row " + (r + 1) + " column " + (c + 1));
        input.addEventListener("keydown", onKeyDown);
        input.addEventListener("input", onInput);
        input.addEventListener("focus", onFocus);
        cell.appendChild(input);
      }
      el.appendChild(cell);
      state.cells.push(cell);
    }
  }
  buildClues();
}

function cellAt(r, c) { return state.cells[r * SIZE + c]; }

function wordAt(r, c, dir) {
  const ids = state.cellWords[key(r, c)] || [];
  return ids.map((id) => state.byId[id]).find((w) => w && w.direction === dir) || null;
}

function buildClues() {
  const host = $("#clues");
  host.innerHTML = "";
  ["across", "down"].forEach((dir) => {
    const group = state.words.filter((w) => w.direction === dir).sort((a, b) => a.row - b.row || a.col - b.col);
    const title = document.createElement("h3");
    title.textContent = dir === "across" ? "Across" : "Down";
    host.appendChild(title);
    group.forEach((w) => {
      const item = document.createElement("div");
      item.className = "clue";
      item.dataset.id = w.id;
      item.setAttribute("role", "button");
      item.tabIndex = 0;
      const source = document.createElement("span");
      source.className = "clue-source";
      const label = document.createElement("span");
      label.className = "clue-source-label";
      label.textContent = "Story: ";
      const link = document.createElement("a");
      link.href = w.source.url;
      link.target = "_blank";
      link.rel = "noreferrer noopener";
      link.textContent = clean(w.source.title);
      source.appendChild(label);
      source.appendChild(link);
      item.innerHTML = '<span class="clue-num">' + w.id.replace(/[AD]$/, "") + '</span>'
        + '<span class="clue-body"><span class="clue-text">' + clean(w.clue) + '</span></span>';
      item.querySelector(".clue-body").appendChild(source);
      item.addEventListener("click", (event) => {
        if (event.target.closest(".clue-source")) return;
        selectWord(w, { scroll: true });
      });
      item.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") { event.preventDefault(); selectWord(w, { scroll: true }); }
      });
      const toggle = document.createElement("span");
      toggle.className = "clue-toggle";
      toggle.textContent = "story";
      toggle.title = "show the headline this clue came from";
      toggle.addEventListener("click", (event) => {
        event.stopPropagation();
        item.classList.toggle("show-source");
      });
      item.appendChild(toggle);
      host.appendChild(item);
    });
  });
}

function selectWord(word, opts) {
  opts = opts || {};
  if (!word) return;
  state.selected = word.id;
  state.direction = word.direction;
  if (state.track && !state.track.active_since[word.id]) {
    state.track.active_since[word.id] = Date.now();
  }
  document.querySelectorAll(".clue").forEach((el) => el.classList.toggle("active", el.dataset.id === word.id));
  document.querySelectorAll(".cell").forEach((cell) => cell.classList.remove("active", "inword"));
  word.cells.forEach(([r, c]) => {
    const cell = cellAt(r, c);
    if (cell) cell.classList.add("inword");
  });
  if (!opts.silent) {
    const filled = word.cells.filter(([r, c]) => cellAt(r, c).querySelector("input").value);
    const target = word.cells.find(([r, c]) => !cellAt(r, c).querySelector("input").value) || word.cells[word.cells.length - 1];
    const [r, c] = target;
    const cell = cellAt(r, c);
    if (cell) {
      cell.classList.add("active");
      const input = cell.querySelector("input");
      input.focus({ preventScroll: true });
    }
    if (opts.scroll) {
      const rect = $("#grid").getBoundingClientRect();
      if (rect.top < 0 || rect.bottom > window.innerHeight) {
        $("#grid").scrollIntoView({ behavior: "smooth", block: "center" });
      }
    }
    void filled;
  } else {
    word.cells.forEach(([r, c]) => { const cell = cellAt(r, c); if (cell) cell.classList.add("active"); });
  }
}

function focusCell(r, c) {
  const cell = cellAt(r, c);
  if (!cell) return;
  const input = cell.querySelector("input");
  if (input) input.focus({ preventScroll: true });
}

function moveWithinWord(delta) {
  const word = state.byId[state.selected];
  if (!word) return;
  const active = document.activeElement;
  const cell = active && active.closest ? active.closest(".cell") : null;
  const index = cell ? word.cells.findIndex(([r, c]) => cellAt(r, c) === cell) : 0;
  const next = word.cells[Math.max(0, Math.min(word.cells.length - 1, index + delta))];
  if (next) focusCell(next[0], next[1]);
}

function moveToCell(dr, dc) {
  const active = document.activeElement;
  const cell = active && active.closest ? active.closest(".cell") : null;
  if (!cell) return;
  const r = Number(cell.dataset.r) + dr;
  const c = Number(cell.dataset.c) + dc;
  if (r < 0 || c < 0 || r >= SIZE || c >= SIZE) return;
  if (state.puzzle.grid[r][c] === "#") return;
  const word = wordAt(r, c, state.direction) || wordAt(r, c, state.direction === "across" ? "down" : "across");
  if (word) selectWord(word, { silent: true });
  focusCell(r, c);
}

function onFocus(event) {
  const cell = event.target.closest(".cell");
  if (!cell) return;
  const r = Number(cell.dataset.r), c = Number(cell.dataset.c);
  let word = wordAt(r, c, state.direction) || wordAt(r, c, state.direction === "across" ? "down" : "across");
  if (!word) return;
  selectWord(word, { silent: true });
  cell.classList.add("active");
}

function onKeyDown(event) {
  const input = event.target;
  const cell = input.closest(".cell");
  if (!cell) return;
  const r = Number(cell.dataset.r), c = Number(cell.dataset.c);
  if (event.key === "ArrowRight") { event.preventDefault(); moveToCell(0, 1); }
  else if (event.key === "ArrowLeft") { event.preventDefault(); moveToCell(0, -1); }
  else if (event.key === "ArrowDown") { event.preventDefault(); moveToCell(1, 0); }
  else if (event.key === "ArrowUp") { event.preventDefault(); moveToCell(-1, 0); }
  else if (event.key === " ") {
    event.preventDefault();
    const other = wordAt(r, c, state.direction === "across" ? "down" : "across");
    if (other) { selectWord(other, { silent: true }); focusCell(r, c); }
  } else if (event.key === "Backspace") {
    if (!input.value) { event.preventDefault(); moveWithinWord(-1); }
  } else if (event.key === "Enter") {
    event.preventDefault();
    moveToCell(1, 0);
  } else if (/^[a-zA-Z]$/.test(event.key)) {
    event.preventDefault();
    input.value = event.key.toUpperCase();
    recordLetter(r, c, event.key.toUpperCase());
    afterLetter(r, c);
  }
}

function onInput(event) {
  const input = event.target;
  const cell = input.closest(".cell");
  if (!cell) return;
  const r = Number(cell.dataset.r), c = Number(cell.dataset.c);
  const letter = (input.value || "").slice(-1).toUpperCase();
  input.value = letter;
  if (letter) {
    recordLetter(r, c, letter);
    afterLetter(r, c);
  }
}

function recordLetter(r, c, letter) {
  if (!state.track) return;
  if (letter !== answerLetter(r, c)) {
    state.track.wrong += 1;
    cellAt(r, c).classList.add("bad");
    setTimeout(() => cellAt(r, c).classList.remove("bad"), 420);
  } else {
    cellAt(r, c).classList.remove("bad");
  }
  updateProgress();
}

function afterLetter(r, c) {
  checkWordSolved();
  const word = state.byId[state.selected];
  if (word) {
    const idx = word.cells.findIndex(([rr, cc]) => rr === r && cc === c);
    if (idx >= 0 && idx < word.cells.length - 1) {
      const next = word.cells[idx + 1];
      focusCell(next[0], next[1]);
    }
  }
  updateProgress();
  checkComplete();
}

function wordLetters(word) {
  return word.cells.map(([r, c]) => {
    const input = cellAt(r, c).querySelector("input");
    return (input.value || "").toUpperCase();
  });
}

function wordIsRight(word) {
  return wordLetters(word).join("") === word.answer;
}

function checkWordSolved() {
  state.words.forEach((w) => {
    const clue = document.querySelector('.clue[data-id="' + w.id + '"]');
    if (!clue) return;
    if (wordIsRight(w)) {
      clue.classList.add("solved");
      if (state.track && state.track.active_since[w.id]) {
        state.track.time_per_clue[w.id] = Date.now() - state.track.active_since[w.id];
        delete state.track.active_since[w.id];
      }
      if (state.track && !state.track.first_solve_ms) {
        state.track.first_solve_ms = Date.now() - state.track.started_ms;
        if (Profile.unlock("first-word", "First word in the grid")) toast("Achievement: first word");
      }
    } else {
      clue.classList.remove("solved");
    }
  });
}

function updateProgress() {
  const total = state.words.reduce((n, w) => n + w.cells.length, 0);
  const solved = state.words.filter(wordIsRight).reduce((n, w) => n + w.cells.length, 0);
  const bar = $("#progress");
  if (bar) bar.style.width = (total ? Math.round((solved / total) * 100) : 0) + "%";
}

function checkComplete() {
  if (state.finished) return;
  if (state.words.every(wordIsRight)) finishPuzzle();
}

/* ---------------------------------------------------------------- timer */

function startClock() {
  stopClock();
  state.ticker = setInterval(() => {
    const ms = state.track ? Date.now() - state.track.started_ms : 0;
    $("#clock").textContent = mmss(ms);
  }, 500);
  $("#clock").textContent = "00:00";
}

function stopClock() {
  if (state.ticker) clearInterval(state.ticker);
  state.ticker = null;
}

function mmss(ms) {
  const total = Math.floor(ms / 1000);
  const m = String(Math.floor(total / 60)).padStart(2, "0");
  const s = String(total % 60).padStart(2, "0");
  return m + ":" + s;
}

/* ---------------------------------------------------------------- puzzle lifecycle */

async function fetchJSON(url) {
  const res = await fetch(url, { cache: "no-store" });
  if (!res.ok) throw new Error(url + " " + res.status);
  return res.json();
}

async function startPlay(level) {
  state.level = level;
  state.finished = false;
  const puzzle = await fetchJSON("puzzles/" + level + ".json");
  prepareWords(puzzle);
  $("#date").textContent = new Date(puzzle.news_date + "T00:00:00").toLocaleDateString(undefined, {
    weekday: "long", day: "numeric", month: "long", year: "numeric",
  });
  $("#level-name").textContent = LEVEL_LABEL[level];
  $("#level-chip").hidden = false;
  $("#banner").textContent = "";
  $("#banner").classList.remove("on");
  buildGrid();
  renderSources();
  state.track = {
    started_at: new Date().toISOString(),
    started_ms: Date.now(),
    active_since: {},
    time_per_clue: {},
    wrong: 0,
    hints: 0,
    abandoned: [],
    checks: 0,
    first_solve_ms: null,
  };
  state.selected = state.words[0] ? state.words[0].id : null;
  show("screen-play");
  startClock();
  updateProgress();
  if (state.words[0]) selectWord(state.words[0], { silent: true });
}

function renderSources() {
  const host = $("#sources");
  host.innerHTML = "";
  state.words.forEach((w) => {
    const li = document.createElement("li");
    const a = document.createElement("a");
    a.href = w.source.url;
    a.target = "_blank";
    a.rel = "noreferrer noopener";
    a.textContent = w.answer + " — " + clean(w.source.title);
    li.appendChild(a);
    host.appendChild(li);
  });
}

function finishPuzzle() {
  state.finished = true;
  stopClock();
  const ms = Date.now() - state.track.started_ms;
  Object.keys(state.track.active_since).forEach((id) => {
    state.track.time_per_clue[id] = Date.now() - state.track.active_since[id];
    delete state.track.active_since[id];
  });
  const solved = state.words.filter(wordIsRight).length;
  const total = state.words.length;
  const entry = {
    puzzle_id: state.puzzle.puzzle_id,
    level: state.level,
    news_date: state.puzzle.news_date,
    started_at: state.track.started_at,
    finished_at: new Date().toISOString(),
    duration_ms: ms,
    solved: solved,
    total: total,
    completion: Number((solved / total).toFixed(3)),
    wrong_letters: state.track.wrong,
    hints_used: state.track.hints,
    checks_used: state.track.checks,
    clues_abandoned: state.track.abandoned.length,
    time_per_clue_ms: state.track.time_per_clue,
  };
  Profile.record(entry);
  Profile.unlock("grid-complete", "Filled a whole grid");
  if (state.track.hints === 0) Profile.unlock("no-hints", "Finished without a hint");
  if (state.track.wrong === 0) Profile.unlock("clean-letters", "Finished with no wrong letters");
  if (ms < 180000) Profile.unlock("quick-solve", "Finished under three minutes");

  $("#banner").textContent = "Grid complete in " + mmss(ms);
  $("#banner").classList.add("on");
  renderDone(entry);
}

function renderDone(entry) {
  const profile = Profile.get();
  $("#done-title").textContent = "You filled the grid.";
  const when = new Date(entry.news_date + "T00:00:00").toLocaleDateString(undefined, { day: "numeric", month: "long", year: "numeric" });
  $("#done-eyebrow").textContent = LEVEL_LABEL[state.level] + " puzzle, " + when;
  const stats = [
    ["Time", mmss(entry.duration_ms)],
    ["Words solved", entry.solved + " of " + entry.total],
    ["Wrong letters", String(entry.wrong_letters)],
    ["Hints used", String(entry.hints_used)],
    ["Clues abandoned", String(entry.clues_abandoned)],
    ["Puzzles on record", String(profile.totals.puzzles)],
  ];
  $("#done-stats").innerHTML = stats.map(([k, v]) =>
    '<div class="stat"><span class="stat-k">' + k + '</span><span class="stat-v">' + v + "</span></div>").join("");
  $("#done-achievements").innerHTML = profile.achievements.slice(-4).map((a) =>
    '<span class="badge">' + a.label + "</span>").join("");

  const next = NEXT_LEVEL[state.level];
  const up = next && entry.solved >= 7 && entry.hints_used <= 1;
  const down = PREV_LEVEL[state.level] && entry.solved <= 4 && entry.hints_used >= 2;
  const button = $("#next-level");
  if (up) {
    button.hidden = false;
    button.textContent = "Move up to " + LEVEL_LABEL[next];
    button.dataset.level = next;
    Profile.unlock("level-up", "Moved up a level");
    $("#done-note").textContent = "Seven or more of eight with at most one hint: the next puzzle is set a level higher.";
  } else if (down) {
    button.hidden = false;
    button.textContent = "Try " + LEVEL_LABEL[PREV_LEVEL[state.level]] + " instead";
    button.dataset.level = PREV_LEVEL[state.level];
    $("#done-note").textContent = "Four or fewer solved with hints used: the next puzzle is set a level lower.";
  } else {
    button.hidden = true;
    button.dataset.level = "";
    $("#done-note").textContent = "Inside the band: stay at " + LEVEL_LABEL[state.level] + ".";
  }
  show("screen-done");
}

/* ---------------------------------------------------------------- onboarding */

function renderInterests() {
  document.querySelectorAll(".interest").forEach((chip) => {
    chip.classList.toggle("on", state.interests.has(chip.dataset.topic));
  });
  $("#to-test").disabled = state.interests.size === 0;
  $("#interest-hint").textContent = state.interests.size
    ? "Saved. The clue writer leans on these sections."
    : "Pick at least one.";
}

function bindOnboarding() {
  document.querySelectorAll(".interest").forEach((chip) => {
    chip.addEventListener("click", () => {
      const topic = chip.dataset.topic;
      if (state.interests.has(topic)) state.interests.delete(topic);
      else state.interests.add(topic);
      renderInterests();
    });
  });
  $("#to-test").addEventListener("click", async () => {
    Profile.update((p) => {
      p.player.interests = Array.from(state.interests);
    });
    await startTest();
  });
}

async function startTest() {
  const data = await fetchJSON("test.json");
  state.test = data.questions;
  state.testIndex = 0;
  state.testScore = 0;
  state.testAnswers = [];
  show("screen-test");
  renderTest();
}

function renderTest() {
  const q = state.test[state.testIndex];
  if (!q) return;
  $("#test-count").textContent = (state.testIndex + 1) + " of " + state.test.length;
  $("#test-clue").textContent = q.clue;
  const host = $("#test-options");
  host.innerHTML = "";
  q.options.forEach((option) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "option";
    b.textContent = option;
    b.addEventListener("click", () => answerTest(option));
    host.appendChild(b);
  });
}

function answerTest(option) {
  const q = state.test[state.testIndex];
  const right = option === q.answer;
  if (right) state.testScore += 1;
  state.testAnswers.push({ clue: q.clue, answer: q.answer, picked: option, right: right });
  state.testIndex += 1;
  if (state.testIndex < state.test.length) {
    renderTest();
  } else {
    finishTest();
  }
}

function levelForScore(score) {
  if (score >= 4) return "expert";
  if (score >= 2) return "mid";
  return "beginner";
}

function finishTest() {
  const level = levelForScore(state.testScore);
  Profile.update((p) => {
    p.player.onboarded = true;
    p.player.level = level;
    p.player.level_set_at = new Date().toISOString();
    p.player.test = { score: state.testScore, of: state.test.length, answers: state.testAnswers };
  });
  Profile.unlock("test-passed", "Set a level with the five-clue test");
  toast("Test score " + state.testScore + "/5: " + LEVEL_LABEL[level]);
  startPlay(level);
}

/* ---------------------------------------------------------------- boot */

async function boot() {
  bindOnboarding();
  $("#check").addEventListener("click", () => {
    if (state.track) state.track.checks += 1;
    state.words.forEach((w) => {
      w.cells.forEach(([r, c]) => {
        const input = cellAt(r, c).querySelector("input");
        if (input.value && input.value.toUpperCase() !== answerLetter(r, c)) cellAt(r, c).classList.add("bad");
      });
    });
    setTimeout(() => document.querySelectorAll(".cell.bad").forEach((c) => c.classList.remove("bad")), 900);
  });
  $("#reveal").addEventListener("click", () => {
    const word = state.byId[state.selected];
    if (!word) return;
    state.track.hints += 1;
    state.track.abandoned.push(word.id);
    word.cells.forEach(([r, c], i) => {
      const input = cellAt(r, c).querySelector("input");
      input.value = word.answer[i];
    });
    checkWordSolved();
    updateProgress();
    checkComplete();
  });
  $("#clear").addEventListener("click", () => {
    state.words.forEach((w) => w.cells.forEach(([r, c]) => { cellAt(r, c).querySelector("input").value = ""; }));
    updateProgress();
  });
  $("#again").addEventListener("click", () => startPlay(state.level));
  $("#next-level").addEventListener("click", (event) => {
    const level = event.currentTarget.dataset.level;
    if (!level) return;
    Profile.update((p) => { p.player.level = level; p.player.level_set_at = new Date().toISOString(); });
    startPlay(level);
  });
  $("#export").addEventListener("click", () => {
    const blob = new Blob([Profile.exportJSON()], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "news-crossword-profile.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 2000);
  });

  const profile = Profile.get();
  if (profile.player.onboarded && profile.player.level) {
    startPlay(profile.player.level);
    return;
  }
  const introPuzzle = await fetchJSON("puzzles/beginner.json");
  prepareWords(introPuzzle);
  const words = state.words;
  window.startIntro(introPuzzle, words, () => {
    state.interests = new Set();
    renderInterests();
    show("screen-onboard");
  });
}

document.addEventListener("DOMContentLoaded", () => {
  boot().catch((err) => {
    console.error(err);
    const banner = $("#banner");
    if (banner) { banner.textContent = "Could not load the puzzle: " + err.message; banner.classList.add("on"); }
  });
});
