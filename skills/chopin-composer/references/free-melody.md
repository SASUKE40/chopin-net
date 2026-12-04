# Free melody

This reference tells you how to write a free Chopin melody.
A free melody has a strict bass and a flexible right hand.
The right hand starts late, holds notes over the beat, and ornaments each return in a new way.
The numbers come from 110 works: 4 Ballades, 23 Nocturnes, 54 Mazurkas, 25 Preludes and 4 Impromptus.
`scripts/analyze_melody.py` (repository root) makes the numbers. The results are in `results/analysis/melody_freedom.json`.

## Method

`scripts/melody_metrics.py` finds the melody and measures it. `check_abc.py` uses the same script.

- The melody is the top line of the right hand. At each onset, the script takes the highest new note.
- The script ignores a lower note that starts under a held melody note (an inner voice).
- Tied notes are one note. Grace notes and ornament signs are counted separately.
- The ranges are the 10th, 50th and 90th percentiles of the works in one family.
- The **lyrical** family is the Ballades, Nocturnes and Impromptus (31 works). Mazurkas and Preludes are separate families.
- `check_abc.py` reads the family from the `R:` line. A ballade, a nocturne, an impromptu, a berceuse and a barcarolle use the lyrical ranges.

## Chopin against our pieces

The table compares the lyrical family with our ballades.
"Before" is the first version of `pieces/ballade-in-c-minor.abc`. "After" is the version with the free melody.
A value in **bold** is outside the Chopin p10-p90 range on the "too even" side.

| Measure | Chopin p10 / p50 / p90 | Ballades p50 | Nocturnes p50 | C minor before | C minor after | D minor example |
| --- | --- | --- | --- | --- | --- | --- |
| Bars with the rhythm of the bar before | 0.03 / 0.20 / 0.41 | 0.34 | 0.09 | **0.53** | 0.04 | 0.41 |
| Dotted (3:1) note pairs | 0.012 / 0.042 / 0.071 | 0.018 | 0.053 | **0.000** | 0.050 | **0.003** |
| Notes held over the bar line, per 10 bars | 0.07 / 0.52 / 2.0 | 0.59 | 0.47 | **0.00** | 0.56 | **0.00** |
| Bass beats where the melody enters late | 0.011 / 0.096 / 0.204 | 0.148 | 0.085 | **0.009** | 0.143 | 0.017 |
| Chromatic passing and neighbour notes | 0.029 / 0.069 / 0.099 | 0.051 | 0.071 | **0.023** | 0.039 | 0.034 |
| Leaps (a 4th or more) followed by a turn back | 0.62 / 0.73 / 0.89 | 0.73 | 0.72 | **0.57** | 0.73 | 0.62 |
| Grace notes and ornaments, per 10 bars | 0.2 / 2.1 / 5.1 | 0.6 | 2.4 | 0.24 | 1.85 | 0.34 |
| Notes off the eighth grid (16ths, tuplets) | 0.17 / 0.33 / 0.55 | 0.31 | 0.33 | 0.26 | 0.42 | **0.12** |
| Fioriture (6 or more fast notes), per 10 bars | 0.08 / 0.64 / 3.5 | 0.51 | 0.88 | 0.48 | 2.34 | 0.45 |
| Fioriture that start after a held note | 0.00 / 0.29 / 0.88 | 0.28 | 0.30 | 0.67 | 0.52 | 0.50 |
| Irregular groups (5, 7, 9 ...), per 10 bars | 0.00 / 0.27 / 1.3 | 0.06 | 0.37 | 0.48 | 1.13 | 0.34 |
| Rhythm entropy (bits) | 1.50 / 2.72 / 3.18 | 2.19 | 2.77 | 2.22 | 2.26 | 2.83 |
| Different note values in each bar | 1.5 / 2.2 / 3.0 | 1.9 | 2.4 | 2.05 | 2.55 | 2.00 |
| Bars with one note value only | 0.07 / 0.29 / 0.71 | 0.41 | 0.17 | 0.25 | 0.21 | 0.24 |
| Mean interval (semitones) | 2.0 / 2.8 / 4.5 | 4.2 | 2.8 | 3.2 | 2.9 | 3.1 |
| Chromatic notes | 0.075 / 0.128 / 0.164 | 0.128 | 0.128 | 0.105 | 0.113 | 0.126 |
| Range in 4 bars (semitones) | 10 / 15 / 20 | 15.5 | 15 | 15 | 17 | 13 |
| Climax position in 8 bars (0 to 1) | 0.27 / 0.43 / 0.56 | 0.43 | 0.44 | 0.55 | 0.53 | 0.36 |

