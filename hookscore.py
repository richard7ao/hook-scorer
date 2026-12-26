#!/usr/bin/env python3
"""hookscore.py - score a short-form hook before you spend a take on it, and name its formula.

This file is skills/virality/tools/hookscore.py from Jakeschincariol/master-skills@b5b43e4
(MIT, copyright (c) 2026 Jake Schincariol; the licences are in licenses/ beside this file),
with one change to the scoring and three to what it prints. They are listed under his own
origin note.

His origin note, as he wrote it in master-skills:
  - The five-property scoring panel (LENGTH, SPECIFICITY, STAKES, FRONTLOAD, ADDRESS, the
    dealbreakers and the verdict formula) is copied with its scoring unchanged from
    Jakeschincariol/instagram-agent-skill@d03c56b skills/ig-reel/hookscore.py, because that
    panel was measured against real short-form hooks (numbers below).
  - The formula classifier comes from Jakeschincariol/youtube-agent-skill@a2feb21
    skills/yt-script/hookscore.py, run against the fused hooks.json in this folder.
  - The PAYOFF line is new: Jake's house rule that a hook leads with money made, money saved
    or a number. It is reported beside the score and never folded into it, so the calibration
    below still describes the score.

Changed in this copy. The five scores, the verdict and the exit status are his except for (1):
  1. Scoring, 22 Dec 2026. His version never counts a spoken "one". This copy counts it in
     two cases, both guesses from the words beside it and not a check that a thing is being
     counted: another word follows that is not on a short list and the word before is not on
     a second ("one follower"; not "one of", "one day", "no one", "the one"), or "one" closes
     a clause after have, has, had, get, gets, got, is, are, was, were, just, only, still or
     with ("Mine gets one."). The lists are ONE_BEFORE_RE and ONE_END_RE below. It feeds
     SPECIFICITY and FRONTLOAD and can only raise a score. It is wrong on "I lost one after
     another." (48.6 WEAK in his version, 77.8 STRONG here) and misses "I lost one.". PAYOFF
     does not count a bare "one", though it reads "one grand" as money, as his does. The
     calibration figures below were measured by him before this change.
  2. Reporting, 22 Dec 2026. capital_note() scores the line again with every capitalised
     word of three letters or more that starts a later sentence put in lower case, and prints
     that score on stderr only when it is at least five points lower. A smaller drop prints
     nothing. The score is not changed.
  3. Reporting, 23 Dec 2026. PAYOFF's label, word number and status describe one match, and
     the word number is that of the whole word, split at spaces, that holds it (payoff() and
     word_number() below). His version could print "LEADS money ($500) at word 1" with the
     money at word 11, and "LATE ... at word 9" for a quoted price that is the eighth word.
     So PAYOFF's word number and status can differ from his. Money that comes after an
     earlier figure is reported too.
  4. Reporting, 23 Dec 2026. opener_note() prints on stderr the score a line would have with
     the list of weak openers matched by whole words, when that is a different score. His
     list is matched by the first letters of the line ("Your" as "yo", "Do your" as "do
     you"). The score is not changed.

What the score is: five local heuristics computed from the text alone. Strong hooks tend to
share them: a length you can say in about three seconds, a concrete marker, something at
stake, the payload at the front, and a viewer to aim it at.

What it is NOT: a view predictor. The panel was tested against 74 real short-form hooks,
transcribed from the first three seconds of the top eight and bottom eight performers on five
channels. Separating a real hook from a deliberately bad one it does well: AUC 0.83. Separating
a creator's hits from that same creator's misses it barely does at all: AUC 0.56, where 0.50 is
a coin flip. Use it to catch greetings, preambles, hooks with nothing concrete in them and hooks
that take five seconds to say. A low score is a reason to rewrite; a high score is not a promise.

Usage
  python3 hookscore.py hooks.txt                  # one hook per line, ranked
  python3 hookscore.py --hook "I lost $18,000 on one missing contract."
  python3 hookscore.py --hook "first" --hook "second"
  pbpaste | python3 hookscore.py -
  python3 hookscore.py hooks.txt --json
  python3 hookscore.py --list                     # the 26 formulas, payoff-first marked

Exit codes: 0 the best hook is STRONG, 1 no hook is STRONG yet, 2 bad input.
"""

