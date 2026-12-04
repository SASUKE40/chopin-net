---
name: chopin-composer
description: Compose solo-piano pieces in the style of Fryderyk Chopin (mazurka, waltz, nocturne, prelude, polonaise, etude, ballade) as two-staff ABC notation, then validate the ABC and render it to MIDI and MusicXML. Use this skill when a user asks for Chopin-style music, a Romantic piano miniature, or a ballade-like large form.
---

# Chopin composer

This skill gives a procedure to write a Chopin-style piano piece in ABC notation.
The rules and numbers come from an analysis of 190 Chopin works (see `results/REPORT.md` in this repository).
Each number is a median or a rate per 100 bars, unless the text gives a different unit.

## Files

| File | Content |
| --- | --- |
| `references/genre-patterns.md` | Form, meter, tempo, texture and rhythm targets for each genre |
| `references/harmony.md` | Harmonic recipes: progressions, applied dominants, Neapolitan, augmented sixths, dim7, pedal points, cadences |
| `references/ballades.md` | Section maps of the four Ballades and a step procedure for a ballade-like piece |
| `references/ballade-freedom-and-structure.md` | Ballade proportions, climax placement, section joins, phrase and tempo freedom, a recipe, ABC freedom markers, and a checklist |
| `references/free-melody.md` | How Chopin makes a melody free: measures of 110 works, theme returns, bel canto line, annotated excerpts, two recipes, and the targets of the melody check |
| `references/free-left-hand.md` | How Chopin makes the left hand free: figures, chromatic bass, inner lines, LH melody, the rule for a middle melody, ABC voices, recipes, and the targets of the left-hand check |
| `references/harmonic-surprise.md` | How surprising Chopin's harmony is: a chord-change model, a device catalogue with bar numbers, the places of surprises, recipes, and the targets of the harmony check |
| `references/annotated-excerpts.md` | Short Chopin excerpts in ABC, with notes |
| `references/abc-piano.md` | ABC rules for two-staff piano music, and a list of decorations |
| `references/existing-skills.md` | Other music-composition skills and tools, and the parts that this skill uses |
| `scripts/check_abc.py` | Validator; it also writes MusicXML (and MIDI with abc2midi, for the fallback), and it warns when the melody is too even, the left hand is too static, or the harmony is too plain |
| `scripts/melody_metrics.py` | Measures the freedom of the right-hand melody and holds the Chopin ranges |
| `scripts/texture_metrics.py` | Measures the left hand and the middle voices and holds the Chopin ranges |
| `scripts/harmony_metrics.py`, `scripts/harmony_model.json` | Measures the surprise of each chord change with a model trained on Chopin, and finds the named devices |
| `scripts/add_pedal.py` | Fallback: adds sustain-pedal changes (CC64) to an abc2midi MIDI file |
| `scripts/perform/perform.py` (repository root) | Performance renderer: writes an expressive MIDI file from the ABC |
| `examples/` | Example pieces (`.abc` and `.mid` with the same base name) |

## Procedure

Do the steps in this sequence.
Write a plan for steps 1 to 4 in an ABC `%` comment block before you write notes.

1. **Select the genre, key, meter and tempo.**
   Read the genre row in `references/genre-patterns.md`.
   Use the meter of the genre (mazurka, waltz and polonaise use 3/4; ballades use 6/8 or 6/4).
   Minor and major keys occur equally in the corpus (96 minor, 94 major).
2. **Make a form plan.**
   Write the sections with bar numbers.
   Use 8-bar phrases as the default (DCML mazurkas: median 8 bars; 4, 8 and 16 bars make 51% of phrases).
   Add one or two irregular phrases. Use a 1-bar extension, or an elision where a cadence bar also starts the next phrase.
   For small genres, use ternary form A B A' (the reprise of the opening occurs in 70 of 190 works).
   For a ballade, use the section plan in `references/ballades.md`.
   Then do the recipe in `references/ballade-freedom-and-structure.md`: proportions, climaxes, join types and the place of each free bar.
3. **Make a key plan.**
   Select the second key area. The most frequent targets are III, V and vi (relative to the home key).
   In minor keys, use III (the relative major) or VI. In major keys, use V, vi or a third relation (bVI, III).