The first melody of the C-minor ballade had six measures outside the Chopin range.
The rhythm, the note values and the contour were correct, but the melody was too regular in time:

- Most bars copied the rhythm of the bar before (53%). Chopin copies a bar rhythm in 20% of bars.
- Each melody note started with the bass. Chopin starts late on 10% of bass beats (15% in the Ballades).
- No note was held over a bar line, and no rhythm was dotted.
- Each return of a theme had the same rhythm as the first statement (see the next section).

Mazurka targets are different (p10 / p50 / p90):

- Dotted pairs: 0.025 / 0.098 / 0.175.
- Grace notes and ornaments: 0.17 / 1.58 / 4.2 in 10 bars.
- Bars with the rhythm of the bar before: 0.09 / 0.18 / 0.35.
- Fioriture: almost none (p90 = 0).

Preludes have a wide range for each measure, because each prelude has one figure.

## Theme returns

`analyze_melody.py` compares each statement of a theme with its first statement.
"Same rhythm" is the share of bars with the same onset positions. "Same beat pitch" is the share of beats with the same pitch class (after transposition).

| Work, bars | Melody notes | Ornaments | Fast notes | Same rhythm | Same beat pitch |
| --- | --- | --- | --- | --- | --- |
| Nocturne Op. 9 No. 2, A: 1-4 | 29 | 1 | 6 | - | - |
| 5-8 | 47 | 5 | 29 | 0.00 | 0.87 |
| 13-16 | 56 | 4 | 37 (one group of 13) | 0.00 | 0.80 |
| 21-24 | 55 | 5 | 39 | 0.00 | 0.87 |
| Nocturne Op. 27 No. 2, A: 2-9 | 36 | 2 | 20 | - | - |
| 26-33 | 54 | 2 | 37 | 0.50 | 0.87 |
| 46-53 | 83 | 2 | 69 | 0.50 | 0.40 |
| Nocturne Op. 48 No. 1, A: 1-8 | 47 | 2 | 28 | - | - |
| 17-24 | 55 | 5 | 41 | 0.25 | 0.36 |
| 49-56 (doppio movimento) | 83 | 1 | 44 | 0.00 | 0.17 |
| Ballade Op. 52, T1: 8-15 | 42 | 0 | 12 | - | - |
| 58-65 (counterpoint) | 63 | 0 | 33 | 0.00 | 0.36 |
| 135-142 (canon) | 50 | 0 | 16 | 0.00 | 0.30 |
| 152-159 (fioriture) | 102 | 0 | 92 | 0.00 | 0.33 |
| Our C minor before, T1: 8-19 / 69-80 | 36 / 47 | 0 / 3 | 0 / 12 | 0.75 | 0.67 |
| Our C minor before, T2: 31-37 / 59-65 / 81-87 | 19 / 19 / 19 | 0 | 0 | 1.00 / 1.00 | 1.00 / 1.00 |
| Our C minor after, T1: 8-19 / 69-80 | 64 / 97 | 4 / 9 | 43 / 79 | 0.00 | 0.41 |
| Our C minor after, T2: 31-37 / 59-65 / 81-87 | 47 / 42 / 52 | 2 / 1 / 2 | 34 / 25 / 38 | 0.00 / 0.00 | 0.69 / 0.54 |

