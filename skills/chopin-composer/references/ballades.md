# The four Ballades

This file gives an analysis of the four Ballades and a procedure to compose a ballade-like piece.
The data comes from `scripts/analyze_ballades.py` (output: `results/analysis/ballades.json`).
The scores are the NIFC first-edition encodings in `scores/nifc/` (op23, op38, op47, op52).
For proportions, golden section, joins, phrase irregularity, tempo freedom and ABC freedom markers, read `ballade-freedom-and-structure.md`.

All bar numbers are modern bar numbers (Henle and PWM). Op. 38 starts at bar 0 (a pickup bar).
`scores/nifc/op47.krn` is the Breitkopf first edition. It has one bar less near bar 137. Thus, from bar 138, its numbers are one less than the numbers in this file.
`scripts/collect_ballades.py` aligns all encodings and writes the offsets (`results/analysis/ballade_encodings.json`).
"Density" is the mean number of notes in each bar, in a window of 4 bars.
The key names come from a key tracker that uses windows of 6 bars. Short tonicizations can show as key areas.

## Common features

| Feature | Op. 23 G minor | Op. 38 F major | Op. 47 A-flat major | Op. 52 F minor |
| --- | --- | --- | --- | --- |
| Bars | 264 | pickup + 203 | 241 | 239 |
| Meter | 4/4 intro, 6/4, 2/2 coda | 6/8 | 6/8 | 6/8 |
| Introduction | 7 bars, Largo, unison from A-flat (N of G minor) | T1 starts at once on one repeated note | none (T1 is the start) | 7 bars, Andante con moto, on V (C major) |
| T1 | G minor waltz-song (bar 8) | F major siciliano (bar 2) | A-flat dialogue (bar 1) | F minor waltz-song (bar 8) |
| T2 | E-flat major (VI), bar 68 | A minor (iii), Presto con fuoco, bar 46 | F major (VI), bar 52 | B-flat major (IV), bar 84 |
| T2 apotheosis | A major and E major, ff, bars 106-125 | T2 in D minor and A minor, bars 140-166 | C-sharp minor, ff 173 | D-flat major, bars 168-194 |
| Coda | Presto con fuoco 2/2, bars 208-264 | Agitato in A minor, bars 167-203 | A-flat apotheosis, bars 213-241 | F minor, bars 211-239, density 37 |
| Loudest marks (ff/fff) | 106, 124, 154, 257, 258 | 46, 68, 110, 135, 164 | 81, 173, 213 | 70-71, 201-202, 223, 231 |
| Melody range | MIDI 26-95 (full piece) | 26-93 | 24-96 | 24-95 |

Rules from this table:

- Use two contrasting themes. T1 is a lyrical theme in a dance meter. T2 is a contrast in a third-related key (VI, III, iii or IV).
- Bring back T2 in a new key, louder, with a fuller texture (an apotheosis).
- Make the reprise shorter than the exposition. Change the order or the key of the themes in the reprise.
- Put the strongest climax in the coda. The coda is the densest section (Op. 52: 37 notes in each bar; Op. 23: fff at bar 258).
- Ballades have more pedal points (7 in 100 bars) and dim7 chords (11 in 100 bars) than the small genres. They have a wide melody range (57 semitones).

## Ballade No. 1 in G minor, Op. 23

| Bars | Section | Key | Texture and marks |
| --- | --- | --- | --- |
| 1-7 | Introduction, Lento (modern editions: Largo), pesante, 4/4 | A-flat (Neapolitan) to the unresolved "question" chord | unison octaves that go up, then a held dissonant chord (no fermata) |
| 8-35 | T1, Moderato, 6/4 | G minor | wide broken chords and sustained bass; density 18; ritenuto at 31 |
| 36-67 | Transition | G minor to F major (V of E-flat) | agitato at 40, sempre più mosso at 45; density 21; calando and smorzando at 63-64 |
| 68-93 | T2, Meno mosso, sotto voce | E-flat major (VI) | wide broken chords; density 10-14; T2 returns exactly at 68 and 76 |
| 94-105 | Development of T1 | A minor | LH running line; density 21 |
| 106-125 | T2 apotheosis | A major (ff at 106), then E major (fff at 124) | bass and chords; density 23-26; climax windows 105-108 and 121-124 |
| 126-165 | Episode (più animato at 126) | E-flat major, waltz-like; F-sharp minor at 152-157 | ff at 154; density 27 |
| 166-193 | T2 in the reprise | E-flat major | wide broken chords |
| 194-207 | T1 in the reprise (shortened) | G minor | the reprise has the themes in the reverse sequence (T2, then T1) |
| 208-264 | Coda, Presto con fuoco, 2/2 | G minor (C minor at 217-221) | ff/fff at 257-258; the end has chromatic scales in octaves and tonic chords |

