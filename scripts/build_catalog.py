#!/usr/bin/env python3
"""Catalog every downloaded Chopin encoding, assign a work id, and dedupe.

Outputs:
    results/catalog/encodings.csv   one row per file from every source
    results/catalog/works.csv       one row per distinct work, with its primary encoding
    scores/                          redistributable primary encodings (committed)

Work ids look like ``op28-4`` (opus 28 no. 4), ``op35-mvt3`` (movement of a
multi-movement work), ``op61`` (single work) or ``b49`` (Brown index, no opus).
"""

from __future__ import annotations

import csv
import json
import re
import shutil
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "results" / "catalog"
SCORES = ROOT / "scores"

GENRES = [
    ("polonaise", r"polonais|polonez"),
    ("mazurka", r"mazur|mazour"),
    ("waltz", r"waltz|valse|walzer"),
    ("nocturne", r"nocturn"),
    ("prelude", r"pr[ée]lud"),
    ("etude", r"[ée]tude|etüde|study"),
    ("ballade", r"ballad"),
    ("scherzo", r"scherz"),
    ("impromptu", r"impromptu"),
    ("sonata", r"sona"),
    ("rondo", r"rond"),
    ("variations", r"variation"),
    ("fantasy", r"fantai?s"),
    ("berceuse", r"berceuse"),
    ("barcarolle", r"barcarol|baracol"),
    ("song", r"\bsong|lied|życzenie|wiosna"),
    ("concerto", r"concerto"),
    ("trio", r"\btrio"),
    ("ecossaise", r"[ée]cossaise"),
    ("march", r"march|marche"),
    ("tarantella", r"tarantel"),
    ("bolero", r"bolero"),
    ("krakowiak", r"krakowiak"),
    ("allegro", r"allegro de concert"),
]
# Multi-movement works: trailing number is a movement, not a work number.
MULTI_MOVEMENT = {"4", "8", "11", "21", "35", "58", "65"}
NIFC_NO_OPUS = {"WaltzEm": "b56", "PolGm": "b1", "PolGsharpm": "b6", "VGNA": "b14", "GDC": "b70"}
SET_OPUS = {str(n) for n in (6, 7, 9, 10, 15, 17, 24, 25, 26, 27, 28, 30, 32, 33, 34, 37, 40, 41, 48, 50, 55, 56,
                              59, 62, 63, 64, 67, 68, 69, 70, 71, 72, 74)}
NOT_SOLO_OPUS = {"2", "3", "8", "11", "13", "14", "21", "65", "73", "74"}
FAMOUS_OPUS = {  # opus -> genre for titles that omit the genre
    "20": "scherzo", "31": "scherzo", "39": "scherzo", "54": "scherzo",
    "23": "ballade", "38": "ballade", "47": "ballade", "52": "ballade",
    "57": "berceuse", "60": "barcarolle", "61": "polonaise", "49": "fantasy",
    "66": "impromptu", "29": "impromptu", "36": "impromptu", "51": "impromptu",
    "10": "etude", "25": "etude", "28": "prelude", "45": "prelude",
    "9": "nocturne", "15": "nocturne", "27": "nocturne", "32": "nocturne", "37": "nocturne",
    "48": "nocturne", "55": "nocturne", "62": "nocturne",
    "18": "waltz", "34": "waltz", "42": "waltz", "64": "waltz", "69": "waltz", "70": "waltz",
    "26": "polonaise", "40": "polonaise", "44": "polonaise", "53": "polonaise", "71": "polonaise",
    "35": "sonata", "58": "sonata", "4": "sonata", "65": "sonata",
    "6": "mazurka", "7": "mazurka", "17": "mazurka", "24": "mazurka", "30": "mazurka", "33": "mazurka",
    "41": "mazurka", "50": "mazurka", "56": "mazurka", "59": "mazurka", "63": "mazurka",
    "67": "mazurka", "68": "mazurka",
}
SOURCE_PRIORITY = ["nifc", "sapp_mazurkas", "sapp_preludes", "asap", "macmarg", "openscore", "pdmx", "music21", "mutopia", "dcml"]
SCORE_FORMATS = {"krn", "musicxml", "mxl", "xml"}