4. **Make a harmonic plan for each phrase.**
   Write one Roman numeral for each half-bar or bar.
   Use about 2 chord changes for each bar (nocturne 2.9, ballade 1.6).
   Put 35 to 50 applied dominants in 100 bars. V/V and V/III are the most frequent.
   Put 5 to 12 dim7 chords and 1 to 3 Neapolitan or augmented-sixth chords in 100 bars.
   End phrases with the cadence types in `references/harmony.md` (PAC 64%, HC 19%, IAC 17% in DCML mazurkas).
   Then add 1 or 2 surprising changes in each 10 bars with recipes A and B in `references/harmonic-surprise.md`.
   Put them at section joins, in the development and in the coda. Keep T2 and the approach to the climax clear.
5. **Write the melody (right hand, voice 1).**
   Use mostly steps (54% steps; 29% leaps of a fourth or more).
   Make the climax note of a phrase in its second half. Then go down by step.
   Use the rhythm signature of the genre (for example, a dotted figure on beat 1 and a long note on beat 2 in a mazurka).
   Use chromatic lower neighbours and appoggiaturas on strong beats. About 10% of notes are chromatic.
   First write a strict melody on the harmony. Then make it free with recipe A in `references/free-melody.md`:
   - Start late after the bass in 1 to 3 bars of each 8. Hold a note over a bar line in each 8 to 16 bars.
   - Use a dotted pair in each 4 bars. Copy the rhythm of the bar before in at most 1 bar of 4.
   - After a leap, turn back by step. Put one fioritura after a held note, in bar 6 or 7 of the phrase.
   For each return of a theme, use recipe B: keep the beat pitches, change each bar rhythm, and add notes.
