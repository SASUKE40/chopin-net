# Harmonic surprise

This reference tells you how to make the harmony a bit surprising, as Chopin does.
A surprising chord is a chord that a listener does not expect after the chord before.
Chopin uses few surprises, and he puts them at section joins, in the development and in the coda.
Between the surprises, the harmony is clear and functional.
The numbers come from 138 works (the works of `references/free-left-hand.md`) and from the DCML harmonic labels of 55 Mazurkas.
`scripts/analyze_texture.py` (repository root) makes the numbers. The results are in `results/analysis/texture.json`.

## Method

`scripts/harmony_metrics.py` measures the harmony. `check_abc.py` uses the same script.

1. The script finds one chord for each beat. It compares the pitch classes that sound in the beat with chord templates (major, minor, diminished, augmented, seventh chords, and augmented sixths).
2. It finds the key in 4-bar windows, with 8 bars of context.
3. It writes each chord as a token "mode:degree:quality", relative to the local key. For example, `m:7:Mm7` is V7 in a minor key. Two equal chords in a row become one token.
4. A bigram model gives the probability of each chord after the chord before. The model is trained on the lyrical, mazurka and prelude works. It uses add-0.5 smoothing and a mix with the single-chord frequencies. The model is in `scripts/harmony_model.json`.
5. The **surprise** of a chord change is -log2 of its probability, in bits. Each work is measured with its own counts removed from the model (leave-one-out).
6. A **surprising change** has 11.69 bits or more. This is the 90th percentile of all chord changes in the corpus.
7. The script also finds named devices (deceptive cadence, mixture, Neapolitan, dim7 chain, and others) with simple rules.

The heuristic chord finder is not a human analysis. On the 48 Mazurkas that have DCML labels, its mean surprise has a rank correlation of 0.45 with the surprise of the DCML labels.
Thus, use the numbers as a guide, not as a proof.

## Chopin against our pieces

| Measure | Lyrical p10 / p50 / p90 | Ballades p50 | C minor before | C minor after |
| --- | --- | --- | --- | --- |
| Mean surprise of a chord change (bits) | 4.90 / 6.13 / 6.65 | 6.09 | 5.34 | 5.79 |
| Surprising changes, per 10 bars | 1.08 / 2.01 / 3.88 | 1.73 | **0.89** | 1.13 |
| Longest span without a surprising change (bars) | 10.5 / 18.5 / 51.5 | 31 | 42 | 21 |
| Share of chromatic chords | 0.35 / 0.44 / 0.54 | 0.41 | **0.32** | 0.36 |
| Key changes, per 10 bars | 0.58 / 1.27 / 1.63 | 1.42 | 1.37 | 1.45 |
| dim7 chords, per 10 bars | 0.00 / 0.49 / 1.69 | 0.97 | 0.24 | 0.16 |
| Neapolitan chords, per 10 bars | 0.00 / 0.22 / 0.62 | 0.05 | 0.24 | 0.48 |
| dim7 chains, per 10 bars | 0.00 / 0.00 / 0.22 | 0.10 | 0.00 | 0.00 |
| Deceptive cadences, per 10 bars | 0.00 / 0.00 / 0.34 | 0.10 | 0.08 | 0.08 |

"Before" is `pieces/ballade-in-c-minor.abc` with the free melody and the old left hand. "After" is the version with the new left hand, the revised harmony and fewer surprises before the climax.
A value in **bold** is outside the Chopin range on the "too plain" side.

Surprising changes, per 10 bars, median for each genre: Ballade 1.73, Nocturne 2.29, Impromptu 2.16, Scherzo 1.99, Mazurka 1.66, Prelude 1.76, Etude 2.17.
Mazurka ranges: 0.16 / 1.66 / 2.79 surprising changes per 10 bars; chromatic chord share 0.23 / 0.41 / 0.56.

## Devices

### DCML labels (55 Mazurkas, 5067 bars)

