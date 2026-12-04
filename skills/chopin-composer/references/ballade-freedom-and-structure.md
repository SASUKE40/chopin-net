# Ballades: structure and freedom

This file tells how Chopin builds the large form of a Ballade and where he writes free time, free meter and free harmony.
Use it with `ballades.md` (section maps and themes) when you compose a ballade.

All bar numbers are modern bar numbers (Henle and PWM numbers). Op. 38 starts with a pickup bar 0.
The numbers come from these scripts:

- `scripts/collect_ballades.py`: collects all encodings and aligns their bar numbers (output `results/analysis/ballade_encodings.json` and `ballade_bar_map.json`).
- `scripts/analyze_ballade_freedom.py`: structure and freedom analysis (output `results/analysis/ballade_freedom.json`).

## Sources and bar numbers

The analysis uses 38 encodings of the four Ballades and 38 recorded performances from ASAP.

| Ballade | Bars | Full encodings | Bar offsets in other encodings |
| --- | --- | --- | --- |
| Op. 23, G minor | 1-264 | NIFC (two first editions), ASAP, mac-marg, Mutopia MIDI, Noctave, musetrainer, 8 PDMX files | musetrainer and 6 PDMX files merge the free bars 247-249 into one bar. From bar 250, subtract 2 from the modern number. |
| Op. 38, F major | 0-203 | NIFC (two first editions), ASAP, mac-marg, PDMX | mac-marg and PDMX split the fermata bar 45 into two bars. From bar 46, add 1 to the modern number. |
| Op. 47, A-flat major | 1-241 | NIFC Schlesinger, ASAP, mac-marg, PDMX | The NIFC Breitkopf first edition has one bar less near bar 137. From bar 138, subtract 1 from the modern number. |
| Op. 52, F minor | 1-239 | NIFC (two first editions), Mutopia MIDI, PDMX | ASAP, mac-marg and one PDMX file split the cadenza bar 134 into three bars. From bar 135, add 3 to the modern number. |

Two PDMX files of Op. 23 are fragments (100 and 120 bars). The GTTM file of Op. 23 is a 10-bar melody excerpt (bars 106-115).
The performance data has 18 performances of Op. 23, 5 of Op. 38, 3 of Op. 47 and 12 of Op. 52.

In this file, these terms have these meanings:

- **Tempo ratio**: the median performed speed of a section, divided by the median speed of the full piece. A value more than 1 is faster.
- **Bar ratio**: the median performed time of a bar, divided by the median bar time of its section. A value more than 1 is slower.
- **Rubato**: the spread (standard deviation) of the bar ratios in a section.
- **Density**: the mean number of notes in each bar.

## Structure

### Section maps with proportions

Each table gives the share of the bars, the median performed time, and the tempo ratio.

**Op. 23** (264 bars, median 8 min 42 s)

| Bars | Section | Share | Time | Tempo ratio | Density |
| --- | --- | --- | --- | --- | --- |
| 1-7 | Introduction, Lento, 4/4 | 0.03 | 33 s | 0.24 | 10.7 |
| 8-35 | T1, Moderato, 6/4, G minor | 0.11 | 84 s | 0.61 | 18.8 |
| 36-67 | Transition, agitato, sempre più mosso | 0.12 | 54 s | 1.36 | 19.7 |
| 68-93 | T2, Meno mosso, sotto voce, E-flat major | 0.10 | 68 s | 0.69 | 13.0 |
| 94-105 | T1 development, A minor | 0.04 | 31 s | 0.70 | 21.2 |
| 106-125 | T2 apotheosis, A major (ff), E major (fff at 124) | 0.08 | 33 s | 1.10 | 24.9 |
| 126-165 | Episode, più animato, E-flat major | 0.15 | 46 s | 1.56 | 20.4 |
| 166-193 | T2 reprise, E-flat major, con forza at 180 | 0.11 | 57 s | 0.99 | 20.5 |
| 194-207 | T1 reprise, Meno mosso, G minor | 0.05 | 40 s | 0.61 | 23.4 |
| 208-264 | Coda, Presto con fuoco, 2/2 | 0.22 | 74 s | 1.27 | 19.9 |

