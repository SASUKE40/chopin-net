# ABC for two-staff piano music

This file gives the ABC rules that this skill uses. The tools are the performance renderer `scripts/perform/perform.py` (MIDI), abc2midi (validation and fallback MIDI), abc2xml (MusicXML) and abcjs (the site).
For the full standard, see the ABC 2.1 standard (https://abcnotation.com/wiki/abc:standard:v2.1).

## Header

```abc
X:1
T:Mazurka in A minor
C:chopin-composer skill example
%%score { 1 | 2 }
M:3/4
L:1/8
Q:1/4=126 "Moderato"
K:Am
V:1 clef=treble name="Piano"
V:2 clef=bass
```

- `%%score { 1 | 2 }` joins voice 1 (RH) and voice 2 (LH) in one piano system.
- Use `L:1/8`. A 3/4 bar has 6 units. A 6/8 bar has 6 units. A 4/4 or 2/2 bar has 8 units.
- Write all RH bars after `V:1`, then all LH bars after `V:2`. Put a `%` comment before each section to show the bar numbers.

## Pitch

| ABC | Note | MIDI |
| --- | --- | --- |
| `A,,,` | A1 | 33 |
| `C,,` | C2 | 36 |
| `C,` | C3 | 48 |
| `C` | C4 (middle C) | 60 |
| `c` | C5 | 72 |
| `c'` | C6 | 84 |
| `c''` | C7 | 96 |

- `^` is sharp, `_` is flat, `=` is natural. An accidental stays to the end of the bar, for the same note in the same octave.
  Thus, after `^f` in a bar, write `=f` for an F natural.
- The key signature applies to all notes. In D minor (`K:Dm`), `B` is B-flat. Write `=B` for B natural.

## Duration

| ABC (L:1/8) | Duration |
| --- | --- |
| `c/` | sixteenth |
| `c` | eighth |
| `c3/2 d/` | dotted eighth and sixteenth |
| `c>d` | the same, as a broken rhythm |
| `c2` | quarter |
| `c3` | dotted quarter |
| `c4` | half |
| `c6` | dotted half |
| `(3cde` | triplet eighths in the time of two eighths |
| `(7:4:7c/d/e/f/g/a/b/` | 7 sixteenths in the time of 4 sixteenths (a fioritura) |
| `z2` | quarter rest |
| `x2` | invisible quarter rest |

- Write all three tuplet numbers (`(p:q:r`). In 6/8, `(7` means 7 in the time of 3.
- Use only one digit for each tuplet number. The site renderer (abcjs 6.7.3) does not read `(11:6:11`. It shows the notes without the tuplet. `perform.py` reads tuplet numbers with more digits.
- To write a long run, divide it into tuplets with one digit. For example, write 11 notes in 6 eighths as `(6:3:6` and `(5:3:5`. `perform.py` plays adjacent fast tuplets as one fioritura.
- Do not put `)` after a tuplet opener. `(7:4:7)abc` is wrong; abc2midi accepts it, but abcjs does not.
- A chord is `[CEG]2`. Put the duration after the closing bracket.
- A tie is `c2-c`. A slur is `(cde)`.
- Grace notes are `{d}c` (appoggiatura) or `{/d}c` (acciaccatura). Grace notes take no time in the bar.

## Inline changes

Put each inline change in both voices, at the same bar:

```abc
[M:6/8][Q:3/8=56] A3 d2 e |      % in V:1
[M:6/8] D,[F,A,][F,A,] D,[F,A,][F,A,] |   % in V:2
```

Use `[K:A]` for a new key signature and `[Q:1/2=104]` for a new tempo.

## Decorations

| ABC | Meaning |
| --- | --- |
| `!p!` `!pp!` `!mf!` `!f!` `!ff!` `!fff!` | dynamics |
| `!<(!` ... `!<)!` | crescendo hairpin |
| `!>(!` ... `!>)!` | diminuendo hairpin |
| `!>!` | accent |
| `!tenuto!` | tenuto (use it for an agogic stress) |
| `!trill!` | trill |
| `!turn!` | turn |
| `!mordent!` | mordent |
| `!arpeggio!` | rolled chord |
| `!fermata!` | fermata (abc2midi makes the note longer) |
| `!ped!` `!ped-up!` | pedal down and up (the renderer, abc2xml and abc2midi use them; abcjs ignores them) |
| `"^dolce"` | text above the staff |
| `"_rit."` | text below the staff |

For the tempo words, fermatas and joins that `perform.py` renders, see the table "ABC freedom markers for the renderer" in `ballade-freedom-and-structure.md`.

## Two-voice texture in one hand

If one hand has a melody and an accompaniment, use a chord for each beat.
If the durations are different, use a third voice with `%%score { 1 | ( 2 3 ) }`, or use `&` in a bar.
Keep this to a minimum. A simple two-voice file is easier to validate.

A middle melody (an alto or tenor line) is a voice of its own. Mark it with `perform=mid` on its `V:` line:

```abc
%%score { 1 | (2 4) }
V:2 clef=bass
V:4 clef=bass perform=mid
```

- `perform.py` plays this voice softer than the melody and louder than the chords. Do not add `!>!` to its entries.
- Use `perform=accomp` to make a voice an accompaniment.
- Do not write the word `middle` or `role=middle` on a `V:` line. abcjs reads `middle` as a clef property and stops with an error. abc2midi also gives an error.
- Rules for the line: `references/free-left-hand.md`.

## Conversion

```sh
python3 scripts/perform/perform.py piece.abc          # expressive MIDI (piece.mid)
abc2midi piece.abc -o piece.mid                      # plain MIDI (fallback)
python tools/abc2xml.py piece.abc -o out/            # MusicXML (out/piece.xml)
python skills/chopin-composer/scripts/check_abc.py piece.abc --midi piece.mid --xml piece.musicxml
```

With music21, you can read the MusicXML and write MIDI or other formats:

```python
from music21 import converter
score = converter.parse("out/piece.xml")
score.write("midi", fp="piece.mid")
```