def genre_of(text: str, opus: str | None = None) -> str:
    t = text.lower()
    for g, pat in GENRES:
        if re.search(pat, t):
            return g
    if opus and opus in FAMOUS_OPUS:
        return FAMOUS_OPUS[opus]
    return "other"


def make_id(opus: str | None, no: str | None, mvt: bool = False, brown: str | None = None) -> str | None:
    if opus:
        opus = opus.lstrip("0") or "0"
        if no:
            no = no.lstrip("0") or "0"
            return f"op{opus}-mvt{no}" if mvt or opus in MULTI_MOVEMENT else f"op{opus}-{no}"
        return f"op{opus}"
    if brown:
        return f"b{brown}"
    return None


NO = r"(?:no|nr|n°|nº|n\.º|number|n)\.?\s*_?"
OPUS_PATTERNS = [
    re.compile(rf"\bop(?:us)?\.?\s*_?(\d{{1,2}})\b\)?[\s,.;:-]{{0,4}}{NO}(\d{{1,2}})\b", re.I),
    re.compile(rf"\b{NO}(\d{{1,2}})\b\D{{0,30}}?\bop(?:us)?\.?\s*(\d{{1,2}})\b", re.I),
    re.compile(r"\bop(?:us)?\.?\s*(\d{1,2})\)?\s*[-–]?\s+(\d{1,2})\.(?:\s|$)", re.I),
    re.compile(r"\bop(?:us)?\.?\s*_?(\d{1,2})_(\d{1,2})\b", re.I),
    re.compile(r"\bop(?:us)?\.?\s*_?(\d{1,2})\b()", re.I),
]


def ids_from_text(text: str, genre: str) -> str | None:
    for i, pat in enumerate(OPUS_PATTERNS):
        m = pat.search(text)
        if m:
            op, no = (m.group(2), m.group(1)) if i == 1 else (m.group(1), m.group(2))
            if genre and op in FAMOUS_OPUS and genre not in ("other", FAMOUS_OPUS[op]):
                return None  # uploader's opus contradicts the genre in the title
            if op not in SET_OPUS and op not in MULTI_MOVEMENT:
                no = None  # "Ballade No. 2, Op. 38": catalogue number, not an opus number
            return make_id(op, no or None)
    m = re.search(r"\bB\.\s?(\d{1,3})\b|Brown[- ]Index\s*(\d{1,3})", text)
    if m:
        return make_id(None, None, brown=m.group(1) or m.group(2))
    return None


def kern_header(path: Path) -> dict[str, str]:
    h: dict[str, str] = {}
    with open(path, errors="replace") as f:
        for line in f:
            m = re.match(r"^!!!([^:]+):\s*(.*)$", line)
            if m and m.group(1) not in h:
                h[m.group(1)] = m.group(2).strip()
    return h