6. **Write the left hand (voice 2).**
   Select the figuration from the genre row (oom-pah bass and chords, wide broken chords, drone fifths, octaves).
   Put the bass note on beat 1. Keep the chord notes between C3 and C5. Keep the bass between A1 and G3.
   The left-hand mean pitch is near MIDI 54 (F#3). The right-hand mean is near MIDI 70 (B-flat 4).
   Then make the left hand free with recipe A in `references/free-left-hand.md`:
   - Change the figure at each phrase join. Do not repeat the LH notes of the bar before.
   - Move the bass by a semitone in about 1 of 8 moves. Put a chromatic bass line in each transition.
   - Move the top note of the LH chords by step. Give the LH the melody for 2 to 4 bars in a large form.
   Add a middle melody only where the rule in `references/free-left-hand.md` allows it. Write it in its own voice (`V:3` alto or `V:4` tenor).
7. **Add ornaments, dynamics and pedal.**
   Add grace notes (about 20 in 100 bars; 47 in nocturnes) and trills (polonaises: 11 in 100 bars).
   In nocturnes and ballades, add fioriture: tuplets of 5 or more notes, for example `(7:4:7`.
   Put turns (`!turn!`), mordents (`!mordent!`) and grace notes on long notes. Use different ornaments in each return.
   Write each tuplet with three numbers, and use only one digit for each number. Divide a longer run into two tuplets.
   For a ballade, write the tempo freedom with the markers in `references/ballade-freedom-and-structure.md` ("rit.", "a tempo", `!fermata!`, `||` at each join).
   Add a hairpin about every 5 bars and a dynamic mark about every 17 bars.
   Pedal marks are frequent in the corpus (54 in 100 bars; nocturnes 115).
   The performance renderer adds the pedal at each change of harmony. Thus, you do not have to write pedal marks.
   If you write `!ped!` and `!ped-up!`, the renderer uses them. abcjs (the site renderer) does not show these marks.
8. **Write the ABC.**
   Use the rules in `references/abc-piano.md`: `V:1` treble, `V:2` bass, `%%score { 1 | 2 }`, `L:1/8`.
   For a middle melody, add `V:4 clef=bass perform=mid` (tenor) or `V:3 clef=treble perform=mid` (alto) and use `%%score { (1 3) | (2 4) }`.
   Do not write `middle` or `role=middle` on a `V:` line, because abcjs stops with an error.
   Write the same number of bars in each voice. Put inline field changes (`[M:]`, `[K:]`, `[Q:]`) in both voices.
9. **Validate and render.**
   Validate the ABC and write the MusicXML file:

   ```sh
   python skills/chopin-composer/scripts/check_abc.py piece.abc --xml piece.musicxml
   ```

   If the script shows `ERROR`, correct the ABC and run the script again.
   If the script shows `melody too even`, do recipe A in `references/free-melody.md` for that measure. Then run the script again.
   If the script shows `left hand too static`, do the recipes in `references/free-left-hand.md`.
   If the script shows `harmony too plain` or `harmony too erratic`, do the recipes in `references/harmonic-surprise.md`.
   The script needs `music21`, `abc2midi` (package `abcmidi`), and `abc2xml.py` (run `scripts/fetch_tools.sh`, or set `ABC2XML`).
   abc2midi gives a bar-length warning for a bar with a fermata. This warning is satisfactory, because abc2midi makes the fermata note longer.

   When the validator shows `OK`, write the MIDI file with the performance renderer:

   ```sh
   python3 scripts/perform/perform.py piece.abc
   ```

   The renderer writes `piece.mid` (the same base name). It adds rubato, phrase dynamics, voicing, ornaments and pedal (see `scripts/perform/README.md`).
   It reads the genre from the `R:` line. Thus, always write an `R:` line (for example, `R:Mazurka` or `R:Ballade`).
   Run the renderer again after each change to the ABC file.

   If `scripts/perform/` is not available, use the fallback. Write the MIDI file with abc2midi, then add the sustain pedal:

   ```sh
   python skills/chopin-composer/scripts/check_abc.py piece.abc --midi piece.mid
   python skills/chopin-composer/scripts/add_pedal.py piece.abc piece.mid
   ```

   For 3/4 dances, add `--every bar` to `add_pedal.py`. Use `--skip` with a list of bar numbers for bars that must be dry (for example, a fast chromatic run).
10. **Do the self-check.** Read the list below. Correct each item that fails.

## Self-check

- [ ] The validator shows `OK`. Each bar in each voice has the correct duration.
- [ ] The estimated key agrees with `K:` (or with its relative key, for a piece that ends in a different mode).
- [ ] Each phrase ends with a cadence. Most phrases are 4 or 8 bars. Some phrases have an extension or an elision.
- [ ] The second key area is III, V, vi or VI, and the piece goes back to the home key for the reprise.
- [ ] Each 8-bar phrase has at least one applied dominant or one dim7 chord.
- [ ] The piece has at least one Neapolitan, augmented-sixth or chromatic-bass passage (larger forms: several).
- [ ] The genre rhythm is present: mazurka accent on beat 2 or 3, polonaise figure on beat 1, waltz bass on beat 1 with chords on beats 2 and 3.
- [ ] No left-hand chord spans more than a tenth. If a chord is wider, add `!arpeggio!` or break it into notes.
- [ ] The melody is not doubled in parallel octaves or fifths with the bass, except in unison passages for effect.
- [ ] The right hand has ornaments, and the reprise has more ornaments than the first statement.
- [ ] The validator shows no `melody too even` warning, and the checklist in `references/free-melody.md` is complete.
- [ ] Each return of a theme keeps the beat pitches but has new bar rhythms and more notes.
- [ ] The validator shows no `left hand too static` warning, and the checklist in `references/free-left-hand.md` is complete.
- [ ] A middle melody occurs only where the rule allows it, in its own voice, with `perform=mid` on its `V:` line.
- [ ] The validator shows no `harmony too plain` or `harmony too erratic` warning, and the checklist in `references/harmonic-surprise.md` is complete.
- [ ] Dynamics and hairpins show the shape of each phrase. The climax of the piece has the loudest dynamic.
- [ ] For a ballade, the checklist in `references/ballade-freedom-and-structure.md` is complete.
- [ ] The `.mid` file comes from `scripts/perform/perform.py` and is newer than the `.abc` file.
- [ ] The `.abc` and `.mid` files have the same base name and are in a folder that the site scans (`pieces/`, `examples/`, `skills/*/examples/`, `skills/*/pieces/`).

## Examples

- `examples/chopin-composer-mazurka-in-a-minor.abc`: a 32-bar mazurka in A minor (A B A'), about 50 seconds.
  It has a dotted figure on beat 1, agogic and accent marks on beats 2 and 3, a V7/iv, an N6 cadence, and a B section in F major with a Lydian B natural over a drone fifth.
- `examples/chopin-composer-ballade-in-d-minor.abc`: an 89-bar condensed ballade in D minor, about 3 minutes 25 seconds.
  It has a Largo introduction in 4/4, T1 in 6/8, T2 in F major (III), a development over a dominant pedal, a T2 apotheosis in A major, a varied reprise, and a Presto con fuoco coda in 2/2.
  The tempo words, the fermatas and the free 9/8 bar are at the section joins, as in `references/ballade-freedom-and-structure.md`.

## Limits

- The chord numbers come from a heuristic chord labeller. It agrees well with expert labels for dim7 (r = 0.88) and applied dominants (r = 0.64). It counts too few augmented sixths and too many modulations. For those devices, use the DCML numbers in `references/harmony.md`.
- The Ballade references use modern bar numbers. `scripts/collect_ballades.py` gives the offsets of the other encodings.