| Device | Per 10 bars | Count | Examples |
| --- | --- | --- | --- |
| Applied chord (V/x, viio/x) | 4.51 | 2285 | Op. 30/2 bar 18; Op. 33/1 bar 1; Op. 33/3 bar 5 |
| dim7 chord | 0.63 | 320 | Op. 30/4 bar 1; Op. 33/1 bar 1; Op. 41/2 bar 39 |
| Mode mixture (a chord from the other mode) | 0.40 | 200 | Op. 30/3 bar 13; Op. 33/1 bar 12; Op. 41/4 bar 40 |
| Key change | 0.23 | 115 | Op. 30/2 bar 17; Op. 33/2 bar 17; Op. 33/3 bar 33 |
| Neapolitan | 0.17 | 87 | Op. 30/4 bar 21; Op. 33/4 bar 17; Op. 41/1 bar 4 |
| Key change by a third | 0.06 | 30 | Op. 30/3 bar 40; Op. 33/1 bar 12; Op. 33/3 bar 17 |
| Deceptive or evaded cadence (labeled) | 0.008 | 4 | Op. 30/3 bar 73; Op. 41/1 bar 65; Op. 59/3 bar 44 |

48% of these devices are within 1 bar of a phrase end.

### Heuristic devices (lyrical family, per 10 bars)

| Device | p10 / p50 / p90 | Examples (bar numbers from the start of the score) |
| --- | --- | --- |
| Mode mixture | 0.47 / 0.92 / 2.44 | Op. 23 bars 22-24; Op. 48/1 bars 21-24 |
| dim7 chord | 0.00 / 0.49 / 1.69 | Op. 23 bars 25-27; Op. 52 bars 9-14 |
| dim7 used as a pivot to a new key | 0.00 / 0.32 / 0.82 | Op. 38 bars 38-40; Op. 52 bars 19-23 |
| Chromatic-mediant shift (root up or down a third, outside the key) | 0.00 / 0.25 / 0.82 | Op. 20 bars 73-81; Op. 47 bars 89, 116 |
| Neapolitan | 0.00 / 0.22 / 0.62 | Op. 48/1 bars 9-10, 59-61; Op. 52 bars 196-212 |
| Unprepared dissonant chord (dim7, N or aug6 after a plain tonic) | 0.00 / 0.13 / 0.52 | Op. 23 bar 13; Op. 52 bars 13-14 |
| Dominant chain (V7 of V7 of ...) | 0.00 / 0.06 / 0.37 | Op. 23 bars 20, 113; Op. 48/1 bar 16 |
| Augmented sixth | 0.00 / 0.00 / 0.21 | Op. 38 bars 70, 185-188; Op. 52 bars 68-69, 129-131 |
| Deceptive cadence | 0.00 / 0.00 / 0.34 | Op. 23 bars 40-41, 138-139; Op. 38 bars 78-80; Op. 48/1 bars 49, 72 |
| dim7 chain (two or more dim7 chords in a row) | 0.00 / 0.00 / 0.22 | Op. 23 bars 27, 131-133; Op. 38 bars 134-135; Op. 47 bars 222-223 |
| Chromatic sequence | 0.00 / 0.00 / 0.28 | Op. 23 bars 148-153; Op. 38 bars 178-183; Op. 47 bar 223 |
| V7 that goes down a semitone (V7 to bVI7 or to a new V7) | 0.00 / 0.01 / 0.37 | Op. 39 bars 270-275 |
| Theme return in a new key | 0.00 / 0.14 / 0.42 | Op. 23 bars 76, 104; Op. 52 bars 104-120 |

The heuristic finds the first root-position tonic at bar 2 (median). A late tonic is rare, but it occurs in introductions and in ambiguous starts (for example the Mazurka excerpt `references/excerpts/mazurka-op17-4-opening.abc`).

## Where Chopin puts the surprises

| Place | Share of surprising changes | Share of bars | Result |
| --- | --- | --- | --- |
| Near a key change (2 bars before to 2 bars after) | 0.67 | 0.64 | A bit more than at random |
| In the 8 bars before the climax (the bar with the highest melody note) | 0.05 | 0.09 | Less than at random: the approach to the climax is a clear dominant |
| In the coda | 0.13 | - | |
| At the return of a theme | 0.24 | 0.30 | Less than at random: a return is clear |

In the four Ballades, the development has the most surprises (2.22 per 10 bars), and the first statement of T2 has the fewest (0.99).
The coda (1.91) and the introduction (2.00) also have many. See the section table in `references/free-left-hand.md`.

## Recipes

### Recipe A: where to put a surprise

1. Start with a plain functional plan (`references/harmony.md`).
2. Put 1 or 2 surprises in each 10 bars. Do not put more than 1 in each phrase of 8 bars, except in the development.
3. Put them here: at a section join, at the start of the development, in the development sequences, and in the coda.
4. Keep these places clear: the first statement of T2, the last 8 bars before a climax, and the first bar of a theme return.
5. Do not let 30 bars go without a surprise in a large form.