import argparse
import json
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HOOKS_PATH = os.path.join(HERE, "hooks.json")

# ------------------------------------------------------------------ the scoring panel
# Copied from instagram-agent-skill. Non-ASCII literals are written as escapes; the
# character classes are identical.

# Counts "$18,000" as one token. The LENGTH band (5 to 12) was calibrated with this exact
# tokenizer, so it stays. speech.py estimates spoken seconds separately, numbers expanded.
WORD_RE = re.compile(r"[A-Za-z0-9$%'’-]+")
NUMBER_RE = re.compile(
    r"\$\s?\d[\d,]*(?:\.\d+)?"                       # money, whole
    r"|\b\d[\d,]*(?:\.\d+)?\s?"                      # a figure, with or
    r"(?:%|k\b|x\b|hrs?\b|hours?\b|mins?\b|minutes?\b"  # without a unit
    r"|days?\b|weeks?\b|months?\b|years?\b)?",
    re.IGNORECASE)
PROPER_RE = re.compile(r"(?<!^)\b[A-Z][a-z]{2,}\b")
# Capitals that only start a second sentence ("... your video. Give it these 4 jobs.") match
# PROPER_RE too. The panel was calibrated with them counted, so the score keeps them;
# capital_note() says on stderr when the score leans on one.
SENTENCE_CAP_RE = re.compile(r"(?<=[.!?:] )[A-Z][a-z]{2,}\b")
HASHTAG_RE = re.compile(r"(?:^|\s)#\w+")
EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF☀-➿]")

# Spoken hooks say their numbers out loud. "Zero dollars" and "twenty grand" are as concrete
# as "$0" and "$20,000". "one" and "first" are deliberately absent: they are filler far more
# often than they are a quantity.
SPOKEN_NUMBERS = {
    "zero", "two", "three", "four", "five", "six", "seven", "eight", "nine",
    "ten", "eleven", "twelve", "fifteen", "twenty", "thirty", "forty", "fifty",
    "sixty", "seventy", "eighty", "ninety", "hundred", "thousand", "million",
    "billion", "dozen", "half", "twice", "triple",
}
# Added 22 Dec 2026: the panel scored "I have one follower. I want a thousand." 10 points
# under the same line written "1 follower", though the two are the same words said aloud. So
# "one" is counted in two cases, and both are guesses from the words beside it, not a check
# that a thing is being counted:
#   - ONE_BEFORE_RE: another word follows that is not on the short list below, and the word
#     before is not on the other ("one follower"; not "one of", "one day", "no one", "the
#     one"). It is wrong on "I lost one after another.": "after" is not on the list.
#   - ONE_END_RE: "one" closes a clause after one of the listed words ("Mine gets one."). It
#     misses "I lost one.".
ONE_BEFORE_RE = re.compile(
    r"(?i)(?<!\bno )(?<!\bthe )(?<!\bthis )(?<!\bthat )(?<!\bwhich )(?<!\bevery )"
    r"(?<!\bany )(?<!\bsome )(?<!\beach )(?<!\bpart )(?<!\bday )(?<!\bvideo )\bone\b"
    r"\s+(?!(?:of|day|night|morning|evening|time|thing|way|more|another|who|that|which|is|was"
    r"|and|or|to|in|on|at|for|with|by|i|you|he|she|we|they|it)\b)[a-z]")
ONE_END_RE = re.compile(
    r"(?i)\b(?:have|has|had|got|gets|get|is|are|was|were|just|only|still|with)\s+one\b"
    r"(?=\s*(?:[.,!?;:]|$))")