**Op. 38** (pickup + 203 bars, median 7 min 4 s)

| Bars | Section | Share | Time | Tempo ratio | Density |
| --- | --- | --- | --- | --- | --- |
| 0-45 | T1, Andantino, sotto voce, F major | 0.23 | 126 s | 0.69 | 15.9 |
| 46-81 | T2, Presto con fuoco, A minor | 0.18 | 49 s | 1.43 | 21.8 |
| 82-106 | T1 in far keys, Tempo primo | 0.12 | 62 s | 0.73 | 12.8 |
| 107-139 | Development, stretto più mosso | 0.16 | 67 s | 0.91 | 16.5 |
| 140-166 | T2 return, Presto con fuoco | 0.13 | 36 s | 1.40 | 25.6 |
| 167-195 | Coda, Agitato, A minor | 0.14 | 43 s | 1.24 | 33.4 |
| 196-203 | T1 reminiscence, Tempo primo, A minor | 0.04 | 27 s | 0.51 | 9.6 |

**Op. 47** (241 bars, median 6 min 59 s)

| Bars | Section | Share | Time | Tempo ratio | Density |
| --- | --- | --- | --- | --- | --- |
| 1-51 | T1, Allegretto, A-flat major | 0.21 | 110 s | 0.84 | 15.6 |
| 52-64 | T2, F major | 0.05 | 24 s | 0.97 | 13.9 |
| 65-102 | Episode, F minor (ff at 81) | 0.16 | 67 s | 0.97 | 18.3 |
| 103-115 | T2 in C major | 0.05 | 25 s | 0.90 | 13.7 |
| 116-145 | Development, sostenuto at 136 | 0.12 | 50 s | 1.07 | 17.5 |
| 146-156 | T1 and T2 together | 0.05 | 20 s | 0.90 | 14.9 |
| 157-193 | T2 in C-sharp minor (ff at 173) | 0.15 | 55 s | 1.14 | 23.8 |
| 194-212 | Dominant preparation | 0.08 | 28 s | 1.18 | 23.9 |
| 213-241 | T1 apotheosis (ff) and coda | 0.12 | 39 s | 1.25 | 23.9 |

**Op. 52** (239 bars, median 10 min 41 s)

| Bars | Section | Share | Time | Tempo ratio | Density |
| --- | --- | --- | --- | --- | --- |
| 1-7 | Introduction, Andante con moto, on V | 0.03 | 29 s | 0.67 | 32.7 |
| 8-36 | T1, mezza voce, F minor | 0.12 | 95 s | 0.77 | 19.7 |
| 37-57 | Episode, F-sharp major and E major areas | 0.09 | 61 s | 0.92 | 19.2 |
| 58-71 | T1 variation 1, counterpoint (ff at 70-71) | 0.06 | 37 s | 0.99 | 41.3 |
| 72-83 | Transition | 0.05 | 24 s | 1.37 | 21.9 |
| 84-99 | T2, B-flat major | 0.07 | 47 s | 0.91 | 18.2 |
| 100-128 | Development | 0.12 | 63 s | 1.12 | 25.7 |
| 129-134 | Introduction motif in A major, cadenza at 134 | 0.03 | 25 s | 0.63 | 34.3 |
| 135-151 | T1 reprise, canonic | 0.07 | 51 s | 0.82 | 17.1 |
| 152-167 | T1 variation 2, fioriture | 0.07 | 34 s | 1.09 | 25.8 |
| 168-194 | T2 apotheosis, D-flat major | 0.11 | 57 s | 1.18 | 30.8 |
| 195-202 | Build-up (fff at 201-202, fermata at 202) | 0.03 | 17 s | 1.41 | 29.1 |
| 203-210 | Pause before the coda, pp chords on V | 0.03 | 20 s | 1.07 | 5.9 |
| 211-239 | Coda, F minor (ff at 223 and 231) | 0.12 | 56 s | 1.17 | 36.6 |