### Recipe B: devices that work in a ballade

- **Deceptive bass at a join.** End a section on V7 of the new key. Start the next section on VI (for example C7, then a D-flat chord in F minor). The melody can stay the same; only the bass changes.
- **Neapolitan sixth before a cadence.** Put bII6 (a D-flat chord over F, in C minor) on the second half of the bar before V. Keep the melody on F or A-flat.
- **Applied dominant in a melody pause.** Change iv or ii into V/V (for example a D major chord over A natural in C minor). Let a middle voice move down by semitones (A-flat, G, F-sharp).
- **dim7 chain in the development.** Follow one dim7 chord with a different dim7 chord (B-D-F-A-flat, then F-sharp-A-C-E-flat). Move the bass by a semitone (G, A-flat, F-sharp). In the 8 bars before the climax, keep a dominant pedal below the chain.
- **Chromatic-mediant shift at the apotheosis end.** Go from I to bVI (E major to C major) without a pivot chord.
- **Tritone substitute in the coda.** After V, go to a major seventh chord on bII (G, then D-flat major seventh) before the final cadence.
- **Theme return on VI.** Start the reprise on a VI chord with viio7 above it, not on the tonic. The tonic comes 2 to 4 bars later.

### Recipe C: chromatic chords between the surprises

- Put an applied dominant or a dim7 chord in each phrase of 8 bars.
- Use mode mixture in major sections: iv, bVI and iio7 from the minor mode.
- Keep the share of chromatic chords between 0.35 and 0.54 (lyrical) or 0.23 and 0.56 (mazurka).

## What we changed in the Ballade in C minor

| Bar | Change | Device |
| --- | --- | --- |
| 9 | F-sharp dim7 on beat 2 (bass F, F-sharp, G) | applied dim7, chromatic bass |
| 17 | D major chord over A natural; the tenor goes A-flat, G, F-sharp | V/V, surprising change |
| 20 | D-flat chord over F on the second half of the bar | Neapolitan sixth before V |
| 23-27 | Bass C, C-sharp, D, E-flat, E natural | rising chromatic bass |
| 28 | D-flat chord after C7 | bII after V7/iv, surprising change |
| 45 | D-flat bass after the C7 of bar 44, at the start of the development | deceptive bass at a join |
| 49 | B-flat bass under the G minor sequence | stepwise bass, no surprise in the stretto |
| 54-57 | G pedal under B dim7 (G7 with a flat ninth), then D-sharp dim7 over F-sharp | clear dominant before the climax |
| 69 | Reprise on A-flat (VI) with B dim7 | theme return on VI |
| 96 | D-flat chord over the G pedal, under the LH recitative | Neapolitan colour in the pause join |
| 109 | D-flat bass after G | tritone substitute in the coda (the model does not flag it) |
| 113, 122 | D-flat bass after C; D-flat chord before the last V | Neapolitan in the coda |

After the change, the surprising changes are at bars 9, 17, 27, 28, 37, 45, 51, 57, 69, 74, 91, 96, 117 and 122.
The highest melody note is at bar 56, at the end of the development stretto. In the first revision, 6 of 17 surprises (0.35) were in bars 48-56. Now 1 of 14 (0.07) is there, at bar 51; Chopin has 0.05. We moved the surprises to the pause join (bar 96) and the coda (bar 122). The stretto keeps its rhythm, dynamics and dim7 arpeggios, but now has a G pedal below. In a new piece, keep the last 8 bars before the highest note on a clear dominant.

## Targets of the harmony check

`check_abc.py` shows `harmony too plain` or `harmony too erratic` when one of these measures is outside the Chopin p10-p90 range:

- mean surprise and surprising changes per 10 bars (both sides)
- longest span without a surprising change (too long)
- share of chromatic chords and key changes per 10 bars (too low)

## Checklist

- [ ] The validator shows no `harmony too plain` or `harmony too erratic` warning.
- [ ] Each 10 bars have 1 or 2 surprising changes, most of them at joins, in the development and in the coda.
- [ ] The first statement of T2 and the approach to each climax have clear functional harmony.
- [ ] The piece has at least one deceptive cadence, one Neapolitan or augmented sixth, and one dim7 chain or chromatic sequence.
- [ ] Each 8-bar phrase has an applied dominant or a dim7 chord.
