#!/usr/bin/env python3
"""Cut short illustrative excerpts from CC BY 4.0 NIFC scores and convert them to ABC.

Writes skills/chopin-composer/references/excerpts/<name>.abc (via xml2abc) and index.json.
Requires tools/xml2abc.py (scripts/fetch_tools.sh).
"""

from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_corpus import load_score  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "skills" / "chopin-composer" / "references" / "excerpts"

EXCERPTS = [
    ("nocturne-op9-2-opening", "op9-2", 1, 4, "Nocturne: 12/8 bass+chord LH, cantabile RH with turns and a 13-note fioritura later; I-IM7 colour, V7/ii."),
    ("nocturne-op27-2-opening", "op27-2", 1, 6, "Nocturne: wide broken-chord LH spanning a 10th+, sustained pedal, melody in thirds/sixths."),
    ("nocturne-op48-1-opening", "op48-1", 1, 4, "Nocturne (minor): chordal LH on off-beats under a declamatory melody."),
    ("mazurka-op7-1-opening", "op7-1", 1, 8, "Mazurka: dotted-eighth+sixteenth on beat 1, agogic/accent stress on beat 2-3, bass+chords LH, 2-bar units."),
    ("mazurka-op17-4-opening", "op17-4", 1, 12, "Mazurka: tonally ambiguous chromatic opening, descending chromatic inner voices, tonic arrives late."),
    ("mazurka-op68-3-opening", "op68-3", 1, 8, "Mazurka: Lydian #4 colour, drone fifths in LH (folk pedal)."),
    ("waltz-op64-2-opening", "op64-2", 1, 8, "Waltz: oom-pah-pah LH, melody with appoggiaturas and chromatic neighbour notes."),
    ("waltz-op69-2-opening", "op69-2", 1, 8, "Waltz (minor): elegiac melody, V7/iv and Neapolitan-flavoured turns."),
    ("polonaise-op40-1-opening", "op40-1", 1, 4, "Polonaise: eighth+two-sixteenths on beat 1, full chords, octave bass, cadence on beat 2-3."),
    ("prelude-op28-4-opening", "op28-4", 1, 8, "Prelude: chromatic voice-leading in repeated LH chords under a sustained two-note melody."),
    ("prelude-op28-7-complete", "op28-7", 1, 16, "Prelude: 16-bar mazurka-rhythm miniature, two 8-bar phrases, V7-I with applied V/ii."),
    ("prelude-op28-20-opening", "op28-20", 1, 4, "Prelude: chorale in full chords, iv-V/V-V and chromatic bass descent."),
    ("etude-op10-3-opening", "op10-3", 1, 5, "Etude: cantabile top voice with inner-voice accompaniment in the same hand."),
    ("ballade-op23-theme", "op23", 8, 15, "Ballade: 6/4 waltz-like first theme with bass on beat 1 and chords on 3/6."),
    ("ballade-op52-t1-variation", "op52", 58, 63, "Ballade: first variation of T1; a middle line by step under the melody, LH figures change each bar."),
    ("ballade-op52-t2-apotheosis", "op52", 171, 176, "Ballade: T2 apotheosis; wide LH arpeggios with middle notes that move by step in each bar."),
    ("ballade-op52-transition", "op52", 72, 80, "Ballade: transition; a sequence over the rising bass G-flat, A, B-flat, C, then a run to the dominant."),
    ("etude-op25-7-opening", "op25-7", 1, 5, "Etude: the LH has the main melody (cello line); RH chords and a duet line above it."),
    ("prelude-op28-6-opening", "op28-6", 1, 8, "Prelude: the LH has the melody; RH repeated chords; chromatic inner voices."),
]


def main() -> None:
    xml2abc = ROOT / "tools" / "xml2abc.py"
    if not xml2abc.exists():
        sys.exit("run scripts/fetch_tools.sh first")
    works = {w["work_id"]: w for w in csv.DictReader(open(ROOT / "results" / "catalog" / "works.csv"))}
    OUT.mkdir(parents=True, exist_ok=True)
    index = []
    for name, wid, a, b, note in EXCERPTS:
        w = works.get(wid)
        if not w or not w["committed_copy"]:
            print(f"skip {name}: no redistributable score")
            continue
        src = ROOT / w["committed_copy"]
        score, _ = load_score(src)
        ex = score.measures(a, b)
        with tempfile.TemporaryDirectory() as td:
            xml = Path(td) / f"{name}.musicxml"
            ex.write("musicxml", fp=str(xml))
            # music21 writes pedal type="sustain", which xml2abc rejects
            xml.write_text(xml.read_text().replace('type="sustain"', 'type="start"'))
            subprocess.run([sys.executable, str(xml2abc), str(xml), "-o", td, "-d", "8", "-x"], check=True,
                           capture_output=True)
            abc = (Path(td) / f"{name}.abc").read_text()
        abc = re.sub(r"^T:.*$", f"T:{w['title'].strip()} (bars {a}-{b})", abc, count=1, flags=re.M)
        abc = abc.replace("X:1\n", f"X:1\n%%source NIFC Chopin First Editions, CC BY 4.0: {src.name}\n", 1)
        (OUT / f"{name}.abc").write_text(abc)
        index.append({"name": name, "work_id": wid, "bars": [a, b], "title": w["title"], "note": note,
                      "source_file": w["committed_copy"], "abc": f"references/excerpts/{name}.abc"})
        print(f"wrote {name}")
    (OUT / "index.json").write_text(json.dumps(index, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