Notes:

- **Introduction.** The unison line starts on the Neapolitan chord (A-flat). It goes up through two octaves. It stops on a held dissonant chord. Neither the first edition nor the modern edition has a fermata there. Thus the first sound of the piece is a question, not the tonic.
- **Theme transformation.** T2 is soft in E-flat major (density 10). It comes back ff in A major and E major (density 23-26), with the bass and chords pattern in place of wide broken chords.
- **Meter.** The 6/4 bar is two beats of three quarter notes. In T1, the LH has a rest on each main beat and plays short notes on the second and third quarter notes (see `excerpts/ballade-op23-theme.abc`). This off-beat accompaniment gives a hesitant waltz. The coda changes to 2/2 for more drive.
- **Coda.** The coda is a new theme. It does not use T1 or T2. It has a strong rhythm, many chords, a final run in octaves, and loud tonic chords.

## Ballade No. 2 in F major, Op. 38

| Bars | Section | Key | Texture and marks |
| --- | --- | --- | --- |
| 0-45 | T1, Andantino, sotto voce | F major (C major at 18-24, A minor at 33-38) | siciliano rhythm in 6/8; T1 returns exactly at 2, 10, 26; smorzando at 43 |
| 46-81 | T2, Presto con fuoco | A minor (ff 46), G minor at 53-59, ff 68, A-flat minor area at 68-79 | storm: fast sixteenths and octaves; density 26; rallentando at 78 |
| 82-106 | T1, Tempo primo | F major, then A minor, E-flat minor, B major | T1 develops in far keys |
| 107-139 | Development, stretto più mosso | E minor, C major, F major, G minor | ff at 110 and 135; octaves in the LH |
| 140-166 | T2 again, Presto con fuoco | D minor to A minor | density 24-28; ff at 164 |
| 167-195 | Coda, Agitato | A minor (the key signature changes at 167) | density 33 |
| 196-203 | T1 reminiscence, Tempo primo | A minor | pp; slow and thin (density 10) |

Notes:

- **Two-key form.** The piece starts in F major and ends in A minor. The tonic of T2 becomes the final tonic.
- **Contrast of tempo.** Both themes are in 6/8. T1 is slow and soft. T2 is Presto con fuoco and ff. The change of tempo, not a change of meter, gives the contrast.
- **Theme transformation.** At the end, T1 comes back slow and soft, but in the minor key of T2.

## Ballade No. 3 in A-flat major, Op. 47

| Bars | Section | Key | Texture and marks |
| --- | --- | --- | --- |
| 1-51 | T1, Allegretto, mezza voce | A-flat major (C-sharp major colour at 22-25, C major at 30-34) | a dialogue of two voices; bass and chords; T1 returns at 37 and an octave higher at 45 |
| 52-64 | T2, mezza voce | F major (with its dominant C) | a dance theme with repeated notes and an upbeat |
| 65-101 | Episode | F minor and C minor | ff at 81; climax window 81-84 (density 25) |
| 102-115 | T2 again | C major (exact return at 105) | T1 fragments at 102 and 111 |
| 116-145 | Development | E-flat, A-flat, then D-flat (C-sharp) major | wide broken chords; sostenuto at 136 |
| 146-156 | T1 and T2 together | A-flat major | the two themes combine |
| 157-193 | T2 in minor | C-sharp minor (key signature of four sharps at 157); B major at 181-185 | ff at 173; density 24; broken chords |
| 194-212 | Dominant preparation | F minor, G minor areas over E-flat | key signature of A-flat at 194 |
| 213-241 | T1 apotheosis and coda | A-flat major | ff at 213; density 24 |

Notes:

