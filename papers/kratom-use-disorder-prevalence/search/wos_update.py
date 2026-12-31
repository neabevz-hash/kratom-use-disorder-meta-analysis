"""Web of Science added to the final search: R1's RIS exports against the records of the main run.

The main run is not repeated, so that all record numbers stay the same. Rules are those of dedup.py: DOI, then normalised title with
years within +-1 and no contradicting DOI (generic titles also need the same first author); non-study types; concept B.
Web of Science may add an abstract to a record that had none. Therefore three groups go to screening:
  new       W0001 ...  not in the main run, passes concept B
  rescued   R....      removed in the main run as outside concept B, passes with the title and abstract of Web of Science
  abstract  R....      screened without an abstract and excluded by both models, abstract now available
Raw exports and records with abstracts stay out of git (licence of the database); counts and decisions are kept.

Run: .venv/Scripts/python.exe papers/kratom-use-disorder-prevalence/search/wos_update.py --run 2026-11-21 --out 2026-12-30-wos --files "C:/.../savedrecs*.ris"
"""
import argparse
import csv
import glob
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import dedup as D

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def parse(files):
    """Records by accession number; of a repeated export the copy with an abstract is kept."""
    out, per_file = {}, {}
    for f in files:
        blocks = [b for b in re.split(r"(?m)^ER  -.*$", Path(f).read_text(encoding="utf-8-sig")) if re.search(r"(?m)^TY  -", b)]
        per_file[Path(f).name] = len(blocks)
        for b in blocks:
            t = defaultdict(list)
            tag = None
            for line in b.splitlines():
                m = re.match(r"^([A-Z][A-Z0-9])  - ?(.*)$", line)
                if m:
                    tag = m[1]
                    t[tag].append(m[2].strip())
                elif tag and line.strip():
                    t[tag][-1] += " " + line.strip()
            g = lambda k: (t.get(k) or [""])[0]  # noqa: E731
            au = g("AU") or g("A1") or g("ED")
            r = {"source": "wos", "source_id": g("AN"), "doi": g("DO").lower(), "title": D.clean(g("TI")), "abstract": D.clean(g("AB")), "year": D.year_int(g("PY")) or "",
                 "venue": g("T2") or g("JO"), "first_author": au.split(",")[0].strip(), "type": g("TY")}
            old = out.get(r["source_id"])
            if old is None or len(r["abstract"]) > len(old["abstract"]):
                out[r["source_id"]] = r
    return list(out.values()), per_file


def concept_b(title, abstract):
    text = f"{title} {abstract}"
    if D.NON_LATIN.search(text):
        return "kept: non-Latin script"
    if len(abstract) >= 50:
        return "abstract" if D.CONCEPT_B.search(text) else ""
    return "title" if (D.CONCEPT_B_TITLE.search(title) or D.CONCEPT_B.search(title)) else ""


def generic_title(spaced_title):
    """Titles such as "Kratom" or "Kratom use: a review" are shared by different works, so they also need the same first author."""
    return len(spaced_title) < 40 or len(spaced_title.split()) < 6


def dois_of(u):
    """DOIs of a record; ";" separates them but is also part of old DOIs such as 10.1352/0895-8017(2006)111[193:mips]2.0.co;2."""
    out = []
    for part in (u["all_dois"] or u["doi"]).split(";"):
        if part and not part.startswith("10.") and out:
            out[-1] += ";" + part
        elif part:
            out.append(part)
    return {D.doi_key(d) for d in out}