def one_counts(text):
    """Word indexes (as words() numbers them) where "one" is a quantity."""
    flat = re.sub(r"(?<=\d),(?=\d)", "", text)
    spans = [m.span() for m in WORD_RE.finditer(flat)]
    hits = set()
    for rx in (ONE_BEFORE_RE, ONE_END_RE):
        for m in rx.finditer(flat):
            at = flat.lower().rfind("one", m.start(), m.end()) if rx is ONE_END_RE else m.start()
            for i, (a, b) in enumerate(spans):
                if a <= at < b and flat[a:b].lower().strip("'\u2019") == "one":
                    hits.add(i)
    return hits


MONEY_WORDS = {
    "dollars", "dollar", "bucks", "grand", "percent", "cents",
    "millionaire", "billionaire", "revenue", "profit", "salary", "rent",
}

# Words that put something on the line. A hook with none of these is a statement; a hook
# with one is a reason to keep watching.
STAKES = {
    "stop", "never", "wrong", "mistake", "mistakes", "lost", "lose", "losing",
    "cost", "costs", "broke", "broken", "failed", "failure", "fail", "nobody",
    "no", "not", "don't", "dont", "doesn't", "didn't", "can't", "won't",
    "quit", "quitting", "fired", "deleted", "delete", "killed", "kills", "kill",
    "replaced", "replaces", "cut", "beat", "free", "paid", "charged", "hired",
    "saved", "first",
    "banned", "illegal", "worst", "hate", "hated", "wasted", "waste", "scam",
    "lie", "lied", "lying", "truth", "secret", "hidden", "stole", "stolen",
    "before", "until", "instead", "but", "except", "unless", "problem",
    "risk", "danger", "warning", "regret", "wish", "should", "shouldn't",
    "still", "already", "only", "without", "versus", "vs", "actually",
}

# Openers that spend the first second saying nothing.
WEAK_OPENERS = [
    "so", "ok", "okay", "hey", "hi", "hello", "guys", "yo", "alright",
    "welcome", "today", "basically", "honestly", "look", "listen", "um",
    "just", "let", "lets", "let's", "i wanted", "i want", "one of",
    "have you", "did you", "do you", "are you", "in this", "in today",
    "the thing", "a lot", "there is", "there are", "this is", "it is",
    "as a", "when it", "if you've", "you know",
]

# Imperatives that earn the front position.
IMPERATIVES = {
    "stop", "steal", "copy", "delete", "try", "watch", "read", "save",
    "use", "build", "make", "write", "send", "take", "start", "quit",
    "never", "always", "don't", "dont", "do", "put", "run", "check",
}

DEALBREAKERS = [
    (re.compile(r"(?i)^\s*(?:stop scrolling|don'?t scroll)"),
     "Opens with \"stop scrolling\". Asking for attention proves you have not earned it."),
    (re.compile(r"(?i)\b(?:in (?:this|today'?s) (?:video|reel)|i'?m going to show you|i'?ll show you how)\b"),
     "Video preamble. Delete it and open on the payoff."),
    (re.compile(r"(?i)^\s*(?:hey |hi |what'?s up |welcome )"),
     "Greeting. Nobody came to the feed to be greeted."),
    (HASHTAG_RE,
     "Hashtag in the hook. Hashtags belong at the bottom of the caption, if anywhere."),
    (EMOJI_RE,
     "Emoji in the hook. On-screen text at hook size has room for words or for an emoji, not both."),
]


def clamp(n):
    return max(0.0, min(100.0, n))


def words(text):
    return WORD_RE.findall(re.sub(r"(?<=\d),(?=\d)", "", text))