Chopin varies a return in these ways:

- **The skeleton stays, the surface changes.** In Op. 9 No. 2, 80% to 87% of the beat pitches stay. No bar keeps its rhythm.
- **Each return has more notes.** Op. 9 No. 2 has 1.6 to 1.9 times the notes of the first statement. Op. 27 No. 2 has 1.5 and 2.3 times.
- **The start stays, the end grows.** In Op. 27 No. 2, the first 3 bars of each return are almost literal. Bar 7 of the 8-bar phrase has 7, then 20, then 48 notes.
- **Each ornament is new.** Op. 9 No. 2 puts a turn on a different note in each return. Bar 16 adds a group of 13 notes. Bar 24 has a different run.
- **A late return changes the texture.** Op. 48 No. 1 (bar 49) and Op. 52 (bars 58, 135) change the accompaniment, the tempo or the counterpoint. Then the melody can stay simpler.

## Bel canto line

Chopin learned the long line from Italian opera (Bellini). The measures show these properties:

- **Steps, and a turn back after a leap.** The mean interval is 2.8 semitones. After a leap, the melody turns back in 73% of cases (Op. 9 No. 2: 93%).
- **A held note, then a cascade.** 29% of the fioriture start after a note of one beat or more. The run fills the rest of the phrase.
- **The climax before the middle of 8 bars.** The highest note is at 0.43 of an 8-bar span. The line then comes down slowly.
- **A wide range.** The median range in 4 bars is 15 semitones (a tenth).
- **Turns and appoggiaturas.** Nocturnes have 1.75 grace-note groups and 2.4 ornaments in 10 bars. Many are turns around a held note.
- **Long-short pairs.** In the lyrical family, 13% of note pairs are long-short. In Mazurkas, 19% are long-short.

## Annotated excerpts

The excerpts are right-hand parts from the NIFC Chopin First Editions (CC BY 4.0), converted with `xml2abc`.
Some excerpts use tuplet numbers with two digits. In your ABC, divide such a run into tuplets with one digit.

### Written-out rubato: Nocturne Op. 48 No. 1, bars 1-4

```abc
X:1
T:Nocturne Op. 48 No. 1, bars 1-4 (right hand)
M:4/4
L:1/8
K:Cm
"^Lento." z2 g2 z2 a2 | z g2 d- d/e/f/e/ d/e/f/g/ | c2 c>c d2 c>A | G2 G/{/B}A/G/D/ E/C/ z z2 |]
```

- The left hand plays a chord on each beat. The melody starts after the chord, in the rest at the start of each beat.
- Bar 2: the D is held over beat 3. The turn figure starts after the beat.
- Bar 3: two dotted pairs (`c>c`, `c>A`) give a long-short rhythm.
- Bar 4: an acciaccatura and a turn figure end the phrase.

### One skeleton, four surfaces: Nocturne Op. 9 No. 2

```abc
X:1
T:Nocturne Op. 9 No. 2, the first bar of the theme in four statements (right hand)
M:12/8
L:1/8
K:Eb
%  bar 1
g3- gfg f3 e2 B |
%  bar 5
g3 f/g/Pf/=e/f/g/ f _e2- e/f/Pe/d/e/f/ |
%  bar 13
{GBe} g2 A/B/ _c/B/^c/d/g/>f/ f2 e- e/f/Pe/d/e/f/ |
%  bar 21
{/GBe} g2 A/B/ _c/B/^c/d/g/>f/ f2 e- e/f/Te/d/e/f/ |]
```

- The beat pitches stay: G on beat 1, F on beat 3, E-flat on beat 4.
- Bar 1 holds the G over beat 2. Bar 5 fills the time with a mordent and sixteenths.
- Bar 13 adds a grace chord, a chromatic line (C-flat, B-flat, C-sharp, D) and a dotted figure.
- Bar 21 uses the same notes as bar 13, with a different grace chord and a trill in place of the mordent.

