"""The creator agent.

It turns one day of news into a 9x9 crossword: eight connected words, each
clued from the story it came from. Its settings decide which words it likes and
how much of the source sentence it keeps in a clue, and after every round it
moves those settings using only the play results.
"""
import json
import math
import os
import random
import re

from . import grid, text

DEFAULT_STATE = {
    "round": 0,
    "seen_dates": [],
    "headline_weight": 0.25,
    "clue_keep": {"sports": 0.55, "entertainment": 0.55, "current_affairs": 0.55},
    "topic_quota": {"sports": 1, "entertainment": 1, "current_affairs": 1},
    "repeat_threshold": 2.0,
    "target_offset": 0.0,
    "history": [],
}

TOPICS = ["sports", "entertainment", "current_affairs"]

# The three levels the page offers. Same creator, three settings: how much of the
# story a clue keeps, how strongly it prefers headline words, and how often a name
# has to appear before a skimming reader is expected to keep it. These are rules
# and numbers, not a model.
DIFFICULTY = {
    "beginner": {"clue_keep": 0.95, "headline_weight": 0.6, "repeat_threshold": 2.0},
    "mid": {"clue_keep": 0.72, "headline_weight": 0.45, "repeat_threshold": 2.25},
    "expert": {"clue_keep": 0.62, "headline_weight": 0.3, "repeat_threshold": 2.5},
}

CRUFT = ("last updated", "published by", "photo by", "sign up", "read more", "subscribe",
         "advertisement", "all rights reserved", "follow us", "share this", "click here",
         "watch live", "download the app", "istlast", "updated:", "getty images", "reuters")
VERBS = {"is", "are", "was", "were", "has", "have", "had", "will", "said", "says", "told",
         "announced", "won", "beat", "beats", "led", "leads", "killed", "arrested", "held",
         "signed", "launched", "banned", "elected", "appointed", "reached", "scored", "filed",
         "opened", "closed", "joined", "left", "called", "urged", "warned", "agreed", "met",
         "seeks", "seek", "plans", "faces", "face", "returns", "wins", "loses", "died",
         "deploys", "halted", "gather", "gathers", "organised", "organized", "extends", "order"}


def usable_sentence(sentence):
    """Keep sentences that read like a news sentence, not page furniture."""
    low = sentence.lower()
    if any(bad in low for bad in CRUFT):
        return False
    tokens = text.tokens(sentence)
    if not (7 <= len(tokens) <= 45):
        return False
    long_words = sum(1 for t in tokens if len(t) >= 3)
    if long_words < 0.6 * len(tokens):
        return False
    if sum(1 for t in tokens if len(t) == 1) > 1:
        return False
    return any(t.lower() in VERBS for t in tokens)


def _clamp(value, low, high):
    return max(low, min(high, value))


def build_pool(corpus):
    """Every word the day's news offers, with where it was seen and how loudly."""
    pool = {}
    for item in corpus["items"]:
        if not (item.get("source") or {}).get("url", "").startswith("http"):
            continue
        for field, weight, salience in (("title", 3.0, 1.0), ("summary", 2.0, 0.6), ("body", 1.0, 0.3)):
            content = item.get(field) or ""
            if not content:
                continue
            for sentence in text.sentences(content):
                good = usable_sentence(sentence)
                toks = text.tokens(sentence)
                for pos, token in enumerate(toks):
                    word = text.answer_form(token)
                    if not word:
                        continue
                    prev = toks[pos - 1] if pos else ""
                    rec = pool.get(word)
                    if rec is None:
                        rec = {"word": word, "count": 0, "caps": 0, "proper": 0, "salience": 0.0, "topics": {},
                               "sentence": "", "sentences": [], "item_id": "", "topic": item["topic"]}
                        pool[word] = rec
                    rec["count"] += 1
                    if token[0].isupper():
                        rec["caps"] = rec.get("caps", 0) + 1
                    sentence_case = len(toks) > 1 and toks[1][:1].islower()
                    if token[0].isupper() and (prev[:1].islower() or (pos == 0 and sentence_case)):
                        rec["proper"] = rec.get("proper", 0) + 1
                    nxt = toks[pos + 1] if pos + 1 < len(toks) else ""
                    if token[0].isupper() and prev[:1].isupper() and nxt[:1].isupper():
                        rec["inner"] = rec.get("inner", 0) + 1
                    rec["topics"][item["topic"]] = rec["topics"].get(item["topic"], 0) + 1
                    subject = pos <= 1
                    if (good and all(c["text"] != sentence for c in rec["sentences"])
                            and len(rec["sentences"]) < 4 and len(toks) > 4):
                        rank = {"summary": 3, "body": 2, "title": 1}[field]
                        rec["sentences"].append({"text": sentence, "salience": salience,
                                                 "rank": rank, "subject": subject,
                                                 "pos": pos, "tokens": toks})
                        rec["sentences"].sort(key=lambda c: (-int(c["subject"]), -c["rank"], -c["salience"]))
                    if salience > rec["salience"]:
                        rec["salience"] = salience
                        rec["sentence"] = sentence
                        rec["item_id"] = item["id"]
                        rec["topic"] = item["topic"]
                        rec["source"] = item["source"]
    return pool


