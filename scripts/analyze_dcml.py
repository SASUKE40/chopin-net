#!/usr/bin/env python3
"""Expert-label statistics from the DCML Chopin mazurka annotations, plus a
check of analyze_corpus.py's heuristic chord labels against them.

Writes results/analysis/dcml_mazurkas.json.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data" / "raw" / "DCMLab_chopin_mazurkas"
OUT = ROOT / "results" / "analysis"


def work_id(piece: str) -> str:
    m = re.search(r"op(\d+)-(\d+)", piece)
    if m:
        return f"op{int(m.group(1))}-{int(m.group(2))}"
    b = re.match(r"BI(\d+)(?:-(\d))?", piece)
    return f"b{b.group(1)}" + (f"-{b.group(2)}" if b.group(2) else "")


def main() -> None:
    meta = pd.read_csv(BASE / "metadata.tsv", sep="\t")
    per_piece = {}
    totals = Counter()
    numerals = Counter()
    labels_seq = Counter()
    applied_targets = Counter()
    cadences = Counter()
    phrase_lengths = []
    modulation_targets = Counter()
    chord_types = Counter()
    special = Counter()
    total_bars = 0
    for _, row in meta.iterrows():
        piece = row["piece"]
        f = BASE / "harmonies" / f"{piece}.harmonies.tsv"
        if not f.exists():
            continue
        h = pd.read_csv(f, sep="\t", dtype=str).fillna("")
        for col in ("special", "relativeroot", "cadence", "phraseend", "form", "figbass", "localkey", "chord_type", "numeral"):
            if col not in h:
                h[col] = ""
        bars = int(row["last_mn"])
        total_bars += bars
        c = Counter()
        prev = None
        open_mn = None
        prev_lk = None
        for _, r in h.iterrows():
            mn = int(r["mn"])
            if r["phraseend"] in ("{", "}{") or r["phraseend"].endswith("{"):
                if r["phraseend"].startswith("}") and open_mn is not None:
                    phrase_lengths.append(mn - open_mn + 1)
                open_mn = mn
            elif r["phraseend"] == "}" and open_mn is not None:
                phrase_lengths.append(mn - open_mn + 1)
                open_mn = None
            if r["cadence"]:
                cadences[r["cadence"]] += 1
                c["cad_" + r["cadence"]] += 1
            if r["localkey"] and r["localkey"] != prev_lk:
                if prev_lk is not None:
                    c["modulations"] += 1
                if r["localkey"] not in ("i", "I"):
                    modulation_targets[r["localkey"]] += 1
                prev_lk = r["localkey"]
            if not r["numeral"]:
                continue
            numerals[r["numeral"] + ("/" + r["relativeroot"] if r["relativeroot"] else "")] += 1
            chord_types[r["chord_type"]] += 1
            if r["relativeroot"]:
                c["applied"] += 1
                applied_targets[r["relativeroot"]] += 1
            if r["special"]:
                special[r["special"]] += 1
                if r["special"] in ("Ger", "It", "Fr"):
                    c["aug6"] += 1
            if r["numeral"] == "bII" and not r["relativeroot"]:
                c["neapolitan"] += 1
            if r["chord_type"] == "o7":
                c["dim7"] += 1
            lab = r["numeral"] + (r["form"] or "") + (r["figbass"] or "") + ("/" + r["relativeroot"] if r["relativeroot"] else "")
            if prev and prev != lab:
                labels_seq[f"{prev}->{lab}"] += 1
            prev = lab
        per_piece[work_id(piece)] = {"bars": bars, **{k: round(v * 100 / bars, 2) for k, v in c.items()}}
        totals.update(c)

    res = {
        "n_pieces": len(per_piece),
        "total_bars": total_bars,
        "rates_per100bars": {k: round(v * 100 / total_bars, 2) for k, v in sorted(totals.items())},
        "cadences": dict(cadences.most_common()),
        "phrase_length_hist": dict(sorted(Counter(phrase_lengths).items())),
        "phrase_length_median": float(np.median(phrase_lengths)) if phrase_lengths else None,
        "phrase_length_share_4_8_16": round(sum(1 for p in phrase_lengths if p in (4, 8, 16)) / max(1, len(phrase_lengths)), 3),
        "modulation_targets_localkey": dict(modulation_targets.most_common(15)),
        "applied_targets": dict(applied_targets.most_common(10)),
        "top_numerals": dict(numerals.most_common(30)),
        "top_progressions": dict(labels_seq.most_common(30)),
        "chord_types": dict(chord_types.most_common()),
        "special_chords": dict(special.most_common()),
        "per_piece": per_piece,
    }

    pw = OUT / "per_work.json"
    if pw.exists():
        heur = {r["work_id"]: r for r in json.loads(pw.read_text())}
        common = sorted(set(heur) & set(per_piece))
        val = {"n_common_pieces": len(common)}
        for dkey, hkey in (("applied", "applied_dominant"), ("neapolitan", "neapolitan"), ("aug6", "aug6"), ("dim7", "dim7"),
                           ("modulations", None)):
            d = np.array([per_piece[w].get(dkey, 0) for w in common])
            if hkey:
                h = np.array([heur[w]["devices_per100bars"].get(hkey, 0) for w in common])
            else:
                h = np.array([heur[w]["modulations_per100"] for w in common])
            r = float(np.corrcoef(d, h)[0, 1]) if d.std() > 0 and h.std() > 0 else None
            val[dkey] = {"dcml_mean_per100": round(float(d.mean()), 2), "heuristic_mean_per100": round(float(h.mean()), 2),
                         "pearson_r_across_pieces": round(r, 2) if r is not None else None}
        dc = np.array([sum(v for k, v in per_piece[w].items() if k in ("cad_PAC", "cad_IAC")) for w in common])
        hc = np.array([heur[w]["cadences_per100"].get("PAC", 0) + heur[w]["cadences_per100"].get("IAC", 0) for w in common])
        val["authentic_cadences"] = {"dcml_mean_per100": round(float(dc.mean()), 2), "heuristic_mean_per100": round(float(hc.mean()), 2),
                                     "pearson_r_across_pieces": round(float(np.corrcoef(dc, hc)[0, 1]), 2)}
        res["heuristic_validation"] = val
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "dcml_mazurkas.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "per_piece"}, indent=1))


if __name__ == "__main__":
    main()