### Held note, then cascade: Nocturne Op. 9 No. 2, bar 16

```abc
X:1
T:Nocturne Op. 9 No. 2, bar 16 (right hand)
M:12/8
L:1/8
K:Eb
B d' ^c' (13:12:13=c'/4=b/4_b/4=a/4_a/4f/4d/4_c/4B/4d/4g/4f/4e/4 e3- e d e |]
```

- A chromatic descent of 13 notes fills one beat. It ends on a held E-flat.
- In your ABC, write this run as `(7:6:7` and `(6:6:6`, with the same total length.

### The fioritura grows: Nocturne Op. 27 No. 2, bar 7 of the theme

```abc
X:1
T:Nocturne Op. 27 No. 2, bar 7 of the theme in three statements (right hand)
M:6/8
L:1/8
K:Db
%  bar 8: 7 notes
{/g} g'3 {/e'd'__bge} c/d/=d/e/f/g/ |
%  bar 32: 20 notes
{/g} g'- (6:4:6g'/e'/d'/__b/g/e/ c/ z/4 A/4 (3e/4c'/4=A/4 (3=e/4d'/4_B/4 (3f/4=d'/4=B/4 (3g/4=e'/4c/4 |
%  bar 52: 48 notes in one bar
b'/8a'/8_c''/8=g'/8a'/8g'/8c''/8_g'/8__a'/8g'/8c''/8f'/8g'/8f'/8c''/8=e'/8f'/8e'/8c''/8_e'/8_f'/8e'/8c''/8__e'/8d'/8_e'/8d'/8=c'/8d'/8e'/8f'/8g'/8a'/8b'/8_c''/8d''/8_f''/8e''/8d''/8c''/8a'/8f'/8d'/8_c'/8__a/8_f/8d/8_c/8 |]
```

- Each statement starts with the same held high note.
- The second statement fills the second half of the bar with triplets in contrary motion.
- The third statement is a cadenza (con forza) over the whole bar. It goes down by semitones under a repeated C-flat.

## Recipe A: make an even melody free

Use this recipe after you write a correct, strict melody over the harmony.
Keep the bass and the harmony. Change only the time and the surface of the melody.

1. **Find the copies.** Mark each bar that has the rhythm of the bar before. Keep at most 1 in 4 of them.
2. **Start late.** In 1 to 3 bars of each 8, put a rest or a tied note on the downbeat. Start the melody after the bass (`z G c2`).
3. **Hold over the line.** Tie one note over a bar line in each 8 to 16 bars. Tie one note over a beat in each 8 bars.
4. **Add long-short pairs.** Change one even pair in each 4 bars to a dotted pair (`e3/2d/`). Put the long note on the beat.
5. **Turn back after a leap.** After a leap of a fourth or more, go one step the other way (`G c =B c`).
6. **Add chromatic neighbours.** In each 4 bars, put one chromatic lower neighbour or passing note (`f/=e/f/`). Approach it and leave it by a semitone.
7. **Put the ornaments on long notes.** Select 1 or 2 long notes in each 8 bars. Put a turn (`!turn!`), a mordent (`!mordent!`) or a grace note (`{e}d`) on them.
8. **Put one fioritura near the end of the phrase.** In bar 6 or 7 of 8, hold a note for one beat or more. Then write a fast run to the next harmony note. Use a group of 5, 7 or 9 (`(7:6:7`).
9. **Keep the climax before the middle.** Put the highest note at 0.3 to 0.5 of the 8 bars. Then go down by steps.
10. **Run the validator.** `check_abc.py` shows a `melody too even` warning for each measure outside the Chopin range.

Example: the first phrase of the C-minor ballade (T1, bars 8-15), before and after.