def check_length(text):
    """A hook has to land before the thumb moves. Roughly two seconds."""
    w = words(text)
    n = len(w)
    secs = n / 2.75                      # ~165 words per minute, spoken
    chars = len(text.strip())
    if 5 <= n <= 12:
        score = 100.0
    elif n < 5:
        score = clamp(100 - (5 - n) * 20)
    else:
        score = clamp(100 - (n - 12) * 11)
    if chars > 60:                       # two lines of big on-screen text
        score -= 12
    return clamp(score), "%d words, %d chars, ~%.1fs spoken (want 5-12 words)" % (n, chars, secs)


def check_specificity(text):
    """One concrete thing beats three abstract ones."""
    nums = [n.strip() for n in NUMBER_RE.findall(text) if n.strip()]
    propers = set(PROPER_RE.findall(text))
    low = [w.lower().strip("'’") for w in words(text)]
    spoken = [w for w in low if w in SPOKEN_NUMBERS or w in MONEY_WORDS]
    spoken += ["one"] * len(one_counts(text))
    hits = len(nums) + len(propers) + len(spoken)
    score = 15.0 if hits == 0 else clamp(45 + hits * 30)
    found = ", ".join(nums[:2] + sorted(propers)[:2] + spoken[:2])
    return score, ("%d concrete marker(s)" % hits + (": %s" % found if found else
                   " - no number, no name, nothing checkable"))


def check_stakes(text):
    """Tension, cost, negation. Something the viewer might lose."""
    w = [x.lower().strip("'’") for x in words(text)]
    hits = [x for x in w if x in STAKES]
    markers = sorted(set(hits))
    if re.search(r"\$\s?\d", text):
        markers.append("a price")
    n = len(markers)
    score = {0: 20.0, 1: 70.0}.get(n, 100.0)
    detail = "%d tension marker(s)" % n + (": %s" % ", ".join(markers[:4]) if markers else
                                           " - nothing is at stake in this line")
    return clamp(score), detail


# The source matches a weak opener by the first letters of the line, so "Your", "You" and
# "Young" are read as "yo", "Some" and "Sold" as "so", "His" and "High" as "hi", "Do your" as
# "do you", and lose 30 here. Its test figures were measured that way, so the score keeps it;
# opener_note() prints, on stderr, the score with the list matched by whole words, when that
# is a different score. This switch is only ever set inside opener_note().
_WHOLE_WORD_OPENERS = False


def check_frontload(text):
    """The interesting word cannot be in position nine."""
    w = words(text)
    if not w:
        return 0.0, "empty"
    low = [x.lower().strip("'’") for x in w]
    opener = " ".join(low[:2])
    penalty = 0
    hit_opener = None
    for weak in WEAK_OPENERS:
        if opener.startswith(weak) or low[0] == weak:
            if _WHOLE_WORD_OPENERS and low[0] != weak and opener != weak:
                continue                 # only for opener_note(): "your" is not "yo"
            penalty, hit_opener = 30, weak
            break
    payload = None
    ones = one_counts(text)
    for i, token in enumerate(low):
        if (token in STAKES or token in SPOKEN_NUMBERS or token in MONEY_WORDS or i in ones
                or NUMBER_RE.match(w[i]) or (i and PROPER_RE.match(w[i]))):
            payload = i
            break
    if payload is None:
        base = 30.0
        where = "no payload word anywhere in the line"
    elif payload <= 3:
        base = 100.0
        where = "payload at word %d" % (payload + 1)
    elif payload <= 6:
        base = 70.0
        where = "payload at word %d, could move forward" % (payload + 1)
    else:
        base = 40.0
        where = "payload at word %d, too late" % (payload + 1)
    detail = where + ("; weak opener \"%s\"" % hit_opener if hit_opener else "")
    return clamp(base - penalty), detail


def check_address(text):
    """Aimed at one viewer, or floating in the air."""
    low = text.lower()
    w = [x.lower().strip("'’") for x in words(text)]
    if re.search(r"\b(you|your|you're|youre|yourself)\b", low):
        return 100.0, "speaks to the viewer"
    if w and w[0] in IMPERATIVES:
        return 90.0, "imperative opener (\"%s\")" % w[0]
    if re.search(r"\b(i|my|me|we|our)\b", low):
        return 70.0, "first person, no viewer named"
    return 35.0, "third person, nobody in the room"