The density of the Op. 52 introduction is high because each bar has many repeated notes. The texture is thin.

### Golden section and climax

| Ballade | Golden section by bars | Golden section by time | First climax | Main climax |
| --- | --- | --- | --- | --- |
| Op. 23 | bar 164: T2 reprise starts at 166 | bar 142 (episode) | fff at 124 (0.47 of the bars) | fff at 258 (0.97) |
| Op. 38 | bar 126 (development) | bar 115: T1 comes back (Tempo primo) | ff at 46 and 68 (0.23, 0.33) | ff at 164-168 (0.82); densest bars at 188 |
| Op. 47 | bar 150: T1 and T2 together | bar 136: sostenuto, T1 comes back | ff at 81 (0.33) | ff at 213 (0.88); ff at 173 (0.71) |
| Op. 52 | bar 149 (T1 reprise) | bar 135: T1 reprise starts | ff at 70-71 (0.29) | fff at 201-202 (0.84); ff at 223-231 |

Rules from this table:

- The reprise or a clear return of T1 starts near 0.6 of the performed time (Op. 38, Op. 47, Op. 52). In Op. 23, the T2 reprise starts at 0.63 of the bars.
- Put a first climax at 0.25 to 0.5 of the piece. Put the main climax at 0.8 to 0.97 of the piece.
- The first climax is in the exposition or in the first T2 apotheosis. The main climax is in the last T2 apotheosis, the build-up, or the coda.

### Departures from sonata form

- **Mirror reprise (Op. 23).** The reprise brings back T2 first (166), then T1 (194). T1 comes back for only 14 bars.
- **Short development (Op. 23).** The development is 12 bars of T1 in A minor (94-105). The real tension comes from the T2 apotheosis (106-125) and the episode (126-165).
- **Two-key scheme (Op. 38).** The piece starts in F major and ends in A minor, the key of T2. T1 never comes back in F major. At the end, T1 comes back in A minor (196-203).
- **Contrast of tempo, not of key area only (Op. 38).** T2 is Presto con fuoco at a tempo ratio of 1.43. T1 has a tempo ratio of 0.69.
- **Themes together (Op. 47).** T1 and T2 sound together at 146-156. T2 changes from a light dance in F major (52) to a storm in C-sharp minor (157-193).
- **Reprise as apotheosis (Op. 47).** T1 comes back ff at 213, not as a soft song.
- **Variation reprise (Op. 52).** T1 comes back as variations: counterpoint at 58 (density 41), canon at 135, fioriture at 152.
- **False reprise (Op. 52).** The introduction motif comes back in A major at 129. A cadenza (134) leads to the real T1 reprise in F minor (135).
- **Coda as the goal.** Each coda is the densest or the loudest part: Op. 23 fff at 258, Op. 38 density 33.4, Op. 52 density 36.6.

### T1 and T2 transformation

| Ballade | Theme | First statement | Transformed statement | Change |
| --- | --- | --- | --- | --- |
| Op. 23 | T2 | 68: E-flat major, sotto voce, density 13, MIDI 34-89 | 106: A major ff, density 25, MIDI 28-95 | key, dynamics, texture (bass octaves and chords), register |
| Op. 23 | T1 | 8: G minor, LH off the beat in 54% of the bars | 94: A minor, LH off the beat in all bars; 194: sotto voce, then "il più forte possibile" at 206 | key, density (19 to 23) |
| Op. 38 | T1 | 0: F major, pp, tempo ratio 0.69 | 196: A minor, pp, tempo ratio 0.51 | mode, slower tempo, thinner texture (density 10) |
| Op. 38 | T2 | 46: A minor, Presto, density 22 | 140: Presto, density 26 | density, keys of the sequences |
| Op. 47 | T2 | 52: F major, density 14, tempo ratio 0.97 | 157: C-sharp minor, density 24, tempo ratio 1.14, ff at 173 | mode, density, dynamics |
| Op. 47 | T1 | 1: A-flat major, two-voice dialogue | 213: A-flat major ff, density 24 | dynamics, texture |
| Op. 52 | T1 | 8: F minor, density 20 | 58: density 41; 135: canon; 152: fioriture in groups of 7, 8 and 10 | counterpoint, ornament |
| Op. 52 | T2 | 84: B-flat major, density 18 | 168: D-flat major, density 31, tempo ratio 1.18 | key, density, register (MIDI 30-94) |

