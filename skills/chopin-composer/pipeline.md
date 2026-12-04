# Data and analysis pipeline

This file tells how to make the corpus, the statistics and the excerpts again.
The skill does not need these steps. Use them to change or extend the analysis.

## Requirements

- Python 3.12 with the packages in `requirements.txt` (`pip install -r requirements.txt`).
- `abc2midi` (Debian package `abcmidi`).
- `git` and `curl`.

## Steps

1. Download the sources into `data/raw/`:

   ```sh
   python scripts/download_scores.py
   ```

2. Get the ABC conversion tools (`tools/abc2xml.py`, `tools/xml2abc.py`):

   ```sh
   sh scripts/fetch_tools.sh
   ```

3. Make the catalog (`results/catalog/`) and copy the redistributable scores to `scores/`:

   ```sh
   python scripts/build_catalog.py
   ```

4. Analyse the corpus (`results/analysis/per_work.*`, `genre_stats.json`):

   ```sh
   python scripts/analyze_corpus.py
   ```

5. Analyse the DCML mazurka labels and compare them with the heuristic labeller (`dcml_mazurkas.json`):

   ```sh
   python scripts/analyze_dcml.py
   ```

6. Analyse the four Ballades (`ballades.json`):

   ```sh
   python scripts/analyze_ballades.py
   ```

7. Make the excerpts (`skills/chopin-composer/references/excerpts/`):

   ```sh
   python scripts/extract_excerpts.py
   ```

8. Write the report (`results/REPORT.md`):

   ```sh
   python scripts/make_report.py
   ```

## Sources

| Source | Content | Redistribution |
| --- | --- | --- |
| NIFC first editions | `**kern` encodings of the first editions | yes (CC BY 4.0) |
| KernScores (Craig Sapp) | mazurkas and preludes in `**kern` | no |
| DCML Chopin mazurkas | MuseScore files and expert harmonic labels | no (CC BY-NC-SA) |
| ASAP | MusicXML scores of performed pieces | no (CC BY-NC-SA) |
| mac-marg | MuseScore user uploads | no |
| OpenScore Lieder | songs in MuseScore format | yes (CC0) |
| Mutopia | LilyPond, MIDI | yes (public domain, CC BY, CC BY-SA) |
| PDMX | MusicXML from MuseScore | yes, for the subset with no license conflict |
| music21 corpus | `**kern` and MusicXML | no |

`scripts/build_catalog.py` gives each work an identifier (for example `op28-4`, `op35-mvt2`, `b150`).
It selects one primary encoding for each work. Score formats come first. Then the source priority is NIFC, KernScores, ASAP, mac-marg, OpenScore, PDMX, music21, Mutopia, DCML.

## Limits of the heuristic analysis

- The chord labeller gives a label for each beat from pitch-class weights and chord templates. It does not know about non-chord notes. Thus it finds too many chords in fast passages.
- The key tracker uses windows of 6 bars. It finds too many modulations (r = 0.17 with DCML).
- The augmented-sixth count is too low by a factor of about 2.5.
- The global key is correct for 145 of 172 works with a key in the metadata (84%).

## Example MIDI files

The MIDI files in `skills/chopin-composer/examples/` come from the performance renderer. To make them again, run this command:

```sh
python3 scripts/perform/perform.py skills/chopin-composer/examples/chopin-composer-ballade-in-d-minor.abc
```