CHECKS = ["LENGTH", "SPECIFICITY", "STAKES", "FRONTLOAD", "ADDRESS"]


def run(text):
    """The calibrated panel. Returns (results, overall, verdict, flags)."""
    results = {
        "LENGTH": check_length(text),
        "SPECIFICITY": check_specificity(text),
        "STAKES": check_stakes(text),
        "FRONTLOAD": check_frontload(text),
        "ADDRESS": check_address(text),
    }
    flags = [msg for pattern, msg in DEALBREAKERS if pattern.search(text)]
    scores = [results[c][0] for c in CHECKS]
    # The weakest property caps the hook: one bad property is enough for the thumb to keep
    # moving.
    overall = statistics.mean(scores) * 0.6 + min(scores) * 0.4 - len(flags) * 15
    overall = clamp(overall)
    verdict = "STRONG" if overall >= 70 and min(scores) >= 55 and not flags else (
        "OK" if overall >= 50 else "WEAK")
    return results, overall, verdict, flags


# ------------------------------------------------------------- formula classifier
# From youtube-agent-skill: count each formula's matching patterns, most hits wins. Ties go to
# the formula listed first in hooks.json.

_FORMULAS = None


def load_formulas(path=HOOKS_PATH):
    global _FORMULAS
    if _FORMULAS is None or path != HOOKS_PATH:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        compiled = []
        for f in data["hooks"]:
            compiled.append((f, [re.compile(p, re.IGNORECASE) for p in f["match"]]))
        if path != HOOKS_PATH:
            return compiled
        _FORMULAS = compiled
    return _FORMULAS


def classify(text):
    """Return (formula dict or None, number of patterns that matched)."""
    best, hits = None, 0
    for f, patterns in load_formulas():
        n = sum(1 for p in patterns if p.search(text))
        if n > hits:
            best, hits = f, n
    return best, hits


# ------------------------------------------------------------------- payoff rule
# Jake's rule: lead with a concrete payoff. Money beats a bare number; both beat nothing.

MONEY_RE = re.compile(
    r"[$£€]\s?\d[\d,.]*(?:\s?(?:k|m|b|bn)\b|\s(?:million|billion|thousand|grand)\b)?"
    r"|\b\d[\d,.]*\s?(?:k\s|m\s)?(?:dollars|bucks|grand|euros|pounds)\b"
    r"|\b(?:a|one|two|three|four|five|six|seven|eight|nine|ten|twenty|fifty|hundred)\s+"
    r"(?:grand|thousand dollars|million dollars|hundred dollars|bucks|dollars)\b",
    re.IGNORECASE)
FIGURE_RE = re.compile(
    r"\b\d[\d,.]*\s?(?:%|x\b|k\b|m\b)?"
    r"|\b(?:two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|"
    r"forty|fifty|sixty|ninety|hundred|thousand|million|billion|half|double|triple|twice)\b",
    re.IGNORECASE)
LEAD_WORDS = 8          # about three seconds at 165 wpm


def word_number(text, pos):
    """1-based number of the typed word (split at spaces) that holds text[pos]."""
    return len(text[:pos].split()) + (1 if pos == 0 or text[pos - 1].isspace() else 0)