Rules from this table:

- Change at least two items when a theme comes back: the key, the mode, the texture, the register or the tempo.
- A lyrical T2 becomes loud and dense. Its density increases by 1.7 to 1.9 times (Op. 23, Op. 47, Op. 52).
- A theme can also become slower and thinner (Op. 38 T1 at the end). Use this change for a tragic end.

### Key schemes and section joins

| Ballade | Key scheme |
| --- | --- |
| Op. 23 | G minor - E-flat major (VI) - A minor - A major and E major - E-flat major - G minor |
| Op. 38 | F major - A minor (iii) - far keys - A minor |
| Op. 47 | A-flat major - F major (VI) - F minor - C major - D-flat major - C-sharp minor - A-flat major |
| Op. 52 | F minor (start on V) - F-sharp major and E major - B-flat major (IV) - A major - D-flat major (VI) - F minor |

Chopin uses three types of join:

1. **Dominant join.** A V7 of the new key goes to its tonic. Examples: Op. 23 bar 208 (V7 to i, Presto con fuoco), Op. 47 bars 103 and 157, Op. 52 bar 58 (V7 to VI, a deceptive join).
2. **Direct join.** The new key starts without a modulation. Examples: Op. 38 bar 46 (F major I6, then A minor at once), Op. 52 bar 37 (B-flat minor, then F-sharp major), Op. 47 bar 116 (C major, then A-flat major).
3. **Pause join.** A fermata, a held chord or a cadenza stops the time. Examples: Op. 38 bar 45 (fermata and 8 grace notes), Op. 52 bar 7 (ritenuto and fermata), bar 134 (cadenza), bar 202 (fermata after fff).

## Freedom

### Phrase irregularity

The phrase lengths below come from the performances. A phrase ends where the pianists make a bar longer (bar ratio of 1.12 or more).

| Section | Phrase lengths in bars |
| --- | --- |
| Op. 23 introduction | 7 |
| Op. 23 T1 (8-35) | 5, 4, 4, 13, 2 |
| Op. 23 T2 (68-93) | 14, 12 |
| Op. 38 T2 (46-81) | 8, 8, 7, 9, 4 |
| Op. 47 T1 (1-51) | 2, 2, 2, 2, 6, 19, 3, 2, 2, 7, 2, 2 |
| Op. 52 introduction | 7 |
| Op. 52 T1 (8-36) | 15, 14 |
| Op. 52 T2 (84-99) | 14, 2 |

Rules from this table:

- Both introductions have 7 bars, not 8.
- The themes start with regular units (4 bars in Op. 23, 2-bar question and answer in Op. 47). Then a long extension follows (Op. 23 bars 21-33, Op. 47 bars 15-33).
- Use phrases of 14 or 15 bars in place of 16 (Op. 52 T1 and T2). Remove one bar with an elision, or add one bar.
- In the measured sections, only 17% to 64% of the phrases have 2, 4, 8 or 16 bars.

### Metric freedom

Chopin keeps the written meter. He changes the meter only in Op. 23: 4/4 for the introduction, 6/4 at bar 8, 2/2 at bar 208.

