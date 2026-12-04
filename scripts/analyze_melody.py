#!/usr/bin/env python3
"""Measure the freedom of the right-hand melody in Chopin and in our generated pieces.

Uses skills/chopin-composer/scripts/melody_metrics.py on the primary encoding of each
Ballade, Nocturne, Mazurka, Prelude and Impromptu, and on the generated ABC pieces.
Writes results/analysis/melody_freedom.json and the RANGES table in melody_metrics.py.
"""

from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from music21 import converter

ROOT = Path(__file__).resolve().parents[1]
SKILL_SCRIPTS = ROOT / "skills" / "chopin-composer" / "scripts"
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(SKILL_SCRIPTS))
from analyze_corpus import load_score  # noqa: E402
import melody_metrics as MM  # noqa: E402

GENRES = ("ballade", "nocturne", "mazurka", "prelude", "impromptu")
OUT = ROOT / "results" / "analysis" / "melody_freedom.json"
GENERATED = [
    "pieces/ballade-in-c-minor.abc",
    "skills/chopin-composer/examples/chopin-composer-ballade-in-d-minor.abc",
    "skills/chopin-composer/examples/chopin-composer-mazurka-in-a-minor.abc",
]

KERN = "data/raw/pl-wnifc_humdrum-chopin-first-editions/kern/"
THEMES = [
    ("op9-2", KERN + "009-1-KI-002.krn", [(1, 4), (5, 8), (13, 16), (21, 24)]),
    ("op27-2", KERN + "027-1-Sm-002.krn", [(2, 9), (26, 33), (46, 53)]),
    ("op48-1", KERN + "048-1-BH-001.krn", [(1, 8), (17, 24), (49, 56)]),
    ("op52", KERN + "052-1-BH.krn", [(8, 15), (58, 65), (135, 142), (152, 159)]),
]


def theme_returns() -> list[dict]:
    """Compare each statement of a theme with its first statement, bar by bar."""
    out = []
    for wid, path, spans in THEMES:
        score, _ = load_score(ROOT / path)
        x = MM.extract(score)
        mel, bars, nums = x["mel"], x["bars"], x["numbers"]
        idx = {}
        for i, n in enumerate(nums):
            idx.setdefault(n, i)
        by_bar: dict[int, list] = {}
        for e in mel:
            by_bar.setdefault(e["bar"], []).append(e)

        def beat_pitches(i):
            mo, bql, beat = bars[i]
            res = []
            for k in range(int(round(bql / beat))):
                bt = mo + k * beat
                snd = [e for e in mel if e["t"] <= bt + MM.EPS and e["end"] > bt + MM.EPS]
                res.append(snd[-1]["p"] if snd else None)
            return res

        first = None
        for a, b in spans:
            ii = [idx[n] for n in range(a, b + 1) if n in idx]
            es = [e for i in ii for e in by_bar.get(i, [])]
            rh = [tuple(round(e["local"], 3) for e in by_bar.get(i, [])) for i in ii]
            bp = [p for i in ii for p in beat_pitches(i)]
            row = {"work": wid, "bars": f"{a}-{b}", "melody_notes": len(es),
                   "per_bar": [len(by_bar.get(i, [])) for i in ii],
                   "graces_ornaments": sum(x["graces"][i] + x["orns"][i] for i in ii),
                   "fast_notes": sum(1 for e in es if e["ioi"] <= 0.25 + MM.EPS),
                   "irregular_notes": sum(1 for e in es if e["tup"] not in MM.REGULAR_TUPLETS)}
            if first is None:
                first = (rh, bp)
            else:
                n = min(len(rh), len(first[0]))
                row["same_rhythm_bars"] = round(sum(1 for k in range(n) if rh[k] == first[0][k]) / n, 2)
                pairs = [(p, q) for p, q in zip(bp, first[1]) if p is not None and q is not None]
                shift = Counter((p - q) % 12 for p, q in pairs).most_common(1)[0][0] if pairs else 0
                row["same_beat_pitch"] = round(sum(1 for p, q in pairs if (p - q - shift) % 12 == 0) / max(1, len(pairs)), 2)
            out.append(row)
    return out