```abc
X:1
T:T1 before (even)
M:6/8
L:1/8
K:Cm
G3 c2 d | e3 d2 c | =B2 c d2 f | e3 d3 | G3 c2 d | e3 f2 g | a2 g f2 e | d3 c3 |]
```

```abc
X:1
T:T1 after (free)
M:6/8
L:1/8
K:Cm
z G c2 =B/c/ d | e3- e/d/ c/=B/c/d/ | {e}d3/2=B/ c/d/ f3- | f/e/ d/e/d/c/ d3 |
z/ G/ c3 =B/c/ d | e3- e/f/ !turn!g3/2 a/ | a3 (7:6:7c'/a/g/f/e/d/=B/ | !mordent!d2 =B/d/ c3 |]
```

- Bars 8 and 12 start after the bass. Bar 12 starts later than bar 8.
- Bar 8 turns back after the leap G-C (C, B natural, C).
- Bars 9 and 13 hold a note over beat 2. Bar 10 holds the F over the bar line.
- Bar 10 has a grace note and a dotted pair.
- Bar 14 (bar 7 of the phrase) holds A-flat for one beat, then a group of 7 falls to the leading note.

## Recipe B: vary a returning theme

1. **Keep the skeleton.** Keep the pitch on each main beat in most bars (Op. 9 No. 2 keeps 80% to 87%).
2. **Change each bar rhythm.** Do not copy a bar rhythm from the first statement. Use a different start, tie or dotted pair.
3. **Add notes.** Write 1.5 to 2 times the notes of the first statement.
4. **Keep the start, grow the end.** Keep the first 2 or 3 bars near the first statement. Put the largest new fioritura in bar 6 or 7 of 8.
5. **Use new ornaments.** Put the turns, the trills and the grace notes on different notes from the first statement.
6. **Change one more item.** Change the key, the mode, the register, the texture or the tempo (see `ballade-freedom-and-structure.md`).
7. **For a loud return in octaves, keep the melody simple.** Change the rhythm, but add few fast notes. The texture gives the change.

Example: the first bar of T1 (bar 8) and the first bar of the T1 reprise (bar 69).

```abc
X:1
T:T1, first statement and reprise
M:6/8
L:1/8
K:Cm
%  bar 8
z G c2 =B/c/ d |
%  bar 69: a later start, a grace note, a tie over the beat, a triplet turn
z/ {A}G/ c2- c/=B/ (3:2:3c/d/c/ d |]
```

## Validator targets

`check_abc.py` shows `warning: melody too even` when a measure is outside the range of the genre family.
The warning side is the "even" side of each measure:

| Measure | Warn when |
| --- | --- |
| Rhythm entropy, different note values in each bar | below p10 |
| Bars with one note value only, bars with the rhythm of the bar before | above p90 |
| Notes off the eighth grid, long-short pairs, dotted pairs | below p10 |
| Syncopated notes, notes held over the bar line | below p10 |
| Bass beats where the melody enters late | below p10 |
| Grace notes and ornaments | below p10 |
| Chromatic passing and neighbour notes, leaps followed by a turn back | below p10 |
| Varied returns (when the piece has 3 or more returns) | below p10 |

For a free melody, aim at the median, not at the limit.
To see all measures and the ranges, run `python skills/chopin-composer/scripts/melody_metrics.py piece.musicxml ballade`.

## Checklist

- [ ] `check_abc.py` shows no `melody too even` warning.
- [ ] At most 1 bar in 4 has the rhythm of the bar before.
- [ ] Each 8 bars have 1 to 3 late starts after the bass.
- [ ] Each 8 to 16 bars have a note held over a bar line, and each 4 bars have a dotted pair.
- [ ] After most leaps, the melody turns back by step.
- [ ] Each 8 bars have 1 or 2 ornaments on long notes and a chromatic neighbour.
- [ ] Each lyrical phrase has one fioritura near its end, after a held note. Each tuplet number has one digit.
- [ ] Each return of a theme keeps the beat pitches, changes the rhythm of each bar and has more notes.