| Device | Where | Evidence |
| --- | --- | --- |
| Off-beat accompaniment | Op. 23 T1 | The LH has no note on the main beats in 54% of the T1 bars, in all bars of the development (94-105), and in 86% of the T1 reprise. |
| Syncopation | Op. 47 | A top-line note starts off the beat and continues over the beat in 24% of the episode bars and 21% of the dominant preparation. |
| Triplets against duplets | Op. 23 T2 (75-89, 179-187), Op. 52 (157-183) | One hand has triplets. The other hand has normal values. |
| Duplets in compound meter | Op. 23 bars 112 and 179 | 4 notes in the time of 6. |
| Irregular groups | Op. 23 bar 33 (18 in the time of 12), 170-172 (5 in the time of 3), 207 (5 in the time of 4) | fioriture in the melody |
| Long runs in the coda | Op. 23 bars 246-255 | 13 in the time of 8, 17 in the time of 16, 22 in the time of 16, 21 in the time of 16, 28 in the time of 16 |
| Fioriture in a variation | Op. 52 bars 152-155 | 8 in the time of 12, 7 in the time of 4, 10 in the time of 6 |
| One irregular group | Op. 47 bar 14 | 10 in the time of 8 |

The analysis found no strict hemiola (three equal values of two eighths in one 6/8 bar) in the four Ballades.
The metric freedom comes from off-beat accompaniment, syncopation and irregular groups, not from hemiola.

### Notated tempo freedom

| Ballade | Tempo words in the first edition |
| --- | --- |
| Op. 23 | ritenuto 31, 66, 191, 252, 256, 258; agitato 40; sempre più mosso 45; calando 63; smorz. 64; rallentando 92, 192; più animato 126; Meno mosso 67, 194; Presto con fuoco 208; accel. 253, 257, 259 |
| Op. 38 | smorzando 43; Presto con fuoco 46, 140; rallentando 78; Tempo primo 82, 115, 196; stretto più mosso 107, 132; ritenuto 114, 119; accel. 139; Agitato 167 |
| Op. 47 | Allegretto 1; sostenuto 136; smorz. 187; sotto voce 189; stretto 227; più mosso 231 |
| Op. 52 | ritenuto 6, 70, 78, 107; accel. 74, 163, 227; ritardando 97; a tempo 99, 135; rallent. 134; stretto 198; "accel. sin al Fine" 227 |

Rules from this table:

- Put ritenuto, rallentando and smorzando in the last 4 bars of a section (13 of 21 marks).
- Put stretto, più mosso and accel. inside transitions and developments, or before the coda.
- Put "a tempo" or "Tempo primo" on the first bar of the next section.
- About half of the tempo words (29 of 56) are in the last 4 bars or the first 2 bars of a section. These bars are only about a quarter of the piece.
- Op. 47 has almost no tempo words. Its freedom is in the performance, not in the score.
- Mid-piece fermatas are rare: Op. 38 bars 45 and 87, Op. 52 bars 7, 134 and 202. Four of these five fermatas are at section joins.
- The Op. 23 coda alternates ritenuto and accel. three times (252-259). This stop-and-go pattern comes just before the last run.

### Performed tempo freedom

| Section role | Tempo ratio (median) | Rubato (median) | Freedom marks in 10 bars |
| --- | --- | --- | --- |
| Introduction | 0.63 | 0.13 | 2.9 |
| T1 | 0.77 | 0.15 | 0.7 |
| Transition | 1.36 | 0.36 | 1.9 |
| T2 | 0.94 | 0.20 | 0.5 |
| Development | 0.90 | 0.20 | 0.8 |
| Apotheosis | 1.14 | 0.14 | 0.3 |
| Episode | 0.97 | 0.15 | 0.3 |
| Reprise | 0.99 | 0.18 | 1.4 |
| Coda | 1.24 | 0.20 | 1.7 |

"Freedom marks" are tempo words, fermatas, irregular groups and runs of 4 or more grace notes.

The slowest bars are at section joins:

