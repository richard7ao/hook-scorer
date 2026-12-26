# Where this comes from

This tool is Jake Schincariol's work, used under the MIT licence. Four things were changed in this copy: one in the scoring, three in what it
prints.

## His

- `hookscore.py` and `hooks.json` are `skills/virality/tools/hookscore.py` and `skills/virality/tools/hooks.json` from
  [Jakeschincariol/master-skills](https://github.com/Jakeschincariol/master-skills) at commit b5b43e4.
  `hooks.json` is his file, byte for byte. `hookscore.py` is his file with the four changes below.
- He built those two files from three of his other packs, as his note at the top of `hookscore.py` and the note inside `hooks.json` say:
  - [instagram-agent-skill](https://github.com/Jakeschincariol/instagram-agent-skill) at commit d03c56b: the five checks, the dealbreakers
    and the verdict formula (`skills/ig-reel/hookscore.py`). That pack's `skills/ig-reel/hooks.json` also has variants of two formulas here:
    its formula 4 is The Replacement with a $12 tool where this file has a $20 app, and its formula 1 has The Cost's example without the words
    "in a contract".
  - [youtube-agent-skill](https://github.com/Jakeschincariol/youtube-agent-skill) at commit a2feb21: the formula classifier and 21 of the
    26 formulas (`skills/yt-script/`), which he adapted in master-skills.
  - [linkedin-agent-skill](https://github.com/Jakeschincariol/linkedin-agent-skill) at commit add2c23: The Cost, The Time Anchor and
    The Walk-Away (`skills/li-post/hooks.json`), which he also adapted in master-skills.
- The Payoff formula, the PAYOFF line the tool prints, and the `on_screen`, `written` and `payoff_first` fields are his too, from master-skills.
  In `hooks.json` the `source` value "virality" is his name for that skill.
- His test of the five checks (AUC 0.83 and 0.56, quoted in the README and at the top of the script) used 74 hooks from YouTube Shorts, not
  Instagram Reels, and his own version of the scoring.

All four packs are MIT, copyright (c) 2026 Jake Schincariol. Their licence texts are in `licenses/`, unchanged.

## Changed in this copy

All four changes are in `hookscore.py`, and are offered on the same MIT terms. The five scores, the verdict and the exit status are his except
for the first.

1. **Scoring: a spoken "one".** His version never counts a spoken "one". This copy counts it in two cases, and both are guesses from the
   words beside it, not a check that a thing is being counted: when another word follows that is not on a short list and the word before is
   not on a second ("I have one follower", but not "one of", "one day", "no one", "the one"), and when "one" ends a clause after have, has,
   had, get, gets, got, is, are, was, were, just, only, still or with ("Mine gets one."). The lists are in `ONE_BEFORE_RE` and `ONE_END_RE`.
   It feeds two of the five checks, SPECIFICITY and FRONTLOAD, and can only raise a score. It is wrong on "I lost one after another."
   ("after" is not on the list: 48.6 WEAK in his version, 77.8 STRONG in this one) and it misses "I lost one." (43.8, where "I lost 1."
   scores 69.0). PAYOFF does not count a bare "one", though it reads "one grand" as money, as his does. His test figures were measured
   before this change.
2. **Printing: a note about capitals.** A capitalised word that only starts a later sentence can be counted as a name. The tool scores the
   line again with such words in lower case and prints that second score only when it is at least five points lower. A smaller drop prints
   nothing. The score itself is not changed.
3. **Printing: PAYOFF.** Two corrections, so PAYOFF's word number and its LEADS or LATE can differ from his version's.
   His took the word number and the status from the first figure in the line but the label from the money, so "Three months of work and I
   sold it all for $500 today." printed "LEADS money ($500) at word 1" with the money at word 11. The label now names what is at that word
   ("a number (Three) at word 1"), and money that comes later is reported with its own word number.
   His also counted the pieces of the line before the digit or currency sign, so an opening quote or bracket counted as a word of its own:
   a quoted price that is the eighth word printed "LATE ... at word 9. Move it into the first 8 words". The word number is now that of the
   whole word, split at spaces, that holds the money or figure. PAYOFF was never part of the score.
4. **Printing: a note about first words.** His list of weak openers is matched by the first letters of the line, so "Your" is read as "yo",
   "Some" as "so", "His" as "hi" and "Do your" as "do you", and the line loses 30 on FRONTLOAD. The tool now also prints the score with the
   list matched by whole words, when that is a different score. The score itself is not changed, because his test figures were measured
   with it.
