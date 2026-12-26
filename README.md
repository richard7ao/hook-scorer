# Hook scorer

Five checks on the first line of a short video, from its words alone. It tells you why a line is weak before you film it.

## Run it

```
python3 hookscore.py --hook "I got into Snap's London office. Free food and ghost cookies."
python3 hookscore.py lines.txt        # one line each, ranked
python3 hookscore.py --list           # the 26 formulas it can name
```

Python 3 and nothing else. `hooks.json` has to sit beside the script. The command ends with status 0 when a line scored STRONG and 1 when none
did: 1 is a verdict, not a failed install. Status 2 means it had nothing to score (no line, or no such file).

## The five checks

Each is scored 0 to 100.

| Check | What it looks for | How it scores |
|---|---|---|
| LENGTH | 5 to 12 words and no more than 60 characters | 100, less 11 for each word over 12, 20 for each word under 5, and 12 for going over 60 characters |
| SPECIFICITY | Something a viewer could check: a number, a name, a money word | None 15, one 75, two or more 100 |
| STAKES | Tension: a word from its list ("but", "never", "free", "lost" and so on) or a dollar price | None 20, one 70, two or more 100 |
| FRONTLOAD | How early the first number, money word or stakes word comes | In the first 4 words 100, words 5 to 7 score 70, later 40, none 30. Less 30 for a weak opener |
| ADDRESS | Who the line is aimed at | "You" or "your" 100, a command from its list as the first word 90, "I", "my" or "we" 70, nobody 35 |

The score is the average of the five, pulled down by the weakest one: `0.6 x average + 0.4 x lowest`, less 15 for each dealbreaker (a greeting,
"in this video", and the like). STRONG is 70 or more with no check under 55 and no dealbreaker. OK is 50 or more. Under 50 is WEAK.

## Two lines, scored

The same visit, written twice. These are the tool's own figures.

| | "I got into Snap's London office. Free food and ghost cookies." | "Free food three times at Snapchat's London office, but you need an invite." |
|---|---|---|
| LENGTH | 88.0 (11 words, but 61 characters: 12 off) | 77.0 (13 words: 11 off. 74 characters: 12 off. Its lowest check) |
| SPECIFICITY | 100.0 | 100.0 |
| STAKES | 70.0 (one marker: free) | 100.0 (two: but, free) |
| FRONTLOAD | 70.0 (its first stakes word, "Free", is word 7) | 100.0 ("Free" is word 1) |
| ADDRESS | 70.0 (first person, no viewer) | 100.0 (speaks to the viewer) |
| Score | 75.8 STRONG | 88.0 STRONG |

Three checks each went from 70 to 100, and they count the same: STAKES gained a "but", FRONTLOAD finds "Free" at word 1 where it was at
word 7, and ADDRESS has a "you". LENGTH went the other way. Both lines are over 60 characters, and the second is also a word over 12.

In the first line the tool counts "Free" as a name, because it starts the second sentence. Without it the line still has two (London, Snap) and the
same 100, so the score doesn't move here; in other lines it can (see below).

Under the score the tool prints two more lines. FORMULA names which of its 26 shapes the line fits; it is a pattern match on the words, so it
can misname a line, and neither line above fits one. PAYOFF names the first money or figure in the line and which word it is, splitting the
line at its spaces: LEADS when it is within the first eight words, LATE after that. It is missing in the first line and "a number (three) at
word 3" in the second. When money comes later than a first figure, it says where the money is as well. Neither FORMULA nor PAYOFF is part of
the score.

## What it is not

- **Not a view predictor.** Its author tested the five checks on 74 real hooks: the first three seconds of YouTube Shorts from five channels, not
  Instagram Reels, and on his own version, before the one change this copy makes to the scoring (see `NOTICE.md`). They tell a real hook from a
  deliberately bad one well (AUC 0.83). They barely tell one creator's hits from the same creator's misses (AUC 0.56; 0.50 is a coin flip). Of
  the five checks only SPECIFICITY separated hits from misses by much; STAKES and ADDRESS had the same median in both groups. A low score is a
  reason to rewrite. A high score is not a promise.