| Bar | Bar ratio | Context |
| --- | --- | --- |
| Op. 23 bar 256 | 5.99 | ritenuto, then accelerando, in the coda |
| Op. 23 bar 67 | 3.15 | ritenuto, Meno mosso: into T2 |
| Op. 23 bar 193 | 2.74 | rallentando, Meno mosso: into the T1 reprise |
| Op. 38 bar 45 | 3.86 | fermata: into T2 |
| Op. 52 bar 202 | 3.39 | fermata after fff: into the pause before the coda |
| Op. 52 bar 128 | 2.06 | into the false reprise |
| Op. 52 bar 99 | 1.98 | end of T2 |

The pianists slow down before a soft section. They do not slow down before a loud section:

- Into a lyrical section, the last bar has a bar ratio of 2.7 to 3.9 (Op. 23 bars 67 and 193, Op. 38 bar 45, Op. 52 bar 202).
- Into an apotheosis or a storm, the last bar has a bar ratio of 0.69 to 0.93 (Op. 23 bars 105 and 125, Op. 38 bars 106 and 139, Op. 52 bars 167, 194 and 210).

### Cadenza, recitative and runs

- **Recitative introduction (Op. 23 bars 1-7).** Unison octaves at a tempo ratio of 0.24. The introduction ends on a held dissonant chord. Neither edition has a fermata there.
- **Cadenza (Op. 52 bar 134).** One bar has 72 grace notes and 4 fermatas, with "dolciss." and "rallent.". "A tempo" starts the reprise at 135.
- **Fermata bar (Op. 38 bar 45).** The bar has 8 grace notes and a fermata. It is the only pause between T1 and the Presto con fuoco.
- **Fioriture inside themes.** Op. 23 bar 33 (18 notes), Op. 52 bars 152-155, Op. 47 bars 118 and 122 (7 grace notes each).
- **Coda runs.** Op. 23 bars 246-255. The runs have irregular groups of 13 to 28 notes.

### Harmonic freedom

- **Late tonic.** The first root-position tonic is at bar 9 in Op. 23 (after an introduction on A-flat, the Neapolitan), at bar 8 in Op. 47, and at bar 8 in Op. 52 (after an introduction on V).
- **Opening away from the tonic.** Op. 52 starts on C major (V). The join at bar 8 goes from C major to the iv chord of F minor.
- **Deceptive join.** Op. 52 bar 58: V7 of F minor goes to the VI chord at the start of variation 1.
- **Dominant held over a join.** Op. 47 bar 213: the V7 continues into the apotheosis. Op. 23 bar 208: the coda starts on V7 to i.
- **Two-key end.** Op. 38 ends in A minor, not in F major.
- **Far keys a semitone away.** Op. 52 has F-sharp major and E major episodes (37-57). Op. 23 has A major and E major in the apotheosis.
- **Chromatic bass.** Op. 38 coda (176-182): two chromatic bass lines that go down five steps.

The chord labels come from a heuristic chord labeller. Use them as a guide, not as exact analysis.

### Texture and register

- **Density curve.** The lyrical themes have 13 to 20 notes in each bar. Apotheoses and codas have 24 to 37. The Op. 52 variation 1 has 41.
- **Contrast before the coda.** Op. 52 has 5.9 notes in each bar at 203-210, then 36.6 in the coda.
- **Register.** T1 of Op. 38 uses MIDI 36-77. The storms and codas extend this range to MIDI 26-93. Op. 23 opens the full range (MIDI 28-95) only at the T2 apotheosis.

### Dynamics

- The range is pp to fff in Op. 23 and Op. 52, and pp to ff in Op. 38 and Op. 47.
- Op. 23 has fff only at bar 124 (first climax) and bar 258 (main climax).
- Put pp at the start of lyrical sections (Op. 23 bar 82, Op. 38 bar 82, Op. 52 bar 38).
- Put a pp section just before the coda (Op. 52 bar 203), or a sudden p in the coda (Op. 23 bar 256, Op. 52 bar 227).