BLANK = "___"
ACRONYM = re.compile(r"^[A-Z0-9]{2,6}$")


SMALL_WORDS = {"a", "an", "the", "and", "or", "of", "in", "on", "for", "to", "with",
               "from", "at", "as", "but", "is", "are", "was", "were", "it", "its",
               "this", "that", "be", "by", "how", "what", "why", "when", "who", "will"}


def _is_title_case(tokens):
    """A headline capitalises its ordinary words too, so capital letters in it say
    nothing about which words are names."""
    words = [t for t in tokens if any(ch.isalpha() for ch in t)]
    if len(words) < 4:
        return False
    ordinary = [t for t in words if t.lower().strip(".,;:'\"()") not in SMALL_WORDS]
    if not ordinary:
        return False
    return sum(1 for t in ordinary if t[:1].isupper()) / len(ordinary) >= 0.8


def _proper_tokens(story):
    """Names, places and titles: a word a sentence capitalises mid-sentence, or one
    such a sentence capitalises in more than one place. Title-case sentences are
    skipped, because their capitals are the headline's, not the word's."""
    proper = set()
    seen = {}
    for sentence in text.sentences(story):
        toks = text.tokens(sentence)
        if _is_title_case(toks):
            continue
        lower = sum(1 for t in toks if t[:1].islower())
        for pos, token in enumerate(toks):
            if not token[:1].isupper():
                continue
            seen[token] = seen.get(token, 0) + 1
            if pos and (toks[pos - 1][:1].islower() or lower >= 2):
                proper.add(token)
    proper |= {t for t, n in seen.items() if n >= 2}
    return proper


def _sentence_case(phrase, proper):
    """Read the clue as a sentence, not as a headline: keep names and acronyms,
    drop the Title Case a headline puts on ordinary words."""
    out = []
    for pos, token in enumerate(phrase.split()):
        core = token.strip(".,;:!?\"'()")
        if pos == 0 or not core:
            out.append(token)
        elif ACRONYM.match(core) or core in proper or core.lower() in proper:
            out.append(token)
        elif core[:1].isupper():
            out.append(token[:1].lower() + token[1:])
        else:
            out.append(token)
    return " ".join(out)


SECTION_LABEL = {"sports": "Sport", "entertainment": "Entertainment",
                 "current_affairs": "Current affairs"}


def _pick_hint(word, rec, rng):
    """The label in front of a clue is the story's own section and nothing else."""
    label = SECTION_LABEL.get(rec.get("topic"), "")
    if not label:
        return ""
    if word.lower() in label.lower() or label.lower() in word.lower():
        return ""
    return label