def nifc_rows() -> list[dict]:
    rows = []
    for p in sorted((RAW / "pl-wnifc_humdrum-chopin-first-editions" / "kern").glob("*.krn")):
        stem = p.stem
        h = kern_header(p)
        inst = re.search(r"-(violino|violoncello|violin|cello|flauto|Secondo)$", stem, re.I)
        part = "part:" + inst.group(1).lower() if inst else ""
        m = re.match(r"^(\d{3})(?:_(\d+))?(?:-(\d+))?(sep)?-", stem)
        num = re.search(r"-(\d{3})(?:-[a-z-]+)?$", stem)
        no = num.group(1) if num else None
        if m:
            opus = m.group(1)
            if not no and m.group(2):
                no = m.group(2)  # e.g. 064_1-1-BR: published alone as Op. 64 No. 1
            wid = make_id(opus, no)
            if opus == "072":
                title = h.get("OTL", "").lower()
                if "nocturne" in stem or "nocturne" in title:
                    wid = "op72-1"
                elif "marche" in stem:
                    wid = "op72-2"
                else:
                    k = re.search(r"(\d)", title)
                    wid = f"op72-3-{k.group(1) if k else no}"
        else:
            wid = NIFC_NO_OPUS.get(stem.split("-")[0], "wn-" + stem.split("-")[0].lower())
        agn = h.get("AGN", "") or ("Song" if wid.startswith("op74") else "")
        genre = genre_of(agn + " " + h.get("OTL", ""), wid.split("-")[0][2:] if wid.startswith("op") else None)
        op_n = wid.split("-")[0][2:] if wid.startswith("op") else ""
        solo = not part and op_n not in NOT_SOLO_OPUS and genre not in {"song", "concerto", "trio"} and not stem.startswith("GDC") and "piano" not in stem.lower()
        with open(p, errors="replace") as f:
            n_data = sum(1 for line in f if line and line[0] not in "!*=")
        rows.append({
            "source": "nifc", "path": str(p.relative_to(ROOT)), "format": "krn",
            "title": h.get("rism-title") or h.get("OTL", ""), "work_id": wid, "genre": genre,
            "key": h.get("rism-key", ""), "license": "CC BY 4.0", "redistributable": True,
            "solo_piano": solo, "part": part, "edition": stem, "size": n_data,
        })
    return rows


def sapp_rows() -> list[dict]:
    rows = []
    for src, sub, genre, pat in [
        ("sapp_mazurkas", "craigsapp_chopin-mazurkas/kern", "mazurka", r"mazurka(\d+)-(\d+)"),
        ("sapp_preludes", "craigsapp_chopin-preludes/kern", "prelude", r"prelude(\d+)-(\d+)"),
    ]:
        for p in sorted((RAW / sub).glob("*.krn")):
            h = kern_header(p)
            m = re.match(pat, p.stem)
            wid = make_id(m.group(1), m.group(2)) if m else None
            if not wid:
                wid = ids_from_text(h.get("OPS", "") + " " + h.get("OTL", ""), genre) or p.stem
            rows.append({"source": src, "path": str(p.relative_to(ROOT)), "format": "krn",
                         "title": h.get("OTL", p.stem), "work_id": wid, "genre": genre, "key": "",
                         "license": "KernScores terms", "redistributable": False, "solo_piano": True,
                         "part": "", "edition": p.stem, "size": p.stat().st_size})
    return rows


ASAP_MAP = {"Ballades": ["23", "38", "47", "52"], "Scherzos": None, "Polonaises": None}


def asap_rows() -> list[dict]:
    rows = []
    base = RAW / "asap" / "Chopin"
    for p in sorted(base.rglob("xml_score.musicxml")):
        parts = p.relative_to(base).parts[:-1]
        coll = parts[0]
        wid = None
        if coll.startswith("Etudes_op_"):
            wid = make_id(coll.split("_")[-1], parts[1])
        elif coll == "Ballades":
            wid = make_id(ASAP_MAP["Ballades"][int(parts[1]) - 1], None)
        elif coll in ("Scherzos", "Polonaises"):
            wid = make_id(parts[1], None)
        elif coll.startswith("Sonata_"):
            if "no_repeat" in parts[1]:
                continue
            op = "35" if coll.endswith("2") else "58"
            wid = make_id(op, re.match(r"\d", parts[1]).group(0), mvt=True)
        elif coll == "Barcarolle":
            wid = "op60"
        elif coll.startswith("Berceuse"):
            wid = "op57"
        genre = genre_of(coll, wid.split("-")[0][2:] if wid else None)
        rows.append({"source": "asap", "path": str(p.relative_to(ROOT)), "format": "musicxml",
                     "title": "/".join(parts), "work_id": wid, "genre": genre, "key": "",
                     "license": "CC BY-NC-SA 4.0", "redistributable": False, "solo_piano": True,
                     "part": "", "edition": "/".join(parts), "size": p.stat().st_size})
    return rows