## Where Chopin is strict and where he is free

- **Strict:** the first statement of each theme, the apotheoses and the episodes. These sections have 0.3 to 0.7 freedom marks in 10 bars.
- **Free:** the introductions, transitions, reprises and codas. These sections have 1.4 to 2.9 freedom marks in 10 bars.
- **Free at joins:** about half of the tempo words are in the last 4 bars or the first 2 bars of a section.
- **Inside a strict section,** the freedom is in the performance. The rubato of themes is 0.15 to 0.20.

Rule of thumb: keep 80% of the bars strict and 20% free. Put most of the free bars at section joins.
Write the theme in strict time and make its end free. Write a storm or an apotheosis in strict time and push forward into it.

## Recipe: a ballade with Chopin's freedom

Use this recipe with the procedure in `ballades.md`. The shares are shares of all bars.

1. **Plan the proportions.**
   - Introduction: 3% of the bars. Use 7 bars in a full ballade, or 3 to 5 bars in a short one.
   - T1: 11% to 23%. T2: 5% to 10%.
   - Development, episode and apotheosis: 35% to 45% together.
   - Reprise: 5% to 12%. Coda: 12% to 22%.
2. **Put the reprise near 0.6 of the piece.** For a 120-bar ballade, start the reprise near bar 72.
3. **Put two climaxes.** Put a first climax at 0.25 to 0.5 (for example, the T2 apotheosis). Put the main climax at 0.8 to 0.97.
4. **Write each theme strictly, with one irregular phrase.** Use a 7-bar introduction, or a 14-bar or 15-bar theme, or a long extension.
5. **Select a join type for each section join.** Use a dominant join, a direct join or a pause join. Use at least one of each type.
6. **Put the tempo words at the joins.**
   - Put "rit." or "smorz." in the last 2 to 4 bars before a soft section.
   - Put "a tempo" or "Tempo primo" on the first bar of the next section.
   - Put "stretto" or "accel." before a loud section.
7. **Put one improvisatory passage before the reprise or the coda.** Use a cadenza bar, a fermata bar with grace notes, or a recitative in unison octaves.
8. **Transform the themes.** Change at least two items at each return (key, mode, texture, register, tempo).
   Also change the melody surface: keep the beat pitches, give each bar a new rhythm, and add notes (recipe B in `free-melody.md`).
9. **Make the density curve.** Use 13 to 20 notes in each bar for themes and 24 to 37 for apotheoses and the coda. Put a thin pause (about 6 notes in each bar) before a dense coda.
   - To make an octave melody denser, add one chord note between the two octave notes, for example `[EGe]`.
   - Keep the range in MIDI 33 to 96 (A1 to C7, `A,,,` to `c''`). The validator shows the range on its `info:` line.
10. **Put the dynamics.** Use pp for lyrical starts, ff or fff only at the two climaxes, and a sudden p inside the coda.

## ABC freedom markers for the renderer

`scripts/perform/perform.py` reads these markers. Use them to write the freedom into the ABC.