def one_work(row: dict) -> dict:
    try:
        score, _ = load_score(ROOT / row["primary_path"])
        m = MM.measure(score)
        if m is None:
            return {"work_id": row["work_id"], "error": "no two-hand melody"}
        return {"work_id": row["work_id"], "genre": row["genre"], "title": row["title"], **m}
    except Exception as e:  # noqa: BLE001
        return {"work_id": row["work_id"], "error": f"{type(e).__name__}: {e}"[:200]}


def one_abc(rel: str) -> dict:
    tmp = Path(tempfile.mkdtemp())
    subprocess.run([sys.executable, str(ROOT / "tools" / "abc2xml.py"), str(ROOT / rel), "-o", str(tmp)],
                   capture_output=True, check=True)
    xml = next(tmp.glob("*.xml"))
    return {"file": rel, **MM.measure(converter.parse(str(xml)))}


def stats(rows: list[dict]) -> dict:
    keys = [k for k in rows[0] if isinstance(rows[0][k], (int, float)) and k not in ("bars", "returns")]
    out = {}
    for k in keys:
        v = np.array([r[k] for r in rows if k in r], dtype=float)
        if k == "varied_returns":
            v = np.array([r[k] for r in rows if r.get("returns", 0) >= 3], dtype=float)
        out[k] = {f"p{p}": round(float(np.percentile(v, p)), 3) for p in (10, 50, 90)}
    return out


def write_ranges(families: dict) -> None:
    path = SKILL_SCRIPTS / "melody_metrics.py"
    lines = ["RANGES: dict[str, dict[str, dict]] = {"]
    for fam, st in families.items():
        lines.append(f'    "{fam}": {{')
        lines += [f'        "{k}": {{"p10": {v["p10"]}, "p50": {v["p50"]}, "p90": {v["p90"]}}},' for k, v in st.items()]
        lines.append("    },")
    lines.append("}")
    text = re.sub(r"(# BEGIN RANGES\n).*?(# END RANGES)", lambda m: m.group(1) + "\n".join(lines) + "\n" + m.group(2),
                  path.read_text(), count=1, flags=re.S)
    path.write_text(text)


def main() -> None:
    rows = [r for r in csv.DictReader(open(ROOT / "results" / "catalog" / "works.csv")) if r["genre"] in GENRES]
    with ProcessPoolExecutor() as ex:
        works = list(ex.map(one_work, rows))
    ok = [w for w in works if "error" not in w]
    by_genre = {g: stats([w for w in ok if w["genre"] == g]) for g in GENRES if any(w["genre"] == g for w in ok)}
    pooled = stats(ok)
    families = {"all": pooled}
    for fam in ("lyrical", "mazurka", "prelude"):
        families[fam] = stats([w for w in ok if MM.family(w["genre"]) == fam])
    gen = [one_abc(g) for g in GENERATED]
    themes = theme_returns()
    OUT.write_text(json.dumps({"n_works": len(ok), "errors": [w for w in works if "error" in w],
                               "families": families, "by_genre": by_genre, "generated": gen, "theme_returns": themes, "works": ok}, indent=1))
    write_ranges(families)
    print(f"{len(ok)} works, {len(works) - len(ok)} errors")
    print("lyrical family p10/p50/p90, then genre medians, then generated pieces")
    pooled = families["lyrical"]
    hdr = f"{'measure':24s} {'p10':>6} {'p50':>6} {'p90':>6} | " + " ".join(f"{g[:5]:>6}" for g in by_genre) + " | " + \
        " ".join(f"{Path(g['file']).stem[-8:]:>8}" for g in gen)
    print(hdr)
    for k, v in pooled.items():
        print(f"{k:24s} {v['p10']:6} {v['p50']:6} {v['p90']:6} | "
              + " ".join(f"{by_genre[g][k]['p50']:6}" for g in by_genre) + " | "
              + " ".join(f"{g.get(k, '-')!s:>8}" for g in gen))
    for t in themes:
        print(t)


if __name__ == "__main__":
    main()