def key(title):
    k = D.norm_title(title)
    return k.replace(" ", "") if len(k) >= 15 else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--files", required=True)
    a = ap.parse_args()
    wos, per_file = parse(sorted(glob.glob(a.files)))
    U = [json.loads(x) for x in (HERE / "runs" / a.run / "records_unique.jsonl").open(encoding="utf-8")]
    assert all(concept_b(u["title"], u["abstract"]) == u["concept_b"] for u in U if "concept_b" in u), "the rule differs from dedup.py"
    doi, title = {}, defaultdict(list)
    for u in U:
        for d in dois_of(u):
            doi[d] = u
        if key(u["title"]):
            title[key(u["title"])].append(u)

    def same(r, u):
        du = dois_of(u)
        if not D.years_close(r["year"], u["year"]) or (r["doi"] and du and D.doi_key(r["doi"]) not in du):
            return False
        return not generic_title(D.norm_title(r["title"])) or D.norm_title(r["first_author"]) == D.norm_title(u["first_author"]).split(" ")[-1] or D.norm_title(r["first_author"]) == D.norm_title(u["first_author"])

    matched, new, how = defaultdict(list), [], Counter()
    new_doi, new_title = {}, defaultdict(list)
    for r in wos:
        u = doi.get(D.doi_key(r["doi"])) if r["doi"] else None
        by = "doi" if u else ""
        if u is None:
            u = next((x for x in title.get(key(r["title"]), []) if same(r, x)), None)
            by = "title" if u else ""
        if u is None:
            k, d = key(r["title"]), D.doi_key(r["doi"]) if r["doi"] else ""
            v = new_doi.get(d) if d else None
            if v is None and k:
                v = next((x for x in new_title[k] if D.years_close(r["year"], x["year"]) and not (r["doi"] and x["doi"])
                          and (not generic_title(D.norm_title(r["title"])) or D.norm_title(r["first_author"]) == D.norm_title(x["first_author"]))), None)
            if v is None:
                new.append(r)
                if d:
                    new_doi[d] = r
                if k:
                    new_title[k].append(r)
                how["new"] += 1
            else:
                how["duplicate within Web of Science"] += 1
        else:
            matched[u["rec_id"]].append(r)
            how[by] += 1
    by_id = {u["rec_id"]: u for u in U}
    lab = {}
    for m in ("sonnet", "opus"):
        for x in (ROOT / f"screening/llm/{a.run}_{m}.jsonl").open(encoding="utf-8"):
            x = json.loads(x)
            lab.setdefault(x["conv_id"], []).append(x["codes"]["decision"])
    rows = []
    for i, rs in matched.items():
        u = by_id[i]
        best = max(rs, key=lambda r: len(r["abstract"]))
        gain = len(u["abstract"]) < 50 <= len(best["abstract"])
        if u["auto_removed"] == "outside concept B" and gain and concept_b(u["title"], best["abstract"]):
            rows.append(u | {"abstract": best["abstract"], "group": "rescued"})
        elif not u["auto_removed"] and gain and lab.get(i) == ["exclude", "exclude"]:
            rows.append(u | {"abstract": best["abstract"], "group": "abstract"})
    new.sort(key=lambda r: (-(r["year"] or 0), r["first_author"].lower(), r["title"].lower()))
    base = dict.fromkeys(U[0], "")
    kept_new = 0
    allnew = []
    for k, r in enumerate(new, 1):
        ok = concept_b(r["title"], r["abstract"])
        x = base | {f: r[f] for f in ("title", "abstract", "year", "first_author", "venue", "doi")} | {"rec_id": f"W{k:04d}", "all_dois": r["doi"], "types": f"wos:{r['type']}", "sources": "wos", "n_sources": 1,
             "source_ids": r["source_id"], "link": f"https://doi.org/{r['doi']}" if r["doi"] else "", "concept_b": ok, "auto_removed": "" if ok else "outside concept B", "group": "new"}
        allnew.append(x)
        if ok:
            kept_new += 1
            rows.append(x)
    out = HERE / "runs" / a.out
    out.mkdir(parents=True, exist_ok=True)
    (out / "raw").mkdir(exist_ok=True)
    (out / "raw/wos.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in wos), encoding="utf-8", newline="\n")
    (out / "records_unique.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in allnew + [r for r in rows if r["group"] != "new"]), encoding="utf-8", newline="\n")
    cols = list(csv.DictReader((HERE / "runs" / a.run / "screening.csv").open(encoding="utf-8-sig")).fieldnames)
    with (out / "screening.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    log = {"exports": per_file, "records": len(wos), "with_abstract": sum(len(r["abstract"]) >= 50 for r in wos), "matched": dict(how), "records_of_the_main_run_found_again": len(matched), "new_records": len(new),
           "new_outside_concept_b": len(new) - kept_new, "to_screen": dict(Counter(r["group"] for r in rows)), "record_types": dict(Counter(r["type"] for r in wos)), "new_without_abstract_to_screen": sum(r["group"] == "new" and len(r["abstract"]) < 50 for r in rows),
           "groups": {g: [r["rec_id"] for r in rows if r["group"] == g] for g in ("rescued", "abstract")}}
    (out / "log.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in log.items() if k != "groups"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