- **It reads words only.** A plain line over a strong first picture can score low and still work. It can't see the picture.
- **It rewards numbers.** A line with a figure in it will usually outscore one without, and any figure counts, a year included. Only use a
  figure that is true.
- **The examples in `hooks.json` are illustrations.** Each formula carries an example line its author wrote to show the shape ("97% of people
  who start a channel quit before video 30."). They are not anyone's results and not facts to quote.

## Where it misleads

Every check is a pattern on the words, and patterns misfire. These are the ones found so far. Each example is the tool's own output.

- **Capitals.** Any capitalised word of three letters or more, after the first word, counts as a name. So a line typed in Title Case is full
  of names ("Five Ways To Grow Your Channel" has five markers; in sentence case it has one), and so is a word that only starts a second
  sentence. For that second case the tool scores the line again with such words in lower case, and prints the second score only when it is at
  least five points lower. A smaller drop prints nothing. When it does print one, check whether the word really is a name before you take
  the lower score.
- **First words.** Its list of weak openers ("yo", "so", "hi", "do you") is matched by the first letters of the line, so "You" and "Your" are
  read as "yo", "Some" as "so", "His" as "hi" and "Do your" as "do you", and the line loses 30 on FRONTLOAD. The author's test figures were
  measured that way, so the score is left as it is. The tool also prints the score with the list matched by whole words, when that is a
  different score.
- **"One".** The author's version never counts a spoken "one". This copy counts it in two cases, and both are guesses from the words beside
  it, not a check that a thing is being counted. The first: another word follows that is not on a short list (of, day, time, thing, way, more,
  another and some two dozen others), and the word before is not on a second (no, the, this, that, which, every, any, some, each, part, day,
  video). The second: "one" ends a clause after have, has, had, get, gets, got, is, are, was, were, just, only, still or with. Both lists are
  in `hookscore.py`. So "I have one follower. I want a thousand." scores 54.8, as it does written "1 follower" (his version gives 44.6). But
  "I lost one after another." is counted too, because "after" is not on the list: 48.6 WEAK in his version, 77.8 STRONG in this one. And
  "I lost one." is not counted: 43.8, where "I lost 1." scores 69.0. The guess feeds SPECIFICITY and FRONTLOAD. PAYOFF does not count a bare
  "one" ("I have one follower." prints PAYOFF MISSING), though it reads "one grand" as money.
- **Numbers in words.** It hears two to twelve, fifteen, the tens, hundred, thousand, million and billion. It does not hear thirteen, fourteen
  or sixteen to nineteen: "I built fourteen apps this year." scores 34.2, and 51.8 with "14" or "twelve". PAYOFF's list is shorter than
  SPECIFICITY's: "zero", "seventy", "eighty" and "dozen" count as markers and still print PAYOFF MISSING.
- **Names and FRONTLOAD.** What FRONTLOAD looks for is the first number, money word or stakes word. A name counts for SPECIFICITY but not
  here: "I got into Google today." has one marker and prints "no payload word anywhere in the line".
- **STAKES is a word list.** 79 words (but, never, free, lost, first, only, still, before and so on) count as tension wherever they stand.
  "I still love my first job." gets full marks for stakes, and 52.2 where "I love my job." gets 31.8.
- **Dollars and pounds.** "$300" counts as a number and as a stake ("a price"). "£300" and "€300" count as a number only: "I paid $300 for
  it." scores 81.4, "I paid £300 for it." 77.8. PAYOFF reads all three as money.
- **Counting words.** In LENGTH and in the word number FRONTLOAD prints, a decimal ("3.5x"), a fraction ("9/10") and a hyphen with spaces
  round it each count as an extra word: "I grew 3.5x in a year." is 7 words to the tool. PAYOFF splits the line at its spaces instead.

## Where it comes from

It is Jake Schincariol's hook scorer, from his master-skills pack (MIT), with one change to the scoring and three to what it prints. `NOTICE.md`
says which files are his, where he took them from and what was changed here; his licences are in `licenses/`.
