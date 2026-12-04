# Harmonic recipes

Two sources give the numbers in this file:

- **DCML**: expert Roman-numeral labels for 55 mazurkas (5089 bars), from `scripts/analyze_dcml.py`. Use these numbers for cadences, augmented sixths and modulations.
- **Corpus**: a heuristic chord labeller on 190 works, from `scripts/analyze_corpus.py`. Use these numbers to compare genres.

Each ABC example is in A minor or C major, with `L:1/8` in 3/4, unless the text gives a different key.

## Frequent progressions

DCML (mazurkas): V7-I 504, V-V7 301, V7-i 230, I-V7 194, I-IV 107, V7-V 106, I-V 98, V7/V-V 93, i-V7 75, IV-I 72.
Corpus (all genres): V7-I 1710, I-V7 807, V7-i 672, V-V7 652, V-I 465, I-vi7 453, I-V 437, vi7-I 358.

Rules from these numbers:

- Make the dominant seventh the main tension chord. Move V to V7 inside one bar (the seventh enters as a passing note).
- Use vi7 and the major seventh on I (IM7) as colour chords in major keys.
- In minor keys, use VI and VIM7 before the cadence (VIM7-i is frequent in etudes).

## Applied (secondary) dominants

DCML: 44.9 applied chords in 100 bars. Targets: V 742, III 280, v 174, vi 170, ii 144, iii 136, IV 134, iv 106.
Corpus: 37 in 100 bars (nocturnes 52, preludes 29).

- Put V7/V before the cadential V. Put V7/III to move to the relative major.
- Make chains of applied dominants (V7/ii - V7/V - V7 - I) for a chromatic sequence.
- Use V7/iv (a I7 chord) after the tonic at the start of a second phrase.
- ABC (A minor, V7/iv to iv): LH `^C,2 [E,G,A,]2 [E,G,A,]2 | D,2 [F,A,D]2 [F,A,D]2 |`.

## Diminished seventh chords

DCML: 6.3 in 100 bars. Corpus: 7.8 (etudes and sonatas 12.3, ballades 10.8, waltzes 4.5).

- Use vii o7/V before V, and vii o7 over a tonic or dominant pedal.
- At a climax, put several dim7 chords in a sequence by minor thirds, or arpeggiate one dim7 over the full keyboard.
- ABC (D minor, D-sharp dim7 to E7, as vii o7/V of A): `^D/^F/A/c/ ^d/^f/a/c'/ ^d'/c'/a/^f/ | E/^G/=B/d/ e/^g/=b/d'/ e'2 |`.

## Neapolitan sixth

DCML: 1.7 in 100 bars. Corpus: 1.4 (preludes 2.5, nocturnes 2.7, etudes 2.3).

- Put bII6 (first inversion: the fourth degree in the bass) before V or before the cadential 6/4 chord.
- In minor keys, the Neapolitan is the major triad on the lowered second degree (A minor: B-flat, D, F).
- ABC (A minor, N6 - V7 - i): LH `[D,F,_B,]2 E,,2 [^G,B,D]2 | A,,2 [E,A,C]2 z2 |`, RH `d3/2c/ B2 ^G2 | A4 z2 |`.
- Large forms can use the Neapolitan key as a key area. The Ballade Op. 23 introduction starts on A-flat, the Neapolitan of G minor.

## Augmented sixth chords

DCML: 2.0 in 100 bars. The heuristic labeller finds only 0.9 in the same pieces, so use the DCML rate.

- Put the lowered sixth degree in the bass. Put the raised fourth degree in an upper voice. Both move out by a semitone to the dominant octave.
- Italian (bVI, I, #IV), French (adds II), German (adds bIII). Chopin uses the German sixth most often before a cadential 6/4.
- ABC (D minor, German sixth to V): LH `_B,,2 [D,F,^G,]2 _B,,2 [D,F,^G,]2 | A,,2 [E,A,^C]2 A,,2 [E,A,^C]2 |` in 2/2.

## Chromatic voice leading

- **Lament bass.** Move the bass down by semitones from the tonic to the dominant (D, C-sharp, C, B, B-flat, A).
  Put a chord on each bass note: i, V6/5, V4/2 of iv, iv6 or vii o7, iv6 or N, V.
- **Chromatic inner voices.** Keep the outer voices on common notes. Move one inner voice by semitones (Prelude Op. 28 No. 4: the LH chords change one note at a time).
- **Chromatic neighbours in the melody.** Use the raised fourth degree as a lower neighbour to the fifth (A minor: E, D-sharp, E).
  About 10% of all notes are chromatic (13% in ballades and sonatas).

## Pedal points

Corpus: 2.4 in 100 bars (ballades 7.2, etudes and polonaises 3.1, waltzes 0.7).

- Put a tonic pedal under the first phrase of a nocturne or a coda.
- Put a dominant pedal before a reprise, with dim7 and V7b9 chords over the pedal.
- Put a drone fifth (tonic and fifth) in the bass for the folk colour of a mazurka trio.

## Cadences

DCML cadences: PAC 212, HC 64, IAC 56, plagal 8, evaded 3, deceptive 1. These are 4.2 PAC, 1.3 HC and 1.1 IAC in 100 bars.

- **PAC.** End each section with V7-I and the tonic in the melody. In a mazurka, put the final tonic on beat 2 (a feminine ending) or on beat 1 with an appoggiatura.
- **HC.** End an antecedent phrase on V, often after V/V or a German sixth.
- **IAC.** End a middle phrase with the third or fifth in the melody.
- **Evaded and deceptive cadences.** Use them to make a phrase longer by 2 or 4 bars. A deceptive V-VI before the last cadence is a good way to start a coda.
- **Cadential 6/4.** Put I6/4 - V7 - I before the main cadences of large forms.

## Key areas

Corpus key-area targets: III 150, V 146, vi 94, v 80, IV 79, iv 74, VII 60.
DCML local keys (mazurkas): III 12, IV 11, V 9, vi 6, bVI 4.

- In minor keys, go to III (relative major) or VI. In major keys, go to V or vi.
- For a third-relation colour, go to bVI or III in a major key.
- The modulation counts of the heuristic labeller are not reliable (r = 0.17 with DCML). Use 2 to 3 key changes in 100 bars as the target.
