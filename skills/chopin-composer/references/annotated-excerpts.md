# Annotated excerpts

The files in `excerpts/` are short passages from the NIFC first-edition encodings.
`scripts/extract_excerpts.py` makes them with music21 and xml2abc.
Source: First Editions of Fryderyk Chopin's Music, The Fryderyk Chopin Institute (https://nifc.pl), CC BY 4.0.

Read an excerpt before you write a piece in the same genre. Copy the texture and the rhythm, not the notes.
The xml2abc output uses more than two voices for some passages, and `[I:staff]` lines for notes that cross to the other staff.
For your own pieces, use the simpler two-voice format in `abc-piano.md`.

| File | Bars | What to learn |
| --- | --- | --- |
| `nocturne-op9-2-opening.abc` | 1-4 | 12/8 LH: a bass note, then chords on the other eighths. RH cantabile with turns. I-IM7 colour, V7/ii. |
| `nocturne-op27-2-opening.abc` | 1-6 | LH broken chords that span more than a tenth, under one pedal for each harmony. Melody in thirds and sixths. |
| `nocturne-op48-1-opening.abc` | 1-4 | Minor-key nocturne. LH chords on the off-beats under a slow, declamatory melody. |
| `mazurka-op7-1-opening.abc` | 1-8 | Mazurka rhythm: dotted eighth and sixteenth on beat 1, long note or accent on beat 2 or 3. Bass and chords LH. 2-bar units. |
| `mazurka-op17-4-opening.abc` | 1-12 | A chromatic opening with no clear key. Inner voices go down by semitones. The tonic comes late. |
| `mazurka-op68-3-opening.abc` | 1-8 | Folk colour: RH in parallel thirds, LH drone fifths (F and C), a raised fourth (B natural) in the cadence. |
| `waltz-op64-2-opening.abc` | 1-8 | Waltz LH: bass on beat 1, chords on beats 2 and 3. RH appoggiaturas and chromatic neighbour notes. |
| `waltz-op69-2-opening.abc` | 1-8 | Minor-key waltz. Sad melody with V7/iv and turns near the Neapolitan. |
| `polonaise-op40-1-opening.abc` | 1-4 | Polonaise figure on beat 1 (eighth and two sixteenths). Full chords, octave bass, cadence on beat 2 or 3. |
| `prelude-op28-4-opening.abc` | 1-8 | LH repeated chords. One note of the chord changes by a semitone at a time. A slow melody of two notes on top. |
| `prelude-op28-7-complete.abc` | 1-16 | A complete 16-bar piece: two 8-bar phrases, mazurka rhythm, V7-I with V/ii. |
| `prelude-op28-20-opening.abc` | 1-4 | A chorale in full chords, one chord for each beat. iv-V/V-V and a chromatic bass that goes down. |
| `etude-op10-3-opening.abc` | 1-5 | A cantabile top voice and an accompaniment in the same hand. |
| `ballade-op23-theme.abc` | 8-15 | Ballade T1 in 6/4. The LH has a rest on each main beat and plays on the second and third quarter notes. |

## Three patterns in detail

**Mazurka rhythm (Op. 7 No. 1, bar 1).**
RH: `(Fz/F/ G2 A2 |` in the excerpt. The first beat has a short-long figure, then two quarter notes.
LH: `.F,,2 [F,CE]2 [F,CE]2 |`. A low bass note on beat 1, and a chord on beats 2 and 3.
In the example mazurka, this becomes `E3/2F/ !>!E2 ^D2 |` over `A,,2 [E,A,C]2 [E,A,C]2 |`.

**Folk drone (Op. 68 No. 3, bars 1-2).**
LH: `[F,C]>[F,C] [F,C]2 [F,C]2 |`. An open fifth on the tonic, repeated in the RH rhythm.
The example mazurka uses `[F,,C,]2 [F,,C,]2 [F,,C,]2 |` under a Lydian melody in its B section.

**Off-beat waltz accompaniment (Op. 23, bars 9-10).**
LH: `z2 .G,,2 .G,,2 z2 .B,2 .B,2 |` with chords in the other staff: `z2 (.[B,D]2 .[B,D]2) z2 (.[DG]2 .[DG]2) |`.
The rest on each main beat makes the melody float above the accompaniment.