def payoff(text):
    """Where the first concrete payoff sits. status is LEADS, LATE or MISSING.

    Changed in this copy, 23 Dec 2026 (reporting only):
      - kind, token, word and status all describe the same match, the first money or figure
        in the line. The source took the word and the status from the first figure but the
        label from the money, so "Three months of work and I sold it all for $500 today."
        printed "LEADS money ($500) at word 1". When money comes after an earlier figure it
        is reported as well (money_token, money_word).
      - word is the number of the whole typed word that holds the match (word_number()). The
        source counted the pieces before the digit or the currency sign, so an opening quote
        or bracket counted as a word of its own: a quoted price at word 8 printed "LATE ...
        at word 9". So word and status can differ from the source's.
    """
    money, figure = MONEY_RE.search(text), FIGURE_RE.search(text)
    if not (money or figure):
        return {"kind": None, "token": None, "word": None, "status": "MISSING"}
    first = money if not figure or (money and money.start() <= figure.start()) else figure
    word = word_number(text, first.start())
    out = {"kind": "money" if first is money else "number",
           "token": first.group(0).strip().rstrip(".,"),
           "word": word, "status": "LEADS" if word <= LEAD_WORDS else "LATE"}
    if money and first is not money:
        out["money_token"] = money.group(0).strip().rstrip(".,")
        out["money_word"] = word_number(text, money.start())
    return out


def payoff_line(p):
    if p["status"] == "MISSING":
        return "MISSING  no money and no number. Lead with what the viewer gets, or ask for the real figure"
    what = "money (%s)" % p["token"] if p["kind"] == "money" else "a number (%s)" % p["token"]
    later = "; the money (%s) is at word %d" % (p["money_token"], p["money_word"]) if p.get("money_token") else ""
    if p["status"] == "LEADS":
        return "LEADS    %s at word %d%s" % (what, p["word"], later)
    return "LATE     %s at word %d. Move it into the first %d words%s" % (what, p["word"], LEAD_WORDS, later)


# ---------------------------------------------------------------------- analysis

def analyse(text):
    results, overall, verdict, flags = run(text)
    formula, hits = classify(text)
    return {
        "hook": text.strip(),
        "checks": {k: {"score": round(v[0], 1), "detail": v[1]} for k, v in results.items()},
        "weakest": min(CHECKS, key=lambda c: results[c][0]),
        "flags": flags,
        "score": round(overall, 1),
        "verdict": verdict,
        "formula": ({"id": formula["id"], "name": formula["name"], "matched": hits,
                     "payoff_first": formula.get("payoff_first", False)}
                    if formula else {"id": None, "name": "Unclassified", "matched": 0,
                                     "payoff_first": False}),
        "payoff": payoff(text),
    }


def bar(score, width=24):
    filled = int(round(score / 100.0 * width))
    return "#" * filled + "." * (width - filled)


def render_one(a, out=sys.stdout):
    print("\nHOOK SCORE", file=out)
    print("=" * 62, file=out)
    print("  \"%s\"\n" % a["hook"], file=out)
    for name in CHECKS:
        c = a["checks"][name]
        print("  %-13s %s %5.1f" % (name, bar(c["score"]), c["score"]), file=out)
        print("  %-13s %s" % ("", c["detail"]), file=out)
    print("-" * 62, file=out)
    print("  %-13s %s %5.1f   %s" % ("HOOK SCORE", bar(a["score"]), a["score"], a["verdict"]), file=out)
    f = a["formula"]
    print("  %-13s %s" % ("FORMULA", f["name"] + ("  (%d pattern%s matched)" % (
        f["matched"], "" if f["matched"] == 1 else "s") if f["matched"] else
        "  (no formula matched; that is usually a summary, not a hook)")), file=out)
    print("  %-13s %s" % ("PAYOFF", payoff_line(a["payoff"])), file=out)
    for flag in a["flags"]:
        print("\n  DEALBREAKER  %s" % flag, file=out)
    if a["verdict"] != "STRONG":
        print("\n  Weakest property: %s. Fix that one and re-run." % a["weakest"], file=out)
    print("", file=out)