- **Theme transformation.** T2 is a light dance in F major. In the development it becomes dark and dramatic in C-sharp minor.
- **Reprise.** T1 comes back as a loud apotheosis, not as a soft song.

## Ballade No. 4 in F minor, Op. 52

| Bars | Section | Key | Texture and marks |
| --- | --- | --- | --- |
| 1-7 | Introduction, Andante con moto | C major (V of F minor) | a "bell" motif; ritenuto at 6 |
| 8-36 | T1, mezza voce | F minor (the tracker shows B-flat minor and A-flat major, because the theme leans to iv and III) | bass and chords; density 19-21 |
| 37-57 | Episode | F-sharp major and E major areas | octaves; the introduction motif comes back at 35, 43 and 55 |
| 58-75 | T1 variation 1 | F minor area | counterpoint; density 41; ff at 71; climax window 69-72 |
| 76-99 | Transition and T2 | B-flat major (T2 at 84 and 92), E-flat at 95-99 | soft chorale-like theme |
| 100-127 | Development | A minor at 104-107, A-flat at 112-120 | |
| 129-134 | Introduction motif | A major (C-sharp minor at 126-129) | a false reprise in a far key; cadenza at 134 (72 grace notes, fermatas) |
| 135-151 | T1 in the reprise | F minor (B-flat minor colour) | canonic entries |
| 152-167 | T1 variation 2 | F minor area | wide broken chords; density 25-27 |
| 168-194 | T2 apotheosis | D-flat major | wide broken chords; density 33 |
| 195-202 | Build-up | F minor | density 29; fff at 201-202; fermata at 202 |
| 203-210 | Pause before the coda | soft chords on V (C major) | density 6 |
| 211-239 | Coda | F minor | density 37; ff at 223 and 231; climax window 221-224 |

Notes:

- **Variation form inside sonata form.** T1 comes back as variations with more notes each time (density 20, then 41, then 26-31).
- **Pause before the coda.** Very soft chords (density 6) come just before the densest music of the piece (density 37). The contrast makes the coda stronger.

## Meter

- **6/8 and 6/4.** Count two beats in each bar. Each beat has three parts.
  Most frequent beat-1 patterns: six sixteenths (300 bars), quarter and eighth (168), three eighths (160).
- **LH.** Put a bass note on the first part of each beat. Put two chords on the other parts (bass and chords 27%). Or use wide broken chords (24%).
- **Off-beat accompaniment and syncopation.** The analysis found no strict hemiola. Chopin uses an LH off the beat (Op. 23 T1) and syncopated melody notes (Op. 47).
- **Tempo, not meter.** Make contrast with a new tempo in the same meter (Op. 38: Andantino, then Presto con fuoco). Change the meter only for the introduction or the coda (Op. 23: 4/4, 6/4, 2/2).

## Harmonic signatures

- Corpus rates for ballades in 100 bars: applied dominants 34, dim7 10.8, augmented sixths 1.6, pedal points 7.2, chromatic notes 13%.
- Frequent progressions: V7-i, V7-I, I-V7, II7-V (V/V), I7-IV (V/IV).
- Applied-dominant targets: VII 81, V 64, III 60. The many V/VII targets come from sequences by step.
- Key areas: third relations (Op. 23 G minor to E-flat; Op. 47 A-flat to F; Op. 52 F minor to B-flat and D-flat), and far keys in development sections (A major in Op. 23, A-flat minor and B major in Op. 38, C-sharp minor in Op. 47).
- The Neapolitan is a large-scale key, not only a chord (Op. 23 starts on A-flat; Op. 52 has F-sharp major and E major episodes, a semitone from F).

## Figuration

- **Wide broken chords** for lyrical T2 themes and apotheoses (Op. 23 T2; Op. 52 bars 152-194).
- **Bass and chords** for waltz-like T1 themes (Op. 47; Op. 52 T1).
- **Octaves** in both hands for storms and transitions (Op. 38 T2; Op. 52 bars 37-46).
- **Running sixteenths** and **chromatic runs** in octaves for codas (Op. 23 coda, Op. 52 coda).
- **Counterpoint** in variations (Op. 52 bars 58-75).

## Procedure: compose a ballade-like piece

Use this procedure for a condensed ballade of 80 to 120 bars (3 to 4 minutes).
For a full ballade, multiply each section length by about 2.5.