| Freedom | ABC | Effect in `perform.py` | Model |
| --- | --- | --- | --- |
| Section join | `\|\|` at the end of the section | a longer breath; the last tempo word stops here | pause, dominant and soft joins |
| Key or meter change | `[K:E]` or `[M:9/8]` | the same breath as `\|\|` | all inline changes |
| Slower to the join | `"^rit."`, `"^rall."`, `"^smorz."`, `"^calando"` | the tempo becomes gradually slower until the next tempo word or `\|\|` | Op. 23 bars 63-66 |
| Short hold | `"^riten."` or `"^ten."` | slower for one bar | Op. 52 bar 56 |
| Half effect | `"^poco rit."` | half of the rit. effect | Op. 23 bar 258 |
| Faster | `"^accel."`, `"^stretto"`, `"^più mosso"` | the tempo becomes gradually faster | Op. 38 bar 107 |
| Restless | `"^agitato"` | a little faster, without acceleration | Op. 23 bar 40 |
| Back to tempo | `"^a tempo"`, `"^Tempo primo"` | stops the effect of the last tempo word | Op. 52 bar 135 |
| New tempo | `[Q:3/8=96] "^Presto con fuoco"` in both voices | a new base tempo | Op. 38 bar 46 |
| Pause | `!fermata!` on a note or a chord (in both voices) | holds about 1.9 times the length, then a short breath | Op. 52 bar 202 |
| Fioritura | `(7:6:7d/c/B/A/G/F/E/` | the run starts broad and gets faster; the bass stays steady | Op. 52 bars 152-155 |
| Grace notes | `{/c}B` or `{dcB}A` | played on the beat | Op. 47 bar 118 |
| Cadenza bar | `[M:9/8]` for one bar, runs in tuplets, `!fermata!` on the last note, then `[M:6/8]` | a long free bar | Op. 52 bar 134 |
| Soft pedal | `"^sotto voce"` or `"^una corda"` | una corda down | Op. 23 bar 67 |

Obey these rules:

- Write tuplets with all three numbers: `(p:q:r`. In 6/8, `(7` means 7 in the time of 3, not 7 in the time of 6.
- Use only one digit for each tuplet number. The site renderer (abcjs 6.7.3) does not read `(11:6:11`, so the validator stops it. Divide a long run into tuplets with one digit, for example `(6:3:6` and `(5:3:5` for 11 notes in 6 eighths. `perform.py` plays adjacent fast tuplets as one fioritura.
- Put `||` at each pause join, dominant join and join into a soft section. Then the renderer stops the old tempo word and adds a breath.
- Do not put `||` at a join into a loud section. A breath stops the push. Use "stretto" or "accel." in the last 2 bars and no bar line change.
- Know that each `[K:]` or `[M:]` change also adds a breath. For a short key area at a push join, keep the old key signature and write accidentals. Use `[K:]` for long sections.
- Put the tempo word above the RH voice (`"^rit."`). Put the same inline field (`[Q:]`, `[M:]`) in both voices.
- Put a fermata in both voices on the same beat. Otherwise the hands do not stay together.
- Use "Meno mosso" with a `[Q:]` change. Without `[Q:]`, the renderer makes only a small change.

## Checklist

- [ ] The introduction does not start on the tonic chord. It has an odd number of bars or ends on an unresolved chord.
- [ ] Each theme has at least one irregular phrase (7, 14 or 15 bars, or an extension).
- [ ] The reprise starts near 0.6 of the piece.
- [ ] The piece has a first climax at 0.25 to 0.5 and a main climax at 0.8 to 0.97.
- [ ] Each theme comes back with at least two changes (key, mode, texture, register, tempo).
- [ ] The section joins use at least two join types (dominant, direct, pause).
- [ ] Each join into a soft section has "rit.", "smorz." or a fermata. The next section has "a tempo" or a new `[Q:]`.
- [ ] Each join into a loud section has no rit. and no `||`. It has "stretto", "accel." or a direct start.
- [ ] The range is in MIDI 33 to 96.
- [ ] The melody passes the checklist in `free-melody.md`. Each theme return has new bar rhythms and more notes.
- [ ] The left hand passes the checklist in `free-left-hand.md`. Middle melodies are only in T1 variations, the development, the T2 apotheosis and the coda.
- [ ] The harmony passes the checklist in `harmonic-surprise.md`. Most surprising changes are at joins, in the development and in the coda.
- [ ] One cadenza, fermata bar or recitative comes before the reprise or the coda.
- [ ] The piece has at least two irregular groups (5, 7 or 9 notes), and all tuplets use `(p:q:r` with one digit for each number.
- [ ] About 80% of the bars have no freedom marks. The free bars are mostly at joins.
- [ ] The density is highest in the coda or the last apotheosis.
- [ ] ff or fff occurs only at the climaxes.
