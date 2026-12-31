"""The player agent.

Three personas play the same puzzle. Each reads its own section in full and
only skims the rest, so what each one remembers is different. A persona never
sees an answer: it gets the clue, the word length and the letters already
filled in, and after each guess it only learns whether that guess was right.

Solving works the way a person does it: find the story the clue is talking
about, then take the word in that story that the clue left out.
"""
import math

from . import text

PERSONAS = [
    {"name": "sports_fan", "topic": "sports", "limit": 3},
    {"name": "entertainment_fan", "topic": "entertainment", "limit": 4},
    {"name": "current_affairs_fan", "topic": "current_affairs", "limit": 6},
]

FIELD_WEIGHT = (("title", 1.0), ("summary", 0.8), ("body", 0.6))

# the category word in front of a clue points the reader at a section
HINTS = {
    "cricket": "sports", "football": "sports", "sport": "sports", "tennis": "sports",
    "hockey": "sports", "olympics": "sports",
    "film": "entertainment", "music": "entertainment", "screen": "entertainment",
    "album": "entertainment", "celebrity": "entertainment",
    "politics": "current_affairs", "business": "current_affairs", "economy": "current_affairs",
    "world": "current_affairs", "tech": "current_affairs", "law": "current_affairs",
}


class Player:
    def __init__(self, corpus, persona, threshold=0.55):
        self.persona = persona
        self.threshold = threshold
        repeats = {}
        for item in corpus["items"]:
            for token in set(text.tokens(item.get("title") or "")):
                word = text.answer_form(token)
                if word:
                    repeats[word] = repeats.get(word, 0) + 1
        remembered = {w for w, n in repeats.items() if n >= 2}

        self.sentences = []
        self.words = []
        for item in corpus["items"]:
            own = item["topic"] == persona["topic"]
            fields = [("title", item.get("title") or "")]
            if own:
                fields += [("summary", item.get("summary") or ""), ("body", item.get("body") or "")]
            seen, by_length = {}, {}
            for field, content in fields:
                weight = dict(FIELD_WEIGHT)[field]
                for sentence in text.sentences(content):
                    tokens = [t.lower() for t in text.tokens(sentence)]
                    if not tokens:
                        continue
                    kept = []
                    raw = text.tokens(sentence)
                    for pos, token in enumerate(raw):
                        word = text.answer_form(token)
                        if not word:
                            continue
                        if not own and word not in remembered:
                            continue
                        proper = token[0].isupper() and pos > 0 and raw[pos - 1][0].islower()
                        kept.append((word, proper))
                        if weight > seen.get(word, 0):
                            seen[word] = weight
                    if kept:
                        self.sentences.append({"tokens": set(tokens), "words": kept,
                                               "weight": weight, "salience": seen,
                                               "topic": item["topic"]})

        total = max(1, len(self.sentences))
        df = {}
        for sentence in self.sentences:
            for token in sentence["tokens"]:
                df[token] = df.get(token, 0) + 1
        self.idf = {t: math.log(1 + total / (1 + n)) for t, n in df.items()}

    def _clue_tokens(self, clue):
        return [t.lower() for t in text.tokens(clue) if t.lower() not in text.STOPWORDS]

    def best_guess(self, slot, letters):
        clue = slot["clue"]
        prefix, _, body = clue.partition(":")
        wanted = HINTS.get(prefix.strip().lower()) if body else None
        clue_tokens = self._clue_tokens(body if wanted else clue)
        if not clue_tokens:
            return "", 0.0
        weight = sum(self.idf.get(t, 1.0) for t in clue_tokens) or 1.0
        scored = []
        for idx, sentence in enumerate(self.sentences):
            if wanted and sentence["topic"] != wanted:
                continue
            hit = sum(self.idf.get(t, 1.0) for t in clue_tokens if t in sentence["tokens"])
            if hit <= 0:
                continue
            scored.append((hit / weight, idx))
        scored.sort(reverse=True)
        clue_set = set(clue_tokens)
        best_word, best_score = "", 0.0
        for sentence_score, idx in scored[:12]:
            sentence = self.sentences[idx]
            seen = sentence["salience"]
            for word, proper in sentence["words"]:
                if len(word) != slot["length"]:
                    continue
                if word.lower() in clue_set:
                    continue
                if any(letters.get(cell, word[i]) != word[i] for i, cell in enumerate(slot["cells"])):
                    continue
                score = (0.55 * sentence_score + 0.25 * seen.get(word, 0.5) * sentence["weight"]
                         + 0.20 * (1.0 if proper else 0.0))
                if score > best_score:
                    best_word, best_score = word, score
        if best_score < self.threshold:
            return "", best_score
        return best_word, best_score

    def play(self, view, is_correct):
        letters = {}
        attempts = []
        solved = set()
        streak = 0
        remaining = list(view["slots"])
        while remaining:
            if streak >= self.persona["limit"]:
                break
            pick = None
            for slot in remaining:
                guess, score = self.best_guess(slot, letters)
                if pick is None or score > pick[2]:
                    pick = (slot, guess, score)
            slot, guess, _ = pick
            remaining.remove(slot)
            attempts.append({"word": slot["id"], "guess": guess})
            if guess and is_correct(slot["id"], guess):
                solved.add(slot["id"])
                streak = 0
                for i, cell in enumerate(slot["cells"]):
                    letters[cell] = guess[i]
            else:
                streak += 1
        return {
            "persona": self.persona["name"],
            "attempts": attempts,
            "gave_up": streak >= self.persona["limit"],
            "words_solved": len(solved),
        }
