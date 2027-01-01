"""Small text helpers shared by the creator and the players."""
import re

WORD_RE = re.compile(r"[A-Za-z][A-Za-z'\u2019\-]*")
SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")

STOPWORDS = frozenset("""
a about above across after afterwards again against all almost alone along already also although always am among
an and another any anyone anything are around as at away back be became because become been before behind being
below beside besides between both but by can cannot could did do does doing done down during each either else
enough even ever every few for from further had has have having he her here hers herself him himself his how
however i if in indeed instead into is it its itself just least less like made make makes many may me might mine
more most much must my myself near need neither never new news next no nobody none nor not nothing now of off
often on once one only onto or other others otherwise ought our ours ourselves out over own per perhaps quite
rather really said same say says see seem seems several shall she should since so some somebody something
sometimes still such than that the their theirs them themselves then there these they thing things this those
though through thus to together too toward towards under until up upon us very via was way we well were what
whatever when where whether which while who whom whose why will with within without would yet you your yours
yourself yourselves year years day days week weeks month months time times today yesterday tomorrow also
according report reports reported added told says announced statement spoke speaking speaking according
""".split())

# Words that are too generic to make a fair crossword answer even though they
# are not function words.
GENERIC = frozenset("""
india indian world global national international state states country countries government govt official
officials minister ministers president prime chief leader leaders party parties police court courts judge
people person man woman men women child children city town village district region area zone sector group
company companies firm firms bank market markets business businesses industry sector report study survey
data number numbers case cases plan plans deal deals move moves step steps issue issues problem problems
question questions answer answers time times year years month months day days week weeks hour hours minute
minutes first second third fourth last next best worst top big small large little long short high low more
less most least many much huge major minor total full part parts half whole side sides end ends start starts
begin begins began said say says add adds added told tells tell show shows showed given gives give take takes
took make makes made get gets got go goes went come comes came know knows knew think thinks thought want wants
wanted look looks looked need needs needed use uses used find finds found put puts keep keeps kept let lets
call calls called work works worked try tries tried ask asks asked feel feels felt become becomes became leave
leaves left turn turns turned move moves moved play plays played run runs ran win wins won lose loses lost
beat beats beat hit hits hitting
""".split())

CATEGORY_HINT = {
    "sports": ["Cricket", "Football", "Sport", "Tennis", "Hockey", "Olympics"],
    "entertainment": ["Film", "Music", "Screen", "Album", "Celebrity"],
    "current_affairs": ["Politics", "Business", "Economy", "World", "Tech", "Law"],
    "other": ["News", "Report", "Today"],
}


def sentences(text):
    if not text:
        return []
    return [s.strip() for s in SENT_SPLIT.split(text) if s.strip()]


ENTITY_WORDS = frozenset({"amp", "nbsp", "quot", "lt", "gt", "rsquo", "lsquo", "ldquo",
                          "rdquo", "mdash", "ndash", "hellip", "apos"})


def tokens(text):
    """Words, without the leftovers of an HTML entity (a bare "amp" from "&amp;")."""
    return [t for t in WORD_RE.findall(text or "") if t.lower() not in ENTITY_WORDS]


def strip_wiki(text):
    """Turn wiki markup into plain text, keeping link labels."""
    text = re.sub(r"<ref[^>]*>.*?</ref>", " ", text, flags=re.S)
    text = re.sub(r"<ref[^>]*/>", " ", text)
    text = re.sub(r"\[\[([^\]|]+)\|([^\]]+)\]\]", r"\2", text)
    text = re.sub(r"\[\[([^\]]+)\]\]", r"\1", text)
    text = re.sub(r"\[(https?://\S+)\s+([^\]]+)\]", r"\2", text)
    text = re.sub(r"\[(https?://\S+)\]", " ", text)
    text = re.sub(r"'{2,}", "", text)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def answer_form(token):
    """Return the crossword answer for a token, or None if it is unusable."""
    if not token:
        return None
    t = token.replace("\u2019", "'").strip("'-")
    t = re.sub(r"'s$", "", t, flags=re.I)
    t = re.sub(r"'$", "", t)
    t = re.sub(r"[^A-Za-z]", "", t)
    if len(t) < 3 or len(t) > 9:
        return None
    up = t.upper()
    if up.lower() in STOPWORDS or up.lower() in GENERIC:
        return None
    if up in {"THE", "AND", "FOR", "WITH", "AMP", "NBSP", "QUOT", "LT", "GT"}:
        return None
    return up


def tidy_clue(text):
    """Make a stripped sentence read like a clue."""
    t = re.sub(r"\s+", " ", text or "").strip(" .;:,-")
    t = re.sub(r"^(and|but|while|as|after|before|when)\s+", "", t, flags=re.I)
    if not t:
        return ""
    return t[0].lower() + t[1:] if t[0].isupper() and not t.split()[0].isupper() else t
