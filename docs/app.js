const SIZE = 9;
const state = {
  puzzle: null,
  words: [],
  byId: {},
  cellWords: {},
  selected: null,
  direction: "across",
  started: 0,
  ticker: null,
  finished: false,
  revealed: false,
};

const $ = (sel) => document.querySelector(sel);

function key(r, c) { return r + "," + c; }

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
        input.inputMode = "text";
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
}

function cellAt(r, c) {
  return state.cells[r * SIZE + c];
}

function wordAt(r, c, dir) {
  const ids = state.cellWords[key(r, c)] || [];
  return ids.map((id) => state.byId[id]).find((w) => w && w.direction === dir) || null;
}

function selectWord(word, opts = {}) {
  if (!word) return;
  state.selected = word.id;
  state.direction = word.direction;
  document.querySelectorAll(".clue").forEach((el) => {
    el.classList.toggle("active", el.dataset.id === word.id);
  });
  document.querySelectorAll(".cell").forEach((cell) => cell.classList.remove("active", "inword"));
  word.cells.forEach(([r, c]) => {
    const cell = cellAt(r, c);
    if (cell) cell.classList.add("inword");
  });
  word.cells.forEach(([r, c]) => {
    const cell = cellAt(r, c);
    if (cell) cell.classList.add("active");
  });
  if (!opts.silent) {
    const target = word.cells.find(([r, c]) => !cellAt(r, c).querySelector("input").value) || word.cells[0];
    const input = cellAt(target[0], target[1]).querySelector("input");
    input.focus({ preventScroll: true });
    if (opts.scroll) {
      const rect = $("#grid").getBoundingClientRect();
      if (rect.top < 0 || rect.bottom > window.innerHeight) {
        $("#grid").scrollIntoView({ behavior: "smooth", block: "center" });
      }
    }
  }
}

function onFocus(event) {
  const cell = event.target.parentElement;
  const r = +cell.dataset.r, c = +cell.dataset.c;
  const current = state.byId[state.selected];
  if (current && current.cells.some(([rr, cc]) => rr === r && cc === c)) return;
  const word = wordAt(r, c, state.direction) || wordAt(r, c, state.direction === "across" ? "down" : "across");
  if (word) selectWord(word, { silent: true });
  startClock();
}

function move(dr, dc) {
  const input = document.activeElement;
  if (!input || input.tagName !== "INPUT") return;
  const cell = input.parentElement;
  let r = +cell.dataset.r + dr, c = +cell.dataset.c + dc;
  while (r >= 0 && r < SIZE && c >= 0 && c < SIZE) {
    const next = cellAt(r, c);
    const field = next && next.querySelector("input");
    if (field) { field.focus(); return; }
    r += dr; c += dc;
  }
}

function onKeyDown(event) {
  const input = event.target;
  const cell = input.parentElement;
  const r = +cell.dataset.r, c = +cell.dataset.c;
  if (event.key === "Backspace") {
    event.preventDefault();
    if (input.value) {
      input.value = "";
      input.classList.remove("letter-in");
    } else {
      const current = state.byId[state.selected];
      const index = current ? current.cells.findIndex(([rr, cc]) => rr === r && cc === c) : -1;
      if (index > 0) {
        const [pr, pc] = current.cells[index - 1];
        const prev = cellAt(pr, pc).querySelector("input");
        prev.value = "";
        prev.focus();
      }
    }
    updateClueStates();
    return;
  }
  if (event.key === "ArrowRight") { event.preventDefault(); move(0, 1); return; }
  if (event.key === "ArrowLeft") { event.preventDefault(); move(0, -1); return; }
  if (event.key === "ArrowDown") {
    event.preventDefault();
    const down = wordAt(r, c, "down");
    if (down && state.direction === "across" && !input.value) { selectWord(down); return; }
    move(1, 0); return;
  }
  if (event.key === "ArrowUp") {
    event.preventDefault();
    const across = wordAt(r, c, "across");
    if (across && state.direction === "down" && !input.value) { selectWord(across); return; }
    move(-1, 0); return;
  }
  if (event.key === "Tab") {
    event.preventDefault();
    const list = state.words;
    const i = list.findIndex((w) => w.id === state.selected);
    selectWord(list[(i + (event.shiftKey ? list.length - 1 : 1)) % list.length], { scroll: true });
    return;
  }
  if (event.key === " ") {
    event.preventDefault();
    const other = wordAt(r, c, state.direction === "across" ? "down" : "across");
    if (other) selectWord(other);
  }
}

function onInput(event) {
  const input = event.target;
  const value = (input.value || "").replace(/[^a-zA-Z]/g, "").slice(-1).toUpperCase();
  input.value = value;
  input.classList.remove("letter-in");
  if (value) {
    void input.offsetWidth;
    input.classList.add("letter-in");
    const cell = input.parentElement;
    const word = state.byId[state.selected];
    const index = word.cells.findIndex(([r, c]) => r === +cell.dataset.r && c === +cell.dataset.c);
    const next = word.cells.slice(index + 1).find(([r, c]) => !cellAt(r, c).querySelector("input").value);
    if (next) cellAt(next[0], next[1]).querySelector("input").focus();
  }
  startClock();
  updateClueStates();
  checkFinished();
}

function wordValue(word) {
  return word.cells.map(([r, c]) => cellAt(r, c).querySelector("input").value).join("");
}