def macmarg_rows() -> list[dict]:
    rows = []
    for p in sorted((RAW / "mac-marg-pianist_chopin_piano_score_dataset" / "scores_xml").glob("*.musicxml")):
        s = p.stem.replace("Chopin_", "")
        wid = None
        if m := re.match(r"Etude_op_(\d+)_(\d+)", s):
            wid = make_id(m.group(1), m.group(2))
        elif m := re.match(r"Ballade_(\d)", s):
            wid = make_id(ASAP_MAP["Ballades"][int(m.group(1)) - 1], None)
        elif m := re.match(r"(?:Scherzos|Polonaises)_(\d+)", s):
            wid = make_id(m.group(1), None)
        elif m := re.match(r"Sonata_(\d)-(\d)", s):
            wid = make_id("35" if m.group(1) == "2" else "58", m.group(2), mvt=True)
        elif "Berceuse" in s:
            wid = "op57"
        genre = genre_of(s, wid.split("-")[0][2:] if wid else None)
        rows.append({"source": "macmarg", "path": str(p.relative_to(ROOT)), "format": "musicxml",
                     "title": s, "work_id": wid, "genre": genre, "key": "",
                     "license": "MuseScore user uploads (unclear)", "redistributable": False,
                     "solo_piano": True, "part": "", "edition": s, "size": p.stat().st_size})
    return rows


def dcml_rows() -> list[dict]:
    rows = []
    base = RAW / "DCMLab_chopin_mazurkas"
    for p in sorted((base / "MS3").glob("*.mscx")):
        m = re.search(r"op(\d+)-(\d+)", p.stem)
        b = re.match(r"BI(\d+)(?:-(\d))?", p.stem)
        wid = make_id(m.group(1), m.group(2)) if m else f"b{b.group(1)}" + (f"-{b.group(2)}" if b.group(2) else "")
        rows.append({"source": "dcml", "path": str(p.relative_to(ROOT)), "format": "mscx",
                     "title": p.stem, "work_id": wid, "genre": "mazurka", "key": "",
                     "license": "CC BY-NC-SA 4.0", "redistributable": False, "solo_piano": True,
                     "part": "", "edition": p.stem, "size": p.stat().st_size})
    return rows


def openscore_rows() -> list[dict]:
    rows = []
    for p in sorted((RAW / "openscore_lieder").rglob("*.mxl")):
        n = re.match(r"(\d+)_", p.parent.name)
        rows.append({"source": "openscore", "path": str(p.relative_to(ROOT)), "format": "mxl",
                     "title": "Op.74 " + p.parent.name, "work_id": make_id("74", n.group(1) if n else None),
                     "genre": "song", "key": "", "license": "CC0 1.0", "redistributable": True,
                     "solo_piano": False, "part": "", "edition": p.parent.name, "size": p.stat().st_size})
    return rows


def mutopia_rows() -> list[dict]:
    idx = RAW / "mutopia" / "index.json"
    if not idx.exists():
        return []
    rows = []
    for e in json.loads(idx.read_text()):
        text = f"{e['title']} {e['opus']}"
        wid = ids_from_text(text, genre_of(e["title"]))
        if wid and re.fullmatch(r"op28", wid):
            n = re.search(r"No\.?\s*(\d+)", e["title"])
            wid = make_id("28", n.group(1)) if n else wid
        if "Nouvelles" in e["title"]:
            n = re.search(r"No\. (\d)", e["title"])
            wid = f"b130-{n.group(1)}" if n else "b130"
        if wid is None and (o := re.match(r"O\.? ?(\d+)$", e["opus"].strip())):
            wid = make_id(o.group(1), None)
        if wid == "op27" and "Nocturne 8" in e["title"]:
            wid = "op27-2"
        part = "complete-multi-movement" if "Sonate 2" in e["title"] else ""
        genre = genre_of(e["title"], wid.split("-")[0][2:] if wid and wid.startswith("op") else None)
        lic = e["license"]
        redis = bool(re.search(r"Public Domain|Attribution", lic)) and "NonCommercial" not in lic
        for key, fmt in (("mid_path", "mid"), ("ly_path", "ly")):
            if e.get(key):
                rows.append({"source": "mutopia", "path": e[key], "format": fmt,
                             "title": e["title"], "work_id": wid, "genre": genre, "key": "",
                             "license": lic, "redistributable": redis, "solo_piano": True, "part": part,
                             "edition": Path(e[key]).stem, "size": (ROOT / e[key]).stat().st_size})
    return rows


