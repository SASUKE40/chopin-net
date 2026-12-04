# Performance renderer

This renderer changes the ABC score of a piece into an expressive MIDI performance. The result sounds like a pianist, not like a score that a machine plays.

The renderer uses rules. It does not use a trained model. The sizes of the rules come from real Chopin performances (see [Calibration](#calibration)).

## Use

Install the dependency:

```sh
pip install -r scripts/perform/requirements.txt
```

To render all pieces in `pieces/`, `examples/`, `skills/*/examples/`, and `skills/*/pieces/`, run:

```sh
python3 scripts/perform/perform.py
```

To render one piece, give its ABC file. The script writes the `.mid` file with the same base name:

```sh
python3 scripts/perform/perform.py skills/chopin-composer/examples/chopin-composer-ballade-in-d-minor.abc
```

Options:

| Option | Function |
| --- | --- |
| `-o out.mid` | Write to a different file. |
| `--seed N` | Change the small random variations. The same seed always gives the same file. |
| `--genre NAME` | Set the genre. The default genre comes from the `R:` line, the `T:` line, or the file name. |
| `--deadpan` | Write a mechanical score MIDI (constant tempo, no pedal). Use it for comparison. |
| `--report` | Compare statistics of the result with the calibration targets. This option needs `pretty_midi` and `numpy`. |

The renderer replaces a `.mid` file that `abc2midi` made. Run the renderer after you change an `.abc` file.

To make an MP3 file, use `render_audio.sh`. This script needs FluidSynth and ffmpeg:

```sh
scripts/perform/render_audio.sh piece.mid piece.mp3 SalamanderGrandPiano.sf2
```

## Rules

Dynamics:

- The level comes from the dynamic marks (`!pp!` to `!fff!`, `!sfz!`, `!fp!`), from hairpins, and from the words "cresc." and "dim.".
- Each phrase gets an arch. The level increases to the phrase peak and decreases at the cadence.
- High melody notes are louder. Dissonant chords (dominant sevenths, diminished chords) and appoggiaturas are louder.
- The melody (the top line of the right hand) is louder than the accompaniment. Inner voices are softer than the melody.

Time:

- Each phrase gets a tempo arch. The tempo increases to the phrase peak and decreases at the cadence. A short breath comes before the next phrase.
- The melody can move a little before or after a steady bass. It aligns again at the next bar line. Fast runs (fioritura) start broad, move quickly, and slow at the end.
- Agogic accents lengthen the time before a phrase peak and on an appoggiatura.
- Ritardandos occur at cadences and at the end. A fermata holds about two times its length. The words "rit.", "accel.", "a tempo", and "agitato" change the tempo.
- Ballade pacing: louder sections move forward, soft sections relax, the climax broadens, and a longer pause comes between sections.

Pedal:

- The sustain pedal (CC64) changes when the harmony changes. The pedal goes up just after the new chord and down again a short time later (legato pedal).
- The pedal goes up in rests and in staccato passages. Written `!ped!` and `!ped-up!` marks have priority.
- The soft pedal (CC67, una corda) goes down in pp passages, in p passages of nocturnes and ballades, and after "sotto voce" or "una corda".

Articulation and ornaments:

- Legato notes overlap a little. Staccato notes are shorter. Accents are louder.
- The notes of a chord do not start at the same time. The melody note starts a little before the other notes. `!arpeggio!` rolls a chord from the bottom.
- Trills start on the main note and get faster. A long trill ends with a turn. Mordents, turns, and grace notes are played out. Grace notes start on the beat.

Genre:

| Genre | Feel |
| --- | --- |
| Mazurka | Beat 1 is short and beat 2 is long. Beat 2 or beat 3 gets an accent. Dotted rhythms are sharp. |
| Waltz | The bass on beat 1 is strong and takes a little time. The chords on beats 2 and 3 are light and short. |
| Nocturne | Cantabile: a stronger melody, more legato, more rubato, a softer accompaniment. |
| Polonaise | Accents on beats 1 and 2, the polonaise beat profile, and sharp dotted rhythms. |
| Ballade | Narrative pacing (see Time). |

Small random changes to time (about 6 ms) and velocity (about 2) make each note less exact. A fixed seed makes the output the same each time.

## Calibration

`calibrate.py` measures real Chopin performances and writes `calibration.json`. The renderer reads this file. The script does not train a model. It calculates medians.

| Data set | Data | Measured values |
| --- | --- | --- |
| [ASAP](https://github.com/fosfrancesco/asap-dataset) | 285 Chopin performances, aligned with the score by beat | Phrase and beat tempo variation, final ritardando, tempo profile in the bar, accent on the downbeat |
| [MAESTRO v3](https://magenta.tensorflow.org/datasets/maestro) | 201 Chopin performances (MIDI) | Velocity range, melody velocity gap, inner voice level, chord spread, melody lead, legato overlap, pedal use and timing, una corda use |

The values are calculated for each genre. If a genre has no data (for example, waltz), the renderer uses the values for all pieces. The mazurka and waltz beat profiles come from published studies (the CHARM Mazurka Project).

To calculate the values again, download the two data sets. Then run:

```sh
python3 scripts/perform/calibrate.py --asap path/to/asap-dataset --maestro path/to/maestro-v3.0.0
```

## Files

- `perform.py`: the command-line interface and the MIDI writer.
- `performer.py`: the performance rules.
- `abcparse.py`: the ABC parser (voices, chords, ties, tuplets, ornaments, decorations, repeats).
- `calibrate.py` and `calibration.json`: the calibration.
- `render_audio.sh`: MIDI to MP3.
- `test_perform.py`: the tests. To run them, use `python3 -m unittest discover -s scripts/perform`.