function updateClueStates() {
  state.words.forEach((word) => {
    const el = document.querySelector('.clue[data-id="' + word.id + '"]');
    if (!el) return;
    el.classList.toggle("done", wordValue(word) === word.answer);
  });
}

function startClock() {
  if (state.started || state.finished) return;
  state.started = Date.now();
  state.ticker = setInterval(paintClock, 500);
  paintClock();
}

function paintClock() {
  const ms = state.started ? Date.now() - state.started : 0;
  const total = Math.floor(ms / 1000);
  const mm = String(Math.floor(total / 60)).padStart(2, "0");
  const ss = String(total % 60).padStart(2, "0");
  $("#clock").textContent = mm + ":" + ss;
}

function checkFinished() {
  if (state.finished) return;
  const complete = state.words.every((word) => wordValue(word) === word.answer);
  if (!complete) return;
  state.finished = true;
  clearInterval(state.ticker);
  paintClock();
  $("#grid").classList.add("solved");
  const banner = $("#banner");
  banner.textContent = (state.revealed ? "Completed" : "Solved") + " in " + $("#clock").textContent;
  banner.classList.add("show");
}

function checkAnswers() {
  let wrong = 0;
  state.words.forEach((word) => {
    word.cells.forEach(([r, c], i) => {
      const input = cellAt(r, c).querySelector("input");
      if (input.value && input.value !== word.answer[i]) {
        input.parentElement.classList.add("wrong");
        wrong += 1;
      }
    });
  });
  setTimeout(() => document.querySelectorAll(".cell.wrong").forEach((el) => el.classList.remove("wrong")), 1400);
  $("#banner").textContent = wrong ? wrong + " letter" + (wrong === 1 ? "" : "s") + " to fix" : "All filled letters are right";
  $("#banner").classList.add("show");
  setTimeout(() => { if (!state.finished) $("#banner").classList.remove("show"); }, 2200);
}

function revealWord() {
  const word = state.byId[state.selected];
  if (!word) return;
  state.revealed = true;
  word.cells.forEach(([r, c], i) => {
    const input = cellAt(r, c).querySelector("input");
    input.value = word.answer[i];
    input.classList.remove("letter-in");
    void input.offsetWidth;
    input.classList.add("letter-in");
  });
  updateClueStates();
  checkFinished();
}

function clearAll() {
  document.querySelectorAll(".cell input").forEach((input) => { input.value = ""; });
  state.finished = false;
  state.revealed = false;
  $("#grid").classList.remove("solved");
  $("#banner").classList.remove("show");
  updateClueStates();
}

function renderClues() {
  const across = state.words.filter((w) => w.direction === "across");
  const down = state.words.filter((w) => w.direction === "down");
  const list = (title, words) => {
    const section = document.createElement("section");
    const h = document.createElement("h2");
    h.textContent = title;
    section.appendChild(h);
    words.forEach((word) => {
      const el = document.createElement("div");
      el.className = "clue";
      el.dataset.id = word.id;
      const n = word.id.replace(/[AD]$/, "");
      el.innerHTML = '<span class="n">' + n + "</span><span>" + word.clue + "</span>";
      el.addEventListener("click", () => selectWord(word, { scroll: true }));
      section.appendChild(el);
    });
    return section;
  };
  const holder = $("#clues");
  holder.innerHTML = "";
  holder.appendChild(list("Across", across));
  holder.appendChild(list("Down", down));
}

function renderSources() {
  const seen = new Set();
  const items = [];
  state.words.forEach((word) => {
    const src = word.source;
    if (!src || !src.url || seen.has(src.url)) return;
    seen.add(src.url);
    items.push('<li><a href="' + src.url + '" target="_blank" rel="noopener">' + (src.title || src.url) + "</a></li>");
  });
  $("#sources").innerHTML = items.join("");
}

async function boot() {
  const response = await fetch("puzzle.json", { cache: "no-store" });
  state.puzzle = await response.json();
  state.words = state.puzzle.words.map((word) => Object.assign({}, word, { cells: cellsFor(word) }));
  state.byId = {};
  state.cellWords = {};
  state.words.forEach((word) => {
    state.byId[word.id] = word;
    word.cells.forEach(([r, c]) => {
      const k = key(r, c);
      state.cellWords[k] = state.cellWords[k] || [];
      state.cellWords[k].push(word.id);
    });
  });
  const date = new Date(state.puzzle.news_date + "T00:00:00");
  $("#date").textContent = date.toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long", year: "numeric" });
  buildGrid();
  renderClues();
  renderSources();
  selectWord(state.words[0], { silent: true });
  document.querySelectorAll(".cell").forEach((cell) => {
    cell.addEventListener("click", () => {
      const r = +cell.dataset.r, c = +cell.dataset.c;
      const current = state.byId[state.selected];
      const other = wordAt(r, c, state.direction === "across" ? "down" : "across");
      if (current && current.cells.some(([rr, cc]) => rr === r && cc === c) && other) {
        selectWord(other);
        return;
      }
      const word = wordAt(r, c, state.direction) || other;
      if (word) selectWord(word);
    });
  });
  if (typeof window.startIntro === "function") {
    window.startIntro(state.puzzle, state.words, () => {});
  }
  $("#check").addEventListener("click", checkAnswers);
  $("#reveal").addEventListener("click", revealWord);
  $("#clear").addEventListener("click", clearAll);
  document.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && document.activeElement.tagName === "INPUT") event.preventDefault();
  });
}

boot();
