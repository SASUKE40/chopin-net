# Free left hand

This reference tells you how to write a free Chopin left hand.
A free left hand is more than a bass and chords.
It changes its figure at phrase joins, moves the bass by semitones, and adds a line by step inside the chords.
Sometimes it takes the melody, or a middle voice answers the melody.
The numbers come from 138 works: 4 Ballades, 23 Nocturnes, 4 Impromptus, 5 Scherzi, 54 Mazurkas, 25 Preludes and 23 Etudes.
`scripts/analyze_texture.py` (repository root) makes the numbers. The results are in `results/analysis/texture.json`.

## Method

`scripts/texture_metrics.py` measures the left hand. `check_abc.py` uses the same script.

- The left hand is the lower staff. Tied notes are one note.
- The **figure** of a bar is the order of the LH pitches from low to high (the pitch-rank contour). Two bars with the same figure can have different pitches.
- The **bass** is the lowest LH note that starts in each beat.
- A **middle note** is a note between the melody and the bass, in either hand.
- A middle note **continues a line** when two conditions are true. It is the only middle note that moves in its beat. It moves by 2 semitones or less from the previous middle note in the same hand.
- A **middle bar** has 2 or more such notes, and at least 1 of them starts when the melody does not start a note.
- An **LH melody bar** has 3 or more steps in the top line of the LH. It also has at least as many LH onsets as RH onsets.
- The ranges are the 10th, 50th and 90th percentiles of the works in one family. Each value comes from a leave-one-out run.
- The **lyrical** family is the Ballades, Nocturnes, Impromptus and Scherzi (36 works). Mazurkas and Preludes are separate families. Etudes are in the tables but not in the ranges.
- `check_abc.py` reads the family from the `R:` line.

## Chopin against our pieces

"Before" is `pieces/ballade-in-c-minor.abc` with the free melody and the old left hand. "After" is the version with the new left hand.
A value in **bold** is outside the Chopin p10-p90 range on the "too static" side.

| Measure | Lyrical p10 / p50 / p90 | Ballades p50 | C minor before | C minor after |
| --- | --- | --- | --- | --- |
| Bars with the LH notes of the bar before | 0.000 / 0.035 / 0.085 | 0.058 | **0.089** | 0.016 |
| Bars with the LH figure of the bar before | 0.013 / 0.119 / 0.339 | 0.110 | 0.179 | 0.057 |
| Different LH figures for each bar | 0.145 / 0.497 / 0.804 | 0.653 | 0.403 | 0.790 |
| Share of bass moves by a semitone | 0.026 / 0.098 / 0.236 | 0.113 | 0.046 | 0.164 |
| Chromatic bass lines (3 or more semitone steps), per 10 bars | 0.00 / 0.00 / 0.27 | 0.055 | 0.00 | 0.08 |
| Steps in the top line of the LH, per bar | 0.31 / 0.71 / 1.96 | 1.71 | 0.39 | 0.73 |
| Middle notes that continue a line, per bar | 0.16 / 1.13 / 2.24 | 1.65 | 0.77 | 1.04 |
| Chromatic middle notes that continue a line, per bar | 0.07 / 0.55 / 1.27 | 0.90 | 0.34 | 0.57 |
| Middle bars | 0.004 / 0.071 / 0.244 | 0.081 | 0.024 | 0.065 |
| LH melody bars | 0.000 / 0.034 / 0.221 | 0.126 | 0.016 | 0.056 |
| Contrary motion between bass and melody | 0.37 / 0.50 / 0.61 | 0.49 | 0.53 | 0.47 |
| Median bass range in 8 bars (semitones) | 14 / 24 / 28 | 25 | **11** | 16 |

Other lyrical medians: the LH figure changes at 91% of phrase joins. 15% of bass beats are on a pedal point. 18% of LH bars are wide arpeggios (a 10th or more).
Cross-rhythms (for example 3 against 2) occur 1.7 times in 10 bars.

The medians for each genre:

| Measure | Ballade | Nocturne | Impromptu | Scherzo | Mazurka | Prelude | Etude |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Different LH figures for each bar | 0.65 | 0.53 | 0.52 | 0.12 | 0.33 | 0.52 | 0.57 |
| Semitone bass moves | 0.11 | 0.09 | 0.13 | 0.11 | 0.08 | 0.11 | 0.11 |
| Middle notes that continue a line, per bar | 1.65 | 1.15 | 1.03 | 0.31 | 0.86 | 0.56 | 1.25 |
| Middle bars | 0.081 | 0.070 | 0.099 | 0.029 | 0.029 | 0.000 | 0.000 |
| LH melody bars | 0.126 | 0.014 | 0.018 | 0.031 | 0.013 | 0.000 | 0.052 |
| Bass range in 8 bars | 25 | 24 | 18 | 23 | 19 | 20 | 21 |

The Scherzi repeat one fast figure for many bars. Thus, a scherzo can have few figures. A ballade must have many.

## Works to study

| Work | What the left hand does | Values |
| --- | --- | --- |
| Ballade Op. 52, bars 58-71 (T1, first variation) | A middle line by step under the melody in 11 of 14 bars | middle bars 0.79 in the section |
| Ballade Op. 52, bars 168-194 (T2 apotheosis) | Wide arpeggios with middle notes that move by step | middle bars 0.26 in the section |
| Ballade Op. 38, bars 167-195 (coda) | A LH line by step in 76% of bars; a chromatic bass in 38% of bars | |
| Nocturne Op. 48/1 | Chromatic inner lines in the chords | inner line 2.86 per bar, LH melody 0.15 |
| Nocturne Op. 9/2 | A line by step in the chord notes of the LH | middle bars 0.54 |
| Etude Op. 10/3 | The RH plays the melody and an inner line; the LH has its own line | middle bars 0.19, LH melody 0.28 |
| Etude Op. 25/7 | The LH has the main melody (a cello line) | LH melody 0.44 |
| Prelude Op. 28/6 | The LH has the melody under repeated RH chords | LH melody 0.19 |
| Prelude Op. 28/15 | Lines by step against the repeated A-flat (G-sharp) | middle bars 0.24 |

ABC excerpts (NIFC first editions, CC BY 4.0) are in `references/excerpts/`:
`ballade-op52-t1-variation.abc`, `ballade-op52-t2-apotheosis.abc`, `etude-op25-7-opening.abc`, `prelude-op28-6-opening.abc` and `etude-op10-3-opening.abc`.

## When a middle melody is proper

A middle melody is a second melody between the main melody and the bass.
Chopin uses it for short spans, at points of return and growth. He does not use it everywhere.

Measured facts (lyrical family):

- A middle span is short. The median span is 1 bar. Long spans (4 bars or more) occur in a variation of a theme (Op. 52, bars 58-71) and in some nocturne accompaniments (Op. 9/2).
- The middle line is 9 semitones below the melody (median). It is not 2 octaves below.
- 40% of middle notes are in the LH (tenor). 60% are in the RH (alto, under the melody).
- 50% of spans start on a 2-bar boundary.
- In a ballade, the share of middle bars changes with the section:

| Section kind (4 Ballades) | Bars | Middle bars | Bars with a LH middle line | Chromatic bass | Surprising changes per 10 bars |
| --- | --- | --- | --- | --- | --- |
| Theme 1 (with its variations) | 168 | 0.19 | 0.33 | 0.14 | 1.43 |
| Development | 153 | 0.11 | 0.41 | 0.14 | 2.22 |
| T2 apotheosis | 84 | 0.11 | 0.12 | 0.20 | 1.07 |
| Coda | 152 | 0.11 | 0.41 | 0.16 | 1.91 |
| Introduction | 20 | 0.10 | 0.05 | 0.20 | 2.00 |
| Episode | 99 | 0.08 | 0.56 | 0.21 | 1.72 |
| Transition | 79 | 0.05 | 0.25 | 0.13 | 1.64 |
| Theme 2 (first statement) | 91 | 0.03 | 0.35 | 0.08 | 0.99 |
| Reprise | 102 | 0.01 | 0.24 | 0.08 | 1.57 |

Rule. Add a middle melody only in these places:

1. In the second statement or a variation of T1 (Op. 52, bars 58-71).
2. In the development, as an imitation of the theme head (a canon of 1 or 2 bars).
3. In the T2 apotheosis, as a tenor countermelody inside the wide arpeggios.
4. In the coda, for 2 to 4 bars before the last climax.