NAMED_POSTH = [
    (r"c(#|♯| sharp)\s*-?minor.*(posth|lento)|lento con gran", "b49"),
    (r"nocturne.*c minor.*posth|c minor.*nocturne.*posth", "b108"),
    (r"fantaisie[- ]impromptu", "op66"),
    (r"minute waltz", "op64-1"),
    (r"funeral march|marche fun[eè]bre", "op35-mvt3"),
    (r"raindrop", "op28-15"),
    (r"revolutionary", "op10-12"),
    (r"heroi[cq]", "op53"),
    (r"tristesse", "op10-3"),
    (r"winter wind", "op25-11"),
    (r"black key", "op10-5"),
    (r"military", "op40-1"),
    (r"grande valse brillante", "op18"),
    (r"spring waltz|waltz.*a minor.*(b\.? ?150|posth)", "b150"),
]


def pdmx_rows() -> list[dict]:
    meta = RAW / "pdmx" / "chopin_rows.json"
    if not meta.exists():
        return []
    rows = []
    for r in json.loads(meta.read_text()):
        title = " ".join(str(r.get(k) or "") for k in ("title", "subtitle", "composer_name", "song_name"))
        tl = title.lower()
        path = RAW / "pdmx" / r["mxl"].lstrip("./")
        if not path.exists():
            continue
        arranged = bool(re.search(r"\barr|arrang|guitar|violin|viola|flute|cello|horn\b|harp|orchestra|ensemble|easy|simplif|duet|band|choir|bellini|liszt|string|quartet"
                                  r"|hommage|homage|wannabe|mompou|schumann|bach\b|inspir|style of|collaborat|battle|the bus|only part|autographe", tl))
        n_tracks = int(float(r.get("n_tracks") or 1))
        ok_license = str(r.get("subset:no_license_conflict")) == "True"
        genre0 = genre_of(title)
        wid = ids_from_text(title, genre0)
        for pat, w in NAMED_POSTH:
            if re.search(pat, tl):
                wid = wid or w
        genre = genre_of(title, wid.split("-")[0][2:] if wid and wid.startswith("op") else None)
        if wid and re.fullmatch(r"op(10|25|28|9|64|69|70|6|7|17|24|30|33|41|50|56|59|63|67|68|15|27|32|37|48|55|62|26|40|71|34|72)", wid):
            wid = None  # set opus without a number is ambiguous
        if wid in ("op4", "op35", "op58", "op65", "op11", "op21"):
            arranged = True  # complete multi-movement upload; movements are cataloged separately
        rows.append({"source": "pdmx", "path": str(path.relative_to(ROOT)), "format": "mxl",
                     "title": r.get("title", ""), "work_id": wid, "genre": genre, "key": "",
                     "license": f"{r.get('license')} (PDMX)", "redistributable": ok_license,
                     "solo_piano": n_tracks == 1 and not arranged and genre not in ("song", "concerto"),
                     "part": "arrangement-or-complete" if arranged else "",
                     "edition": path.stem, "size": int(float(r.get("n_notes") or 0)),
                     "rating": r.get("rating", "")})
    return rows


