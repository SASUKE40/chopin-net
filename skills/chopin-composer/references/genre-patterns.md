# Genre patterns

The numbers come from `scripts/analyze_corpus.py` on 190 solo-piano works (`results/analysis/genre_stats.json`).
"Per 100 bars" rates are means. Bar counts are medians.
"LH" is the left hand. "RH" is the right hand.

## Summary table

| Genre | Works | Bars | Meter | Main LH figuration | Signature |
| --- | --- | --- | --- | --- | --- |
| Mazurka | 54 | 84 | 3/4 | bass and chords 45%, block chords 13% | dotted figure on beat 1; long note on beat 2; accents on beat 3 |
| Waltz | 16 | 172 | 3/4 | bass and chords 65% | long melody note on beat 1; V+ and VI7 colour |
| Nocturne | 22 | 81 | 4/4, 12/8, 6/8 | wide broken chords 44% | fioriture (46 notes in 100 bars), grace notes 47, pedal marks 115 |
| Prelude | 25 | 34 | various | wide broken chords 33% | one figure for the full piece; often no reprise (16 of 25) |
| Etude | 22 | 72 | various | wide broken chords 40% | one technical figure; dim7 chords 12 in 100 bars; 25 notes in each bar |
| Polonaise | 11 | 142 | 3/4 | bass and chords 32%, octaves 7% | polonaise figure in 24% of bars; trills 11 in 100 bars |
| Scherzo | 5 | 649 | 3/4 (fast) | sustained 29%, melodic bass 16% | one-bar units, 8 notes in each bar, large leaps (47%) |
| Ballade | 4 | 240 | 6/8, 6/4 | bass and chords 27%, wide broken chords 24% | pedal points 7 in 100 bars; melody range 57 semitones |
| Impromptu | 4 | 118 | 2/2, 12/8 | wide broken chords 45% | triplet motion; I to bVI7 colour |

## Mazurka

- **Form.** Ternary A B A' in 31 of 54. Rondo-like returns in 9. Sections are 8 or 16 bars.
- **Rhythm.** Beat-1 onsets: eighth pair (1798 bars), dotted eighth and sixteenth (1562), one note (1315), triplet (348).
  The longest melody note falls on beat 2 more often than on beat 1 (1253 to 847).
  Accent marks fall on beat 3 most often (685), then beat 2 (389), then beat 1 (325).
- **Harmony.** Top progressions: V7-I, I-V7, V-V7, V7-i, IV-I. The major seventh on I (IM7) is frequent (233).
  Drone fifths in the bass and the Lydian raised fourth give a folk colour.
- **Keys.** Second key areas: III (37), V (31), v (20), IV (19).
- **Texts.** ritardando, a tempo, sotto voce, dolce, smorzando, stretto.
- **ABC model.** `E3/2F/ !>!E2 ^D2 | E3/2A/ !tenuto!c3 B |` over `A,,2 [E,A,C]2 [E,A,C]2 |`.

## Waltz

- **Form.** Chains of 16-bar periods, often with a contrasting trio and a coda. Bars: 172.
- **Rhythm.** One note on beat 1 in 1512 bars. The long melody note is on beat 1 (722) and sometimes beat 3 (162).
- **LH.** Bass on beat 1, chord on beats 2 and 3 (65% of bars).
- **Harmony.** V7-I (254), V-V7 (150), I-vi7 (95). Augmented V (V+, 103) and VI7 (148) are common.
- **Keys.** V (18), III (16), IV (12), bVII (5).

## Nocturne

- **Form.** A B A' with a varied reprise. 15 of 22 have no literal return, because the reprise is ornamented.
- **Melody.** Cantabile, mostly steps (61%). Range 36 semitones.
  Fioriture: groups of 5 to 41 notes in the time of a few beats.
- **LH.** Wide broken chords that span more than a tenth (44%). Write them as eighth or sixteenth notes from a low bass.
- **Harmony.** The most harmonic changes of all genres (2.9 in each bar) and the most applied dominants (52 in 100 bars).
  Neapolitan 2.7 in 100 bars.
- **Marks.** 115 pedal marks and 30 hairpins in 100 bars. Texts: ritardando, a tempo, legato, con forza, smorzando.

## Prelude

- **Form.** Short (34 bars). One figure for the full piece. No reprise in 16 of 25.
- **Harmony.** Neapolitan 2.5 in 100 bars. Second key areas: v, iv, i.
- **Model.** Op. 28 No. 4 (chromatic LH chords under a slow melody). Op. 28 No. 20 (chordal, one chord for each beat).

## Etude

- **Form.** One technical figure (arpeggio, chromatic scale, double notes) for the full piece. Often A B A'.
- **Texture.** 25 notes in each bar. Sextuplet sixteenths (443 bars) and sixteenths (339 bars) on beat 1.
- **Harmony.** dim7 chords 12 in 100 bars. VIM7-i is a frequent minor-key colour.

## Polonaise

- **Rhythm.** The polonaise figure: eighth, two sixteenths, then four eighths (onsets 0, 0.5, 0.75, 1, 2 in a 3/4 bar).
  It is in 24% of bars. The beat-1 pattern [0, 0.5, 0.75] is the most frequent (420).
- **Texture.** Full chords and octaves. 23 notes in each bar. Trills 11 in 100 bars.
- **Keys.** III (14), vi (13), V (11), bVI (6).
- **ABC model (LH).** `C, C,/C,/ C, C, C, C, |` under RH chords (eighth, two sixteenths, four eighths).

## Scherzo

- **Form.** Very long (649 bars). A B A with a coda. Phrases of 4-bar and 8-bar units, each bar like one beat.
- **Melody.** Large leaps (47% of intervals). 8 notes in each bar.
- **LH.** Sustained bass notes (29%), melodic bass lines (16%).

## Ballade

See `references/ballades.md`.

## Rubato and tempo marks

Chopin writes rubato with words and with written-out rhythm, not with tempo numbers.
The corpus text counts are: ritardando 276, legato 139, a tempo 131, dolce 91, con forza 90, leggiero 85, smorzando 82, sotto voce 71.
Put "rit." or "smorz." at the end of a section. Put "a tempo" at the start of the next section.
In ABC, write the text as an annotation, for example `"^rit."`.