def render_table(rows, out=sys.stdout):
    print("\nHOOK RANKING\n" + "=" * 78, file=out)
    for i, r in enumerate(rows, 1):
        mark = "->" if i == 1 else "  "
        hook = r["hook"] if len(r["hook"]) <= 62 else r["hook"][:59] + "..."
        print("%s %5.1f %-7s %s" % (mark, r["score"], r["verdict"], hook), file=out)
        print("        %s · payoff %s · weakest %s (%.0f)" % (
            r["formula"]["name"], r["payoff"]["status"], r["weakest"],
            r["checks"][r["weakest"]]["score"]), file=out)
        for flag in r["flags"]:
            print("        dealbreaker: %s" % flag, file=out)
    print("\nShoot the top one. If the top one is under 50, none of these is the hook yet.\n",
          file=out)


def render_list(out=sys.stdout):
    print("\n26 HOOK FORMULAS  (P = payoff-first)\n" + "=" * 78, file=out)
    for f, _ in load_formulas():
        print("  %s %-22s %-28s %s" % ("P" if f.get("payoff_first") else " ", f["name"],
                                       f["on_screen"], f["source"]), file=out)
        print("     %s" % f["example"], file=out)
    print("", file=out)


def capital_note(row):
    """A stderr warning when a sentence-start capital was scored as a name, else None."""
    text = row["hook"]
    low = SENTENCE_CAP_RE.sub(lambda m: m.group(0).lower(), text)
    if low == text:
        return None
    plain = analyse(low)["score"]
    if row["score"] - plain < 5:
        return None
    return "note: %.1f without the sentence-start capital counted as a name: %s" % (plain, text)


def opener_note(row):
    """A stderr note when the line's start was read as a weak opener only by its first letters."""
    global _WHOLE_WORD_OPENERS
    m = re.search(r'weak opener "([^"]+)"', row["checks"]["FRONTLOAD"]["detail"])
    if not m:
        return None
    weak = m.group(1)
    low = [x.lower().strip("'\u2019") for x in words(row["hook"])]
    start = " ".join(low[:2]) if " " in weak else low[0]
    if start == weak or low[0] == weak:
        return None
    _WHOLE_WORD_OPENERS = True
    try:
        plain = analyse(row["hook"])["score"]
    finally:
        _WHOLE_WORD_OPENERS = False
    if plain == row["score"]:
        return None                      # another opener on the list still applies ("you know")
    return 'note: %.1f if "%s" is not read as the weak opener "%s": %s' % (
        plain, start, weak, row["hook"])


def main():
    ap = argparse.ArgumentParser(
        description="Score short-form hooks on five calibrated properties and name the formula.",
        epilog="Exit 0 when the best hook is STRONG, 1 when none is yet, 2 on bad input.")
    ap.add_argument("input", nargs="?", help="file with one hook per line, or - for stdin")
    ap.add_argument("--hook", action="append", default=[], help="a hook to score (repeatable)")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--list", action="store_true", help="print the formula library and exit")
    args = ap.parse_args()

    if args.list:
        if args.json:
            print(json.dumps([f for f, _ in load_formulas()], indent=1))
        else:
            render_list()
        return 0
    if args.hook:
        lines = [h for h in args.hook if h.strip()]
    elif args.input:
        if args.input != "-" and not os.path.exists(args.input):
            print("no such file: %s" % args.input, file=sys.stderr)
            return 2
        raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
        lines = [l.strip() for l in raw.splitlines() if l.strip() and not l.lstrip().startswith("#")]
    else:
        ap.print_help(sys.stderr)
        return 2
    if not lines:
        print("nothing to score", file=sys.stderr)
        return 2

    rows = [analyse(line) for line in lines]
    if args.json:
        print(json.dumps(rows if len(rows) > 1 else rows[0], indent=2, ensure_ascii=False))
    elif len(rows) == 1:
        render_one(rows[0])
    else:
        render_table(sorted(rows, key=lambda r: -r["score"]))
    for note in filter(None, list(map(capital_note, rows)) + list(map(opener_note, rows))):
        print(note, file=sys.stderr)
    return 0 if any(r["verdict"] == "STRONG" for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