Do not add a middle melody in these places:

- In the first statement of T2. T2 is a bel canto line, and it must be alone (0.03).
- In a reprise (0.01). The reprise gets new ornaments in the RH, not a new voice.
- In a transition (0.05). Use a chromatic bass there.

Shape of a middle melody:

1. Start it on a 2-bar boundary, after a held melody note or a melody rest.
2. Put it 7 to 12 semitones below the melody, or in the tenor (C3 to D4) under a high melody.
3. Move it by step. Use chromatic passing notes. Answer the melody in the gaps; do not move in parallel with it.
4. Stop it at a cadence. Do not keep it for more than 8 bars, except in a variation of T1.
5. Make it softer than the melody and louder than the chords: melody, then middle voice, then accompaniment.

## Notation in ABC

Write a middle melody in its own voice. Then the score shows it clearly, and the renderer can play it louder than the chords.

```
%%score { (1 3) | (2 4) }
V:1 clef=treble      % melody
V:2 clef=bass        % bass and chords
V:3 clef=treble perform=mid   % alto: a middle melody in the RH (optional)
V:4 clef=bass perform=mid     % tenor: a middle melody in the LH
```

- Write the same number of bars in each voice. Use the invisible rest `x6` (6/8) where the voice has no notes.
- Repeat each inline `[K:]` and `[M:]` change in each voice.
- Put `perform=mid` on the `V:` line of the middle voice. Do not put `!>!` on its entries; the renderer makes each entry louder.
- Do not write the word `middle` or `role=middle` on a `V:` line. abcjs reads `middle` as a clef property and stops with an error.
- Do not cross the voices. The tenor must stay above the bass and below the RH; the alto must stay below the melody.

`scripts/perform/perform.py` gives a voice with `perform=mid` the role "middle" (see "Middle voices" in `scripts/perform/README.md`).
It plays the middle voice between the melody and the chords of the same hand, and makes each entry louder by 2.
In `pieces/ballade-in-c-minor.abc`, the tenor has no `!>!` marks. It is 5.7 velocity steps above the chords and 5.1 steps below the melody (mean of the bars). This order is true in all 27 bars with a tenor.

## Annotated examples from our Ballade in C minor

**T1, bars 8-11: a chromatic bass.** The old LH repeated one figure: bass, chord, chord, rest, chord, chord.
The new LH changes the chord notes and moves the bass by semitones in the second half of the bar (F, F-sharp, G).

```
% before
E,,[G,C][G,C] z[G,C][G,C] | F,,[A,C][A,C] z[=B,D][=B,D] | G,,[=B,F][=B,F] z[=B,F][=B,F] |
% after: F#dim7 on beat 2 of bar 9, then G
E,,[G,C][G,C] z[G,C][G,=B,] | F,,[A,C][A,C] ^F,,[=A,C][=A,C] | G,,[=B,F][=B,F] z[=B,D][=B,F] |
```

**T1, bars 16-19: a tenor countermelody (V:4).** The second phrase of T1 is the proper place (rule 1).
The tenor holds a note when the melody moves, and moves when the melody holds.
In bar 17 the tenor goes down A-flat, G, F-sharp, and the bass goes to A natural (a D major chord, V of V).

```
V:1  g3- g/f/ =e/f/ a/g/ | f2- f/e/ d3/2 ^c/ d | {d}e2 f/g/ c'3- | c'/=b/ d'/c'/ =b/a/ g2 z |
V:4  G,3 B,3             | A,2 A,/G,/ ^F,3     | B,2 A,/G,/ A,3   | F,2 G, A,=B, D           |
V:2  C,,G,,=E, =E,,G,,C, | F,,C,F, =A,,D,^F,   | G,,E,B,, A,,E,C, | G,,D,=B,, G,,=B,,D,      |
```

**Transition, bars 23-28: a chromatic bass line.** The bass goes up C, C-sharp, D, E-flat, E natural.
Strike the bass again on beat 2. Then the check (and the ear) hears one line, not an arpeggio.