def music21_rows() -> list[dict]:
    rows = []
    for p in sorted((RAW / "music21_corpus").glob("*.krn")):
        m = re.match(r"mazurka(\d+)-(\d+)", p.stem)
        rows.append({"source": "music21", "path": str(p.relative_to(ROOT)), "format": "krn",
                     "title": p.stem, "work_id": make_id(m.group(1), m.group(2)) if m else p.stem,
                     "genre": "mazurka", "key": "", "license": "music21 corpus (KernScores)",
                     "redistributable": False, "solo_piano": True, "part": "", "edition": p.stem,
                     "size": p.stat().st_size})
    return rows


FIELDS = ["source", "path", "format", "title", "work_id", "genre", "key", "license", "redistributable",
          "solo_piano", "part", "edition", "size", "rating"]


def main() -> None:
    rows = []
    for fn in (nifc_rows, sapp_rows, dcml_rows, asap_rows, macmarg_rows, openscore_rows, mutopia_rows, pdmx_rows, music21_rows):
        got = fn()
        print(f"{fn.__name__}: {len(got)} files")
        rows.extend(got)
    ids = {r["work_id"] for r in rows if r["work_id"]}
    for r in rows:  # single works that one edition numbered "-001"
        w = r["work_id"]
        if w and re.fullmatch(r"op\d+-1", w) and f"{w[:-2]}-2" not in ids:
            r["work_id"] = w[:-2]
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "encodings.csv", "w", newline="") as f:
        w = csv.DictWriter(f, FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    by_work: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        if r["work_id"] and not r["part"]:
            by_work[r["work_id"]].append(r)

    def rank(r: dict) -> tuple:
        score_fmt = r["format"] in SCORE_FORMATS
        rating = float(r.get("rating") or 0)
        return (not score_fmt, SOURCE_PRIORITY.index(r["source"]), -rating, -int(r["size"] or 0))

    works = []
    if SCORES.exists():
        shutil.rmtree(SCORES)
    for wid, encs in sorted(by_work.items()):
        encs.sort(key=rank)
        primary = encs[0]
        genre = next((e["genre"] for e in encs if e["source"] == "nifc"), None) or max(
            (e["genre"] for e in encs), key=lambda g: (g != "other", sum(e["genre"] == g for e in encs)))
        committed = ""
        redis = next((e for e in encs if e["redistributable"] and e["format"] in SCORE_FORMATS | {"mid"}), None)
        if redis:
            src = ROOT / redis["path"]
            dest = SCORES / redis["source"] / f"{wid}.{redis['format']}"
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
            committed = str(dest.relative_to(ROOT))
        works.append({
            "work_id": wid, "genre": genre, "title": primary["title"],
            "solo_piano": all(e["solo_piano"] for e in encs if e["source"] == primary["source"]) and primary["solo_piano"],
            "primary_source": primary["source"], "primary_path": primary["path"], "primary_format": primary["format"],
            "n_encodings": len(encs), "sources": ";".join(sorted({e["source"] for e in encs})),
            "committed_copy": committed,
        })
    with open(OUT / "works.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(works[0]))
        w.writeheader()
        w.writerows(works)

    summary = {
        "files_per_source": {s: sum(r["source"] == s for r in rows) for s in SOURCE_PRIORITY},
        "works_per_source": {s: sum(s in w["sources"].split(";") for w in works) for s in SOURCE_PRIORITY},
        "unidentified_files": sum(1 for r in rows if not r["work_id"]),
        "distinct_works": len(works),
        "solo_piano_works_with_score": sum(1 for w in works if w["solo_piano"] and w["primary_format"] in SCORE_FORMATS),
        "works_per_genre": {},
        "committed_scores": sum(1 for w in works if w["committed_copy"]),
    }
    for w in works:
        summary["works_per_genre"][w["genre"]] = summary["works_per_genre"].get(w["genre"], 0) + 1
    summary["works_per_genre"] = dict(sorted(summary["works_per_genre"].items(), key=lambda kv: -kv[1]))
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