def _clue_from_sentence(word, sentence, keep, strict=False):
    """The story sentence with the answer taken out and a blank left where it was.

    Returns (phrase, gap). keep 0.95 keeps the whole sentence, which is the
    easiest clue to match back to its story; a low keep cuts it down to the
    opening clause, which is harder to place.
    """
    tokens = text.tokens(sentence)
    hits = [i for i, token in enumerate(tokens) if text.answer_form(token) == word]
    if not hits:
        return "", None
    hit_set = set(hits)
    kept = [t for i, t in enumerate(tokens) if i not in hit_set]
    if len(kept) < 4:
        return "", None
    gap = len([i for i in range(hits[0]) if i not in hit_set])
    limit = max(4, int(round(keep * len(kept))))
    cut = kept[:limit]
    if limit < len(kept):
        for i in range(len(cut) - 1, max(3, len(cut) // 2), -1):
            if cut[i].endswith(",") or cut[i].lower() in {"and", "but", "as", "while", "after"}:
                cut = cut[:i]
                break
    while cut and cut[-1].lower() in {"and", "or", "but", "as", "of", "in", "on", "for", "to",
                                      "the", "a", "with", "from"}:
        cut.pop()
    if gap > len(cut):
        if strict:
            return "", None
        cut = kept[:]
    if len(cut) < 4:
        return "", None
    return " ".join(cut), gap


def _cut_clause(parts, gap):
    """One clause, not two jammed together: stop at the first comma, colon or
    semicolon after the blank."""
    if gap is None:
        return parts
    for i in range(gap + 1, len(parts)):
        if parts[i].endswith((",", ";", ":")) and len(parts[:i + 1]) >= 7:
            return parts[:i + 1]
    return parts


def _finish_clue(word, phrase, hint, proper, gap=None, enforce_length=True, lead_blank=False):
    """Put the blank in, read the clue as a sentence, and refuse it if it gives
    the answer away."""
    parts = phrase.split()
    if gap is not None and 0 <= gap <= len(parts):
        parts = parts[:gap] + [BLANK] + parts[gap:]
    elif lead_blank and parts:
        parts = [BLANK] + parts
        gap = 0
    parts = _cut_clause(parts, gap)
    phrase = " ".join(parts).strip(" ,;:-")
    phrase = re.sub(r"\s+([,.;:])", r"\1", phrase)
    phrase = _sentence_case(phrase, proper)
    if not phrase or not (phrase[0].isalnum() or phrase.startswith(BLANK)):
        return ""
    clue = f"{hint}: {phrase}" if hint else phrase
    stripped = "".join(ch for ch in clue.lower() if ch.isalpha())
    if word.lower() in stripped:
        return ""
    if enforce_length and len([p for p in clue.split() if p != BLANK]) < 4:
        return ""
    return clue


def _contains(word, sentence):
    return any(text.answer_form(token) == word for token in text.tokens(sentence))


def _subject_clue(word, cand):
    """Turn a sentence whose subject is the answer into a clue about it."""
    tokens = cand["tokens"]
    pos = cand["pos"]
    rest = tokens[pos + 1:]
    while rest and rest[0].lower() in {"is", "was", "has", "had", "will"}:
        rest = rest[1:]
    if len(rest) < 5:
        return ""
    phrase = " ".join(rest).strip(" ,;:-")
    if rest[0][:1].isupper() and rest[0].lower() not in text.STOPWORDS:
        pass
    else:
        phrase = rest[0].lower() + " " + " ".join(rest[1:]) if len(rest) > 1 else phrase
    stripped = "".join(ch for ch in phrase.lower() if ch.isalpha())
    if word.lower() in stripped:
        return ""
    return phrase


def make_clue(word, rec, keep, hint, rng):
    """A clue that points at the answer without ever containing it."""
    story = " ".join([rec.get("sentence", "")]
                     + [c["text"] for c in rec.get("sentences", [])[:4]]
                     + [(rec.get("source") or {}).get("title", "")])
    proper = _proper_tokens(story)
    for cand in rec.get("sentences", []):
        if cand["subject"] and _contains(word, cand["text"]):
            phrase = _subject_clue(word, cand)
            if phrase:
                clue = _finish_clue(word, phrase, hint, proper, enforce_length=False, lead_blank=True)
                if clue:
                    return clue
    sources = [cand["text"] for cand in rec.get("sentences", [])
               if _contains(word, cand["text"]) and _contains(word, " ".join(text.tokens(cand["text"])[1:]))]
    if rec.get("source", {}).get("title") and _contains(word, rec["source"]["title"]):
        sources.append(rec["source"]["title"])
    usable = [s for s in sources if len(text.tokens(s)) >= 5]
    for strict in (True, False):
        for sentence in usable:
            phrase, gap = _clue_from_sentence(word, sentence, keep, strict=strict)
            if not phrase:
                continue
            clue = _finish_clue(word, phrase, hint, proper, gap)
            if clue:
                return clue
    return ""


class Creator:
    def __init__(self, state_path="state/creator_state.json", difficulty=None):
        self.state_path = state_path
        self.state = json.loads(json.dumps(DEFAULT_STATE))
        if os.path.exists(state_path):
            with open(state_path, encoding="utf-8") as fh:
                self.state.update(json.load(fh))
        self.difficulty = difficulty
        if difficulty:
            if difficulty not in DIFFICULTY:
                raise ValueError(f"unknown difficulty {difficulty!r}")
            preset = DIFFICULTY[difficulty]
            self.state["headline_weight"] = preset["headline_weight"]
            self.state["repeat_threshold"] = preset["repeat_threshold"]
            self.state["clue_keep"] = {t: preset["clue_keep"] for t in TOPICS}

    def save(self):
        os.makedirs(os.path.dirname(self.state_path) or ".", exist_ok=True)
        with open(self.state_path, "w", encoding="utf-8") as fh:
            json.dump(self.state, fh, indent=1, sort_keys=True)

    def _prefer(self, slot, word, pool, slot_topic, repeats=None):
        rec = pool[word]
        if repeats and repeats.get(word, 0) >= self.state["repeat_threshold"]:
            score_bonus = 2.0
        else:
            score_bonus = 0.0
        rarity = 1.0 / (1.0 + math.log(1.0 + rec["count"]))
        score = self.state["headline_weight"] * rec["salience"] + (1 - self.state["headline_weight"]) * rarity
        if rec.get("proper", 0) >= 1:
            score += 0.2
        if any(c["subject"] for c in rec.get("sentences", [])):
            score += 0.15
        if rec.get("inner", 0) and rec.get("inner", 0) >= rec.get("proper", 1):
            score -= 0.35
        if slot_topic and rec["topic"] == slot_topic:
            score += 0.35
        return score + score_bonus

    def _choose_shape(self, pool, rng, subject_counts, by_length, shared_counts):
        """Pick the shape whose slot lengths have the most words everyone knows."""
        shapes = grid.shapes_by_lengths()
        best, best_score = None, -1
        for mix in shapes:
            total = [len(by_length.get(n, [])) for n in mix]
            if min(total) < 10:
                continue
            shared = [shared_counts.get(n, 0) for n in mix]
            subject = [subject_counts.get(n, 0) for n in mix]
            score = 6 * min(shared) + 2 * sum(shared) + 0.3 * min(subject) + 0.05 * sum(total)
            if score > best_score:
                best, best_score = mix, score
        if best is None:
            return None, None
        return best, rng.choice(shapes[best])

    def _reach(self, corpus_repeats, word, topic, persona_topic):
        """Whether a persona is expected to know this word at all.

        It reads its own section in full. Everywhere else it only remembers a
        name that turned up in several headlines, and how many that takes is a
        belief the loop adjusts from the play results.
        """
        if topic == persona_topic:
            return 1.0
        return 1.0 if corpus_repeats.get(word, 0) >= self.state["repeat_threshold"] else 0.0

    def _expected(self, corpus_repeats, words_out):
        out = {}
        for topic in TOPICS:
            out[topic] = sum(self._reach(corpus_repeats, w["answer"], w["topic"], topic)
                             for w in words_out)
        return out

    def _target(self):
        return 5.0 + self.state["target_offset"]

    def make_puzzle(self, day, corpus, puzzle_id, rng=None):
        """Build one puzzle, trying the strictest word filter first."""
        rng = rng or random.Random(f"{day}-{self.state['round']}")
        pool = build_pool(corpus)
        repeats = {}
        for item in corpus["items"]:
            for token in set(text.tokens(item.get("title") or "")):
                word = text.answer_form(token)
                if word:
                    repeats[word] = repeats.get(word, 0) + 1
        titled = set()
        for item in corpus["items"]:
            for token in text.tokens(item.get("title") or ""):
                word = text.answer_form(token)
                if word:
                    titled.add(word)
        quota = dict(self.state["topic_quota"])
        last_error, best_puzzle, best_gap = "", None, 1e9
        for cap_ratio in (0.5, 0.35, 0.0):
            by_length, subject_counts = self._pool_index(pool, titled, cap_ratio)
            for _ in range(30):
                puzzle, gap, error = self._attempt(day, puzzle_id, pool, by_length,
                                                   subject_counts, quota, repeats, rng)
                if puzzle is None:
                    last_error = error
                    continue
                if gap < best_gap:
                    best_puzzle, best_gap = puzzle, gap
                low = self._target()
                if all(low <= v <= low + 1.0 for v in puzzle["expected"].values()):
                    return puzzle
            if best_puzzle is not None:
                return best_puzzle
        if best_puzzle is not None:
            return best_puzzle
        raise RuntimeError(f"creator gave up on {day}: {last_error}")

    @staticmethod
    def _has_clue(word, rec):
        for cand in rec.get("sentences", []):
            if len(cand["tokens"]) >= 5 and _contains(word, cand["text"]):
                return True
        title = (rec.get("source") or {}).get("title") or ""
        return bool(title) and _contains(word, title)

    def _pool_index(self, pool, titled, cap_ratio):
        by_length, subject_counts = {}, {}
        for word, rec in pool.items():
            if not self._has_clue(word, rec):
                continue
            if cap_ratio:
                if rec.get("proper", 0) < 1 and word not in titled:
                    continue
                if rec.get("caps", 0) < cap_ratio * rec["count"]:
                    continue
            by_length.setdefault(len(word), []).append(word)
            if any(c["subject"] for c in rec.get("sentences", [])):
                subject_counts[len(word)] = subject_counts.get(len(word), 0) + 1
        return by_length, subject_counts

    def _attempt(self, day, puzzle_id, pool, by_length, subject_counts, quota, repeats, rng):
        shared_counts = {}
        for word, rec in pool.items():
            if (repeats.get(word, 0) >= self.state["repeat_threshold"]
                    and rec.get("proper", 0) >= 1):
                shared_counts[len(word)] = shared_counts.get(len(word), 0) + 1
        mix, pattern = self._choose_shape(pool, rng, subject_counts, by_length, shared_counts)
        if not pattern:
            return None, 1e9, "not enough words for any shape"
        slots = grid.slots_for(pattern)
        slot_topics = {}
        remaining = dict(quota)
        for slot in sorted(slots, key=lambda s: -s["length"]):
            topic = max(remaining, key=lambda t: remaining[t]) if sum(remaining.values()) else None
            slot_topics[slot["id"]] = topic
            if topic:
                remaining[topic] -= 1
        pools = {}
        for slot in slots:
            topic = slot_topics.get(slot["id"])
            words = [w for w in by_length.get(slot["length"], [])
                     if not topic or pool[w]["topic"] == topic
                     or repeats.get(w, 0) >= self.state["repeat_threshold"]]
            if len(words) < 12:
                words = [w for w in by_length.get(slot["length"], []) if pool[w]["salience"] >= 1.0]
            if len(words) < 12:
                words = list(by_length.get(slot["length"], []))
            pools[slot["length"]] = sorted(set(pools.get(slot["length"], [])) | set(words),
                                           key=lambda w: -self._prefer(slot, w, pool, topic, repeats))
        assign = grid.fill(slots, pools,
                           lambda s, w: self._prefer(s, w, pool, slot_topics.get(s["id"]), repeats), rng)
        if not assign:
            return None, 1e9, "could not fit words into the shape"
        words_out = []
        for slot in slots:
            answer = assign[slot["id"]]
            rec = pool[answer]
            keep = self.state["clue_keep"].get(rec["topic"], 0.55)
            hint = SECTION_LABEL.get(rec["topic"], "")
            clue = make_clue(answer, rec, keep, hint, rng)
            if not clue:
                return None, 1e9, "could not write a clean clue"
            words_out.append({
                "id": slot["id"],
                "direction": slot["direction"],
                "row": slot["row"],
                "col": slot["col"],
                "answer": answer,
                "clue": clue,
                "topic": rec["topic"] if rec["topic"] in TOPICS else "other",
                "source": {
                    "title": rec["source"]["title"],
                    "url": rec["source"]["url"],
                    "published_date": day,
                },
            })
        board = grid.render(pattern, assign, slots)
        expected = self._expected(repeats, words_out)
        puzzle = {"puzzle_id": puzzle_id, "news_date": day, "grid": board,
                  "words": words_out, "plays": [],
                  "expected": {k: round(v, 2) for k, v in expected.items()}}
        gap = sum(abs(v - 5.5) for v in expected.values())
        return puzzle, gap, ""

    def observe(self, puzzle, plays, corpus):
        """Work out what to change from how the personas played."""
        pool = build_pool(corpus)
        by_id = {w["id"]: w for w in puzzle["words"]}
        notes = []
        deltas = {"headline_weight": 0.0, "clue_keep": {}, "topic_quota": {}}
        for play in plays:
            persona = play["persona"]
            topic = persona.replace("_fan", "")
            solved = play["words_solved"]
            solved_ids = {a["word"] for a in play["attempts"]
                          if a["guess"] and a["guess"] == by_id[a["word"]]["answer"]}
            missed = [w for w in puzzle["words"] if w["id"] not in solved_ids]
            body_only = sum(1 for w in missed if pool.get(w["answer"], {}).get("salience", 1.0) <= 0.3)
            off_topic = sum(1 for w in missed if w["topic"] != topic)
            if solved < 5:
                step = 1 if solved <= 3 else 0.5
                deltas["headline_weight"] += 0.04 * step
                deltas["clue_keep"][topic] = deltas["clue_keep"].get(topic, 0) + 0.07 * step
                deltas["topic_quota"][topic] = deltas["topic_quota"].get(topic, 0)
                notes.append(f"{persona} solved {solved}/8; eased its section "
                             f"({body_only} of {len(missed)} misses were body-only words, "
                             f"{off_topic} were outside its topic)")
            elif solved > 6:
                deltas["headline_weight"] -= 0.02
                deltas["clue_keep"][topic] = deltas["clue_keep"].get(topic, 0) - 0.04
                deltas["topic_quota"][topic] = deltas["topic_quota"].get(topic, 0)
                notes.append(f"{persona} solved {solved}/8; tightened its section")
            else:
                notes.append(f"{persona} solved {solved}/8, inside the target band; left its section alone")
        st = self.state
        predicted = puzzle.get("expected") or {}
        errors = []
        for play in plays:
            topic = play["persona"].replace("_fan", "")
            if topic in predicted:
                errors.append(play["words_solved"] - predicted[topic])
        if errors:
            mean_error = sum(errors) / len(errors)
            mean_solved = sum(play["words_solved"] for play in plays) / len(plays)
            if mean_solved < 5.0:
                st["target_offset"] = round(_clamp(st["target_offset"] + 0.5, 0.0, 3.0), 2)
                notes.append(f"personas averaged {mean_solved:.1f}; aiming the next puzzle "
                             f"{st['target_offset']:+.1f} words higher")
            elif mean_solved > 6.0:
                st["target_offset"] = round(_clamp(st["target_offset"] - 0.5, 0.0, 3.0), 2)
                notes.append(f"personas averaged {mean_solved:.1f}; aiming the next puzzle "
                             f"{st['target_offset']:+.1f} words lower")
            if mean_error <= -1.0:
                st["repeat_threshold"] = round(_clamp(st["repeat_threshold"] + 0.25, 2.0, 3.0), 2)
                notes.append(f"personas solved {abs(mean_error):.1f} fewer than predicted; raised how often "
                             f"a name has to appear in headlines before a skimming reader keeps it, to {st['repeat_threshold']}")
            elif mean_error >= 1.0:
                st["repeat_threshold"] = round(_clamp(st["repeat_threshold"] - 0.25, 2.0, 3.0), 2)
                notes.append(f"personas solved {mean_error:.1f} more than predicted; lowered how often "
                             f"a name has to appear in headlines before a skimming reader keeps it, to {st['repeat_threshold']}")
        st["headline_weight"] = round(_clamp(st["headline_weight"] + deltas["headline_weight"], 0.25, 0.9), 3)
        for topic, delta in deltas["clue_keep"].items():
            st["clue_keep"][topic] = round(_clamp(st["clue_keep"].get(topic, 0.55) + delta, 0.45, 0.95), 3)
        for topic, delta in deltas["topic_quota"].items():
            st["topic_quota"][topic] = int(_clamp(st["topic_quota"].get(topic, 2) + delta, 1, 4))
        total = sum(st["topic_quota"].values())
        while total > 8:
            biggest = max(st["topic_quota"], key=lambda t: st["topic_quota"][t])
            if st["topic_quota"][biggest] <= 1:
                break
            st["topic_quota"][biggest] -= 1
            total -= 1
        while total < 8:
            smallest = min(st["topic_quota"], key=lambda t: st["topic_quota"][t])
            st["topic_quota"][smallest] += 1
            total += 1
        return notes
