# Scores

This folder has one score for each work, when the license of the source permits redistribution.
`scripts/build_catalog.py` copies the files here. `results/catalog/works.csv` shows the source of each file.

| Folder | Files | Source | License |
| --- | --- | --- | --- |
| `nifc/` | 220 | First Editions of Fryderyk Chopin's Music (Humdrum `**kern`) | CC BY 4.0 |
| `pdmx/` | 3 | PDMX, the subset with no license conflict | CC0 or public domain |
| `mutopia/` | 1 | Mutopia Project | public domain |

## Attribution

First Editions of Fryderyk Chopin's Music. Copyright 2017-2021 The Fryderyk Chopin Institute (https://nifc.pl). Licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).
Encodings: https://github.com/pl-wnifc/humdrum-chopin-first-editions.

PDMX: Long, Xu, Kirchhoff, Wang, McAuley, Berg-Kirkpatrick (2024), "PDMX: A Large-Scale Public Domain MusicXML Dataset". Data: https://zenodo.org/records/14889671.

Mutopia Project: https://www.mutopiaproject.org.

## Data that is not in this repository

Some sources do not permit redistribution. These sources are KernScores (Craig Sapp mazurkas and preludes), DCML (CC BY-NC-SA), ASAP (CC BY-NC-SA), MuseScore user uploads (mac-marg), and the music21 corpus.
To download all sources into `data/raw/`, run this command:

```sh
python scripts/download_scores.py
```