```
C,,G,,E, C,,G,E | ^C,,G,,=E, ^C,,B,=E | D,,A,,F, D,,CF | E,,B,,E, E,,B,E | [=E,,=E,]2 [G,B,C] ...
```

**Development, bars 45-48: imitation in the tenor.** In bar 46, the tenor copies the RH head of bar 45 (C, F, E). In bar 48, it copies bar 47 (D, G, F-sharp). This is rule 2.

```
V:1  z [Cc] [Ff]3 [=E=e] | [Aa]3/2 [Gg]/ [Ff] [=E=e]2 [Gg] | z [Dd] [Gg]3 [^F^f]   | [Bb]2- [Bb]/[=A=a]/ [Gg] [^F^f] [=A=a] |
V:4  x6                  | z C, F,3 =E,                    | B,3/2 =A,/ G, ^F,2 =A, | z D, G,3 ^F,                         |
```

**Pause before the coda, bars 95-98: the LH takes the melody.** The RH plays one soft chord in each bar. The LH answers in the rests.

```
V:1  [=Bdg]3 z3                 | [cea]3 z3                 | [=Bdg]3 z3                  | [=Bdf]3 z3                  |
V:2  G,,3 =B,,/C,/ D,/E,/ D,/C,/ | [G,,E,]3 F,/E,/ D,/C,/ =B,, | [G,,D,]3 ^F,,/G,,/ A,,/=B,,/ C, | [G,,=B,,]3 D,/C,/ =B,,/A,,/ G,, |
```

## Recipes

### Recipe A: from oom-pah to a free left hand

1. Write the bass and the harmony first: one bass note for each beat or half-bar.
2. Change the LH figure at each phrase join. Use a different figure in each section (off-beat chords, wide arpeggios, octaves, a drone, a tenor line).
3. Do not repeat the LH notes of the bar before. In a sequence of figures, change one chord note in each bar.
4. Put the top note of each LH chord on a line by step: move it by 1 or 2 semitones from chord to chord.
5. Move the bass by a semitone in 1 of 8 bass moves. Use a chromatic bass line of 3 or more semitone steps in each transition and before each climax.
6. Make the bass range in 8 bars about 2 octaves. Use a deep octave at cadences and a high bass in soft passages.
7. In a soft passage with a held RH chord, give the LH a short melody (3 or more steps in the bar).

### Recipe B: add a middle melody

1. Find the places where the rule allows a middle melody (T1 variation, development, T2 apotheosis, coda).
2. Write a line by step against the melody: it moves when the melody holds a note.
3. Put it in its own voice (`V:4` tenor or `V:3` alto) with `perform=mid` on the `V:` line.
4. Make the bass and chords simpler under it: remove the chord note that doubles it.
5. End it at the next cadence.

### Recipe C: chromatic bass

- Lament bass: the bass goes down by semitones from the tonic to the dominant (C, B, B-flat, A, A-flat, G).
- Rising chromatic bass: for example C, C-sharp, D, E-flat with a new chord on each step (i, viio7/ii, ii, III).
- Neapolitan or augmented-sixth bass: A-flat to G, or D-flat to C, before the dominant.
- Strike the bass on each step. A chromatic note hidden in an arpeggio does not make a line.

## Targets of the left-hand check

`check_abc.py` shows `left hand too static` when one of these measures is outside the Chopin p10-p90 range on the static side:

- bars with the LH notes of the bar before, bars with the LH figure of the bar before, mean length of a run of one figure (too high)
- different LH figures for each bar, semitone bass moves, chromatic bass lines, steps in the LH top line (too low)
- middle notes that continue a line, middle bars, contrary motion, LH alone at RH rests, bass range in 8 bars (too low)

## Checklist

- [ ] The validator shows no `left hand too static` warning.
- [ ] The LH figure changes at each phrase join and in each section.
- [ ] Each transition and each climax approach has a chromatic bass line.
- [ ] The LH top line moves by step in most bars.
- [ ] A middle melody occurs only in the places of the rule, in its own voice, with `perform=mid` on its `V:` line.
- [ ] No middle melody occurs in the first statement of T2 or in the reprise.
- [ ] The LH takes the melody for 2 to 4 bars at least once in a large form.
- [ ] The MIDI from `perform.py` plays the middle voice louder than the chords and softer than the melody.
