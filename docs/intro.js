/* The opening scene: someone reading the paper, the day's headlines lifting
   off it and locking into the grid. Runs once, under six seconds, skippable. */
(function () {
  const SEEN_KEY = "news-crossword-intro-v2";
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function seen() {
    try { return localStorage.getItem(SEEN_KEY) === "1"; } catch (e) { return false; }
  }
  function markSeen() {
    try { localStorage.setItem(SEEN_KEY, "1"); } catch (e) {}
  }

  function makeChip(text) {
    const chip = document.createElement("div");
    chip.className = "chip";
    chip.textContent = text;
    return chip;
  }

  function centre(el, host) {
    const a = el.getBoundingClientRect();
    const b = host.getBoundingClientRect();
    return { x: a.left - b.left + a.width / 2, y: a.top - b.top + a.height / 2 };
  }

  function fillWord(grid, word, letterDelay) {
    return new Promise((resolve) => {
      word.cells.forEach(([r, c], i) => {
        const cell = grid.querySelector('[data-r="' + r + '"][data-c="' + c + '"]');
        if (!cell) return;
        const span = document.createElement("span");
        span.className = "drop";
        span.textContent = word.answer[i];
        span.style.animationDelay = (i * letterDelay) + "ms";
        cell.appendChild(span);
      });
      setTimeout(resolve, word.cells.length * letterDelay + 220);
    });
  }

  function buildMiniGrid(host, puzzle) {
    const grid = document.createElement("div");
    grid.className = "mini-grid";
    for (let r = 0; r < 9; r++) {
      for (let c = 0; c < 9; c++) {
        const cell = document.createElement("div");
        cell.className = "mini-cell" + (puzzle.grid[r][c] === "#" ? " block" : "");
        cell.dataset.r = r;
        cell.dataset.c = c;
        grid.appendChild(cell);
      }
    }
    host.appendChild(grid);
    return grid;
  }

  function run(puzzle, words, onDone) {
    const intro = document.createElement("div");
    intro.className = "intro";
    intro.innerHTML = [
      '<div class="intro-stage">',
      '  <div class="intro-figure">',
      '    <svg viewBox="92 82 232 232" role="img" aria-label="A person sitting on a chair reading a newspaper">',
      '      <g class="figure">',
      '        <path class="ink-line" d="M118 300 L118 236" />',
      '        <path class="ink-line" d="M118 236 L262 236" />',
      '        <path class="ink-line" d="M118 236 L108 168" />',
      '        <path class="ink-line" d="M262 236 L262 300" />',
      '        <path class="ink-line" d="M262 300 L292 300" />',
      '        <circle class="ink-fill" cx="150" cy="118" r="23" />',
      '        <path class="ink-line" d="M154 142 L170 224" />',
      '        <path class="ink-line" d="M170 224 L238 224" />',
      '        <path class="ink-line" d="M238 224 L238 300" />',
      '        <path class="ink-line" d="M238 300 L268 300" />',
      '        <path class="ink-line" d="M158 160 Q196 176 214 168" />',
      '      </g>',
      '      <g class="paper">',
      '        <path class="paper-page" d="M214 150 L286 132 L300 224 L228 244 Z" />',
      '        <path class="paper-page" d="M214 150 L146 164 L158 252 L228 244 Z" />',
      '        <path class="paper-fold" d="M214 150 L228 244" />',
      '        <rect class="paper-rule" x="168" y="182" width="34" height="5" rx="2" />',
      '        <rect class="paper-rule" x="170" y="196" width="26" height="4" rx="2" />',
      '        <rect class="paper-rule" x="172" y="210" width="30" height="4" rx="2" />',
      '        <rect class="paper-rule" x="236" y="168" width="36" height="6" rx="2" />',
      '        <rect class="paper-rule" x="238" y="184" width="30" height="4" rx="2" />',
      '        <rect class="paper-rule" x="240" y="198" width="34" height="4" rx="2" />',
      '        <rect class="paper-rule" x="242" y="212" width="24" height="4" rx="2" />',
      '      </g>',
      '    </svg>',
      '  </div>',
      '  <div class="intro-grid-pane"><div class="intro-grid-holder"></div>',
      '    <p class="intro-caption">Eight words from the day\'s news</p></div>',
      '</div>',
      '<button class="skip" type="button">Skip</button>',
    ].join("");
    document.body.appendChild(intro);
    document.body.classList.add("intro-open");

    const stage = intro.querySelector(".intro-stage");
    const holder = intro.querySelector(".intro-grid-holder");
    const figure = intro.querySelector(".intro-figure");
    const grid = buildMiniGrid(holder, puzzle);
    const chips = [];

    let finished = false;
    let deadline = null;
    function finish(instant) {
      if (finished) return;
      finished = true;
      clearTimeout(deadline);
      markSeen();
      document.body.classList.remove("intro-open");
      if (instant) {
        intro.remove();
        onDone();
        return;
      }
      intro.classList.add("leaving");
      setTimeout(() => { intro.remove(); onDone(); }, 420);
    }

    intro.querySelector(".skip").addEventListener("click", () => finish(false));

    if (reduce) {
      words.forEach((word) => fillWord(grid, word, 0));
      intro.classList.add("still");
      const button = document.createElement("button");
      button.className = "skip continue";
      button.type = "button";
      button.textContent = "Continue to the puzzle";
      button.addEventListener("click", () => finish(false));
      intro.appendChild(button);
      return;
    }

    // hard deadline: the scene never holds the puzzle hostage
    deadline = setTimeout(() => finish(false), 5600);
    const anims = [];
    anims.push(figure.animate(
      [{ opacity: 0, transform: "translateY(10px)" }, { opacity: 1, transform: "none" }],
      { duration: 520, easing: "ease-out", fill: "both" }).finished);

    const paper = intro.querySelector(".paper");
    paper.animate(
      [{ transform: "scale(0.86)", opacity: 0.4 }, { transform: "scale(1)", opacity: 1 }],
      { duration: 520, delay: 120, easing: "ease-out", fill: "both" });

    const paperPoint = centre(intro.querySelector(".paper-page"), stage);
    const startAt = { x: paperPoint.x - 40, y: paperPoint.y - 30 };

    words.forEach((word, index) => {
      const chip = makeChip(word.answer);
      chip.style.left = "0px";
      chip.style.top = "0px";
      stage.appendChild(chip);
      chips.push(chip);
      const targetCell = grid.querySelector('[data-r="' + word.cells[0][0] + '"][data-c="' + word.cells[0][1] + '"]');
      const target = centre(targetCell, stage);
      const delay = 780 + index * 95;
      const flight = chip.animate([
        { transform: "translate(" + startAt.x + "px," + startAt.y + "px) scale(0.9)", opacity: 0, offset: 0 },
        { opacity: 1, offset: 0.12 },
        { transform: "translate(" + (startAt.x + (target.x - startAt.x) * 0.5) + "px," +
          (startAt.y + (target.y - startAt.y) * 0.5 - 70) + "px) scale(0.95)", offset: 0.6 },
        { transform: "translate(" + target.x + "px," + target.y + "px) scale(0.42)", opacity: 1, offset: 1 },
      ], { duration: 820, delay: delay, easing: "cubic-bezier(.33,.05,.2,1)", fill: "forwards" });
      const land = flight.finished.then(() => {
        chip.classList.add("landed");
        return fillWord(grid, word, 45);
      });
      anims.push(land);
    });

    Promise.all(anims).then(() => {
      grid.classList.add("locked");
      setTimeout(() => finish(false), 780);
    });
  }

  window.startIntro = function (puzzle, words, onDone) {
    if (seen()) { onDone(); return; }
    run(puzzle, words, onDone);
  };
})();