1. **Select the key and two themes.**
   Select a minor home key. Select a T2 key a third away (III or VI).
   Write T1 as a sad waltz-song in 6/8 or 6/4 with an 8-bar antecedent and an 8-bar consequent.
   Write T2 as a slow chorale-like melody with long notes, in a contrast of texture (wide broken chords).
2. **Write the introduction (4 to 8 bars).**
   Start away from the tonic: on the Neapolitan (Op. 23) or on the dominant (Op. 52).
   Use unison octaves or a short motif. End on an unresolved chord with a fermata.
   If you change the meter for the introduction, use `[M:4/4]`, then `[M:6/8]` for T1.
3. **Write the exposition.**
   Use the plan T1 (16 bars) - transition (8 bars) - T2 (16 bars).
   In the transition, sequence the head of T1 over a chromatic bass. End on V7 of the T2 key.
   Change the tempo mark for T2 (meno mosso or sotto voce).
4. **Write the development (12 to 16 bars).**
   Put the head of T1 in octaves in two keys (iv and v are good choices).
   Make the fragments shorter (from 2 bars to 1 bar to half a bar). This is a stretto.
   Put dim7 and V7b9 chords over a dominant pedal. Add a crescendo.
   End with an arpeggio on V7 of the apotheosis key.
5. **Write the T2 apotheosis (8 bars).**
   Put T2 ff in a new major key (V, a third away, or a semitone away).
   Double the melody in octaves. Change the LH to bass octaves and full chords.
   Make the last chord the dominant seventh of the home key.
6. **Write the reprise (8 bars).**
   Bring back T1 in the home key, soft, with more ornaments (fioriture, grace notes, a trill).
   Make it shorter than the first statement. You can also use the reverse sequence (T2, then T1), as in Op. 23.
7. **Write the coda (12 to 20 bars).**
   Change the tempo (Presto con fuoco) and, if you want, the meter (`[M:2/2]`).
   Use a new figure with a strong rhythm. Put the Neapolitan and a German sixth before the last cadences.
   Add a lament bass under full chords at fff. End with a chromatic run in octaves and loud tonic chords.
   As an alternative, put a very soft pause on V before the coda (Op. 52).
8. **Check the plan of the full piece.**
   - The loudest dynamic is in the coda or the apotheosis.
   - The density is highest in the coda.
   - Each theme comes back in a transformed version (new key, new texture, new tempo or new ornaments).
9. **Add the freedom.** Do the recipe and the checklist in `ballade-freedom-and-structure.md`.
10. **Validate.** Run `scripts/check_abc.py`. Do the self-check list in `SKILL.md`.

## Example

`examples/chopin-composer-ballade-in-d-minor.abc` uses this procedure and the freedom recipe (89 bars, about 3 minutes 25 seconds):

| Bars | Section | Key | Model |
| --- | --- | --- | --- |
| 1-4 | Introduction, Largo 4/4, unison octaves from E-flat to a fermata chord | E-flat (N) to V | Op. 23 bars 1-7 |
| 5-20 | T1, Moderato 6/8, sotto voce, bass and two chords | D minor | Op. 52 T1 |
| 21-28 | Transition, agitato (direct join), lament bass D-C#-C-B-Bb-A, then C7; rit. and smorz. into T2 | D minor to F | Op. 23 bars 36-67 |
| 29-44 | T2, meno mosso, wide broken chords; elision at bar 37 | F major (III) | Op. 23 T2 |
| 45-56 | Development: T1 head in octaves (G minor, A minor), stretto over an A pedal, E7 arpeggios; no rit. into the apotheosis | iv, v, V/V | Op. 23 bars 94-105 |
| 57-65 | T2 apotheosis, ff, con forza, octaves and full chords; bar 65 is a free 9/8 bar with a run of 7 and a fermata on A7 | A major (V) | Op. 23 bars 106-125; Op. 38 bar 45 |
| 66-73 | T1 reprise, a tempo, p, fioriture, grace notes, trill | D minor | Op. 52 T1 variations |
| 74-89 | Coda, Presto con fuoco 2/2: i-iv-V7-i, Neapolitan, German sixth, lament bass, fff, riten. and accel., chromatic octaves | D minor | Op. 23 coda (bars 252-259) |
