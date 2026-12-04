#!/usr/bin/env python3
"""Download freely available symbolic Chopin scores into data/raw/.

Each source records its license and whether it may be redistributed in this
repository. Redistributable primaries are copied into scores/ by
build_catalog.py; everything under data/ is gitignored.

Usage:
    python scripts/download_scores.py            # all sources
    python scripts/download_scores.py nifc dcml  # selected sources
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
UA = {"User-Agent": "chopin-net-dataset-builder/0.1 (research)"}

SOURCES: dict[str, dict] = {
    "nifc": {
        "name": "NIFC Chopin First Editions (Humdrum **kern)",
        "url": "https://github.com/pl-wnifc/humdrum-chopin-first-editions",
        "license": "CC BY 4.0",
        "redistributable": True,
        "kind": "git",
        "dir": "pl-wnifc_humdrum-chopin-first-editions",
    },
    "sapp_mazurkas": {
        "name": "Craig Sapp, Chopin mazurkas (Humdrum **kern, KernScores)",
        "url": "https://github.com/craigsapp/chopin-mazurkas",
        "license": "KernScores terms (no explicit license; research use)",
        "redistributable": False,
        "kind": "git",
        "dir": "craigsapp_chopin-mazurkas",
    },
    "sapp_preludes": {
        "name": "Craig Sapp, Chopin preludes Op. 28 (Humdrum **kern, KernScores)",
        "url": "https://github.com/craigsapp/chopin-preludes",
        "license": "KernScores terms (no explicit license; research use)",
        "redistributable": False,
        "kind": "git",
        "dir": "craigsapp_chopin-preludes",
    },
    "dcml": {
        "name": "DCML Chopin mazurkas (MuseScore 3 + harmony/cadence/phrase labels)",
        "url": "https://github.com/DCMLab/chopin_mazurkas",
        "license": "CC BY-NC-SA 4.0",
        "redistributable": False,
        "kind": "git",
        "dir": "DCMLab_chopin_mazurkas",
    },
    "asap": {
        "name": "ASAP dataset, Chopin MusicXML scores",
        "url": "https://github.com/fosfrancesco/asap-dataset",
        "license": "CC BY-NC-SA 4.0",
        "redistributable": False,
        "kind": "git-sparse",
        "sparse": ["Chopin"],
        "dir": "asap",
    },
    "macmarg": {
        "name": "KAIST/SNU Chopin Piano Score Data Set (MuseScore-sourced MusicXML)",
        "url": "https://github.com/mac-marg-pianist/chopin_piano_score_dataset",
        "license": "MIT repo; scores are MuseScore user uploads with unclear terms",
        "redistributable": False,
        "kind": "git",
        "dir": "mac-marg-pianist_chopin_piano_score_dataset",
    },
    "openscore": {
        "name": "OpenScore Lieder, Chopin songs Op. 74 (MusicXML)",
        "url": "https://github.com/OpenScore/Lieder",
        "license": "CC0 1.0",
        "redistributable": True,
        "kind": "git-sparse",
        "sparse": ["scores/Chopin,_Frédéric"],
        "dir": "openscore_lieder",
    },
    "mutopia": {
        "name": "Mutopia Project (LilyPond + score MIDI)",
        "url": "https://www.mutopiaproject.org/cgibin/make-table.cgi?Composer=ChopinFF",
        "license": "per piece: Public Domain / CC BY / CC BY-SA",
        "redistributable": True,
        "kind": "mutopia",
        "dir": "mutopia",
    },
    "pdmx": {
        "name": "PDMX (public-domain MuseScore MusicXML), Chopin subset",
        "url": "https://zenodo.org/records/14889671",
        "license": "CC BY 4.0 dataset; scores public domain (no_license_conflict subset only)",
        "redistributable": True,
        "kind": "pdmx",
        "dir": "pdmx",
    },
    "music21": {
        "name": "music21 built-in corpus (chopin/)",
        "url": "https://github.com/cuthbertLab/music21/tree/master/music21/corpus/chopin",
        "license": "BSD-3 package; encoding from KernScores",
        "redistributable": False,
        "kind": "music21",
        "dir": "music21_corpus",
    },
    "ballades_extra": {
        "name": "Extra encodings of Ballade Op. 23 (cross-check of bar numbers)",
        "url": "https://github.com/musetrainer/library; https://noctavepiano.com; https://gttm.jp/gttm/database/",
        "license": "musetrainer: public domain; Noctave: CC BY 4.0; GTTM: research use",
        "redistributable": False,
        "kind": "files",
        "dir": "ballades_extra",
        "files": {
            "musetrainer-op23.mxl": "https://raw.githubusercontent.com/musetrainer/library/master/scores/Chopin_-_Ballade_no._1_in_G_minor_Op._23.mxl",
            "noctave-op23.mxl": "https://noctavepiano.com/partitions/chopin-ballade-1/chopin-ballade-1.mxl",
            "gttm-op23.xml": "http://gttm.jp/gttm/wp-content/uploads/2015/12/67_ballade@20g@20moll@20op.23.xml",
            "gttm-op23-gpr.xml": "http://gttm.jp/gttm/wp-content/uploads/2015/12/gpr-67_ballade@20g@20moll@20op.23.xml",
        },
    },
}


def run(cmd: list[str], cwd: Path | None = None) -> None:
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def download_file(url: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size > 0:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    run(["curl", "-sSL", "--retry", "4", "-o", str(dest), url])


def get_git(src: dict) -> None:
    dest = RAW / src["dir"]
    if dest.exists():
        run(["git", "pull", "-q", "--ff-only"], cwd=dest)
        return
    if src["kind"] == "git-sparse":
        run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--sparse", src["url"], str(dest)])
        run(["git", "sparse-checkout", "set", *src["sparse"]], cwd=dest)
    else:
        run(["git", "clone", "-q", "--depth", "1", src["url"], str(dest)])


def get_mutopia(src: dict) -> None:
    dest = RAW / src["dir"]
    dest.mkdir(parents=True, exist_ok=True)
    pieces = []
    start = 0
    while True:
        url = f"https://www.mutopiaproject.org/cgibin/make-table.cgi?startat={start}&Composer=ChopinFF"
        html = fetch(url).decode("utf-8", "replace")
        tables = re.findall(r'<table class="table-bordered result-table">(.*?)</table>', html, re.S)
        if not tables:
            break
        for t in tables:
            cells = [re.sub(r"<[^>]+>", "", c).strip() for c in re.findall(r"<td>(.*?)</td>", t, re.S)]
            links = re.findall(r'href="(https://www\.mutopiaproject\.org/ftp/[^"]+)"', t)
            mid = [l for l in links if l.endswith(".mid") or l.endswith("-mids.zip")]
            ly = [l for l in links if l.endswith(".ly") or l.endswith("-lys.zip")]
            lic = next((c for c in cells if "Public Domain" in c or "Creative Commons" in c), "")
            pieces.append({
                "title": cells[0] if cells else "",
                "opus": cells[2] if len(cells) > 2 else "",
                "instrument": cells[4] if len(cells) > 4 else "",
                "license": lic,
                "mid": mid[0] if mid else "",
                "ly": ly[0] if ly else "",
            })
        if "Next 10" not in html:
            break
        start += 10
    for p in pieces:
        for key in ("mid", "ly"):
            if p[key]:
                local = dest / p[key].split("/ftp/ChopinFF/")[1]
                download_file(p[key], local)
                p[key + "_path"] = str(local.relative_to(ROOT))
    with open(dest / "index.json", "w") as f:
        json.dump(pieces, f, indent=1, ensure_ascii=False)
    print(f"mutopia: {len(pieces)} pieces")


def get_pdmx(src: dict) -> None:
    dest = RAW / src["dir"]
    dest.mkdir(parents=True, exist_ok=True)
    base = "https://zenodo.org/api/records/14889671/files"
    csv_path = dest / "PDMX.csv"
    download_file(f"{base}/PDMX.csv/content", csv_path)
    csv.field_size_limit(sys.maxsize)
    rows = []
    with open(csv_path, newline="") as f:
        for r in csv.DictReader(f):
            blob = " ".join(str(r.get(k, "")) for k in ("composer_name", "artist_name", "title", "song_name"))
            if re.search(r"chopin", blob, re.I):
                rows.append(r)
    with open(dest / "chopin_rows.json", "w") as f:
        json.dump(rows, f, ensure_ascii=False)
    wanted = {r["mxl"].lstrip("./") for r in rows if r.get("mxl")}
    print(f"pdmx: {len(rows)} rows mention Chopin, {len(wanted)} mxl files")
    if all((dest / n).exists() for n in wanted):
        return
    tar_path = dest / "mxl.tar.gz"
    download_file(f"{base}/mxl.tar.gz/content", tar_path)
    with tarfile.open(tar_path, "r:gz") as tf:
        for m in tf:
            name = m.name.lstrip("./")
            if name in wanted and m.isfile():
                target = dest / name
                target.parent.mkdir(parents=True, exist_ok=True)
                with tf.extractfile(m) as fsrc:
                    target.write_bytes(fsrc.read())


def get_music21(src: dict) -> None:
    from music21 import corpus

    dest = RAW / src["dir"]
    dest.mkdir(parents=True, exist_ok=True)
    for md in corpus.search("chopin", "composer"):
        p = Path(str(md.sourcePath))
        full = corpus.getWork(str(p))
        (dest / p.name).write_bytes(Path(full).read_bytes())


def get_files(src: dict) -> None:
    for name, url in src["files"].items():
        download_file(url, RAW / src["dir"] / name)


HANDLERS = {"files": get_files, "git": get_git, "git-sparse": get_git, "mutopia": get_mutopia, "pdmx": get_pdmx, "music21": get_music21}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sources", nargs="*", choices=list(SOURCES), help="subset of sources (default: all)")
    args = ap.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    for key in args.sources or SOURCES:
        src = SOURCES[key]
        print(f"== {key}: {src['name']} [{src['license']}]")
        try:
            HANDLERS[src["kind"]](src)
        except Exception as e:  # keep going so one dead mirror doesn't block the rest
            print(f"!! {key} failed: {e}", file=sys.stderr)
    (RAW / "sources.json").write_text(json.dumps(SOURCES, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
