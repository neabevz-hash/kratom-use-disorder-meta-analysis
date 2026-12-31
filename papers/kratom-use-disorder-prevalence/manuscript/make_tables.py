"""Tables of the manuscript from the analysis results (analysis/results/*.csv, analysis/data/primary.csv, forms/samples.csv).

Writes manuscript/tables.md: Table 1 (characteristics of the 14 samples), Table 2 (pooled prevalence by level and subgroup),
Table 3 (moderators and post hoc contrasts), Table 4 (GRADE summary of findings, rules in deviations.md C2), and for
the supplement Tables S1-S5 (sensitivity analyses, robustness of the levels, exploratory moderators, instrument in the
multilevel model, influence). Template: papers/sports-betting-prevalence/manuscript/make_tables.py.
Run: .venv/Scripts/python.exe -I papers/kratom-use-disorder-prevalence/manuscript/make_tables.py
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAPER = HERE.parent
RES = PAPER / "analysis" / "results"
COUNTRY = {"USA": "USA", "MYS": "Malaysia", "THA": "Thailand", "CZE": "Czechia"}
SAMPLE = {"S01": "Daily users, community", "S02": "Adults who use kava or kratom, online", "S03": "Military conscripts",
          "S04": "Regular users, community", "S05": "Adults who used kratom, online", "S06": "Regular users, online",
          "S07": "Regular users, community", "S08": "Long-term users, community",
          "S09": "Adults with lifetime use, online (mTurk)", "S10": "Kratom users, online", "S11": "Current consumers, online",
          "S12": "Regular users, community", "S13": "Hospital support staff", "S14": "Regular users, community"}
REGULAR = {"S01": "daily, ≥ 1 year", "S04": "daily, 12 months", "S06": "≥ 3 times a week, ≥ 4 weeks", "S07": "weekly",
           "S08": "≥ 2 years", "S12": "≥ 2 times a day, > 1 year", "S14": "≥ 6 months"}
AUTHOR = {"S12": "Leong Bin Abdullah"}   # first author as printed (samples.csv keeps the short form)
STUDY = {"S09": "Smith et al. (2022)", "S11": "Hill et al. (2024)"}


def rows(name: str, folder: Path = RES) -> list[dict]:
    return list(csv.DictReader((folder / name).open(encoding="utf-8")))


def fm(x) -> str:
    return f"{float(x):.1f}"


def ci(r: dict) -> str:
    return "not pooled (k < 3)" if r["prev"] in ("", "NA") else f"{fm(r['prev'])} ({fm(r['lo'])}–{fm(r['hi'])})"


def pi(r: dict) -> str:
    return "" if r["pi_lo"] in ("", "NA") else f"{fm(r['pi_lo'])}–{fm(r['pi_hi'])}"


def line(label: str, r: dict) -> str:
    i2 = "" if r["I2"] in ("", "NA") else fm(r["I2"])
    return f"| {label} | {r['k']} | {int(float(r['n'])):,} | {ci(r)} | {pi(r)} | {i2} |"


def orci(r: dict, a="OR", lo="lo", hi="hi") -> str:
    f = lambda x: f"{float(x):.2f}" if float(x) < 100 else f"{float(x):,.0f}"  # noqa: E731
    return f"{f(r[a])} ({f(r[lo])}–{f(r[hi])})"


def table1(samples: list[dict], est: dict) -> list[str]:
    L = ["**Table 1.** Characteristics of the included samples and their estimates.", "",
         "| Study | Country (data years) | Sample; recruitment | n | Regular use required | Instrument | L1/L2/L3, % | JBI 2/6/9 |",
         "|---|---|---|---|---|---|---|---|"]
    yn = {"yes": "Y", "no": "N", "unclear": "U"}

    def p(sid, lv):
        r = est.get((sid, lv))
        if not r:
            return "–"
        return r["pct"] + {"L2-scale": "†", "L2-screen": "‡"}.get(r["code"], "")

    for s in sorted(samples, key=lambda s: (s["region"] != "North America", s["region"], s["year"])):
        sid = s["sample_id"]
        ins = sorted({est[(sid, lv)]["instrument"] for lv in ("L1", "L2", "L3") if (sid, lv) in est}) or ["KDS"]
        rc = s["recruitment_channel"]
        rec = "advocacy or vendor channels" if rc == "advocacy or vendor channels" else ("not stated" if rc == "NR" else "general")
        dy = s["data_years"] if s["data_years"] not in ("", "NR") else "NR"
        jbi = "/\u2060".join(yn.get(s[f"jbi_{i}"], s[f"jbi_{i}"]) for i in (2, 6, 9))
        L.append(f"| {AUTHOR.get(sid, s['first_author'])} ({s['year']}) | {COUNTRY[s['country']]} ({dy}) | {SAMPLE[sid]}; {rec} | "
                 f"{int(float(s['n_users'])):,} | {REGULAR.get(sid, 'no')} | {', '.join(ins)} | "
                 f"{p(sid, 'L1')}/{p(sid, 'L2')}/{p(sid, 'L3')} | {jbi} |")
    L += ["", "L1, any use disorder (DSM-5 ≥ 2 criteria); L2, moderate-to-severe use disorder (DSM-5 ≥ 4) or dependence; "
          "† dependence scale (KDS ≥ 14, SDS or LDQ at the authors' cut-off); ‡ ASSIST ≥ 27; L3, severe use disorder "
          "(DSM-5 ≥ 6). Leong Bin Abdullah (2019) reported KDS ≥ 35 in 43 of 150 people (28.7%) and merged all lower scores (0–34), so "
          "none of the levels can be built; the sample is not pooled. In Garcia-Romeu (2020), counts come from Table 2 of the article (51 moderate and "
          "17 severe cases); its abstract gives 56 cases (2%) for moderate and severe combined. In Kunová (2022), the author classified 4 of 10 people as "
          "medium dependence, and the printed band (LDQ 10–22) gives 6 of 10. In Kanchanasim (2026), 9 of the 80 people had used "
          "kratom in the past 3 months, the period that ASSIST covers; values come from the thesis version of a later article. JBI items: 2, participants sampled appropriately; 6, valid methods for "
          "identifying the condition; 9, adequate response rate (Y, yes; N, no; U, unclear). ASSIST, Alcohol, Smoking and "
          "Substance Involvement Screening Test; DSM-5-SUD, DSM-5 substance use disorder checklist; KDS, Kratom Dependence "
          "Scale; LDQ, Leeds Dependence Questionnaire; SDS, Severity of Dependence Scale; SUDST, Substance Use Disorder "
          "Screening Test (DSM-5 checklist); NR, not reported.", ""]
    return L


def table2() -> list[str]:
    pooled = {r["analysis"]: r for r in rows("pooled.csv")}
    sens = {r["analysis"].split(" ")[0]: r for r in rows("sensitivity.csv") if not r["analysis"].startswith("10")}
    L = ["**Table 2.** Pooled prevalence of kratom use disorder and dependence among people who use kratom.", "",
         "| Analysis | k | n | % (95% CI) | 95% PI | I², % |", "|---|---|---|---|---|---|"]
    order = [("Five North American samples, DSM-5 criteria", None),
             ("L1 any use disorder", "L1, North America"), ("L2 moderate-to-severe", "L2, North America"),
             ("L3 severe", "L3, North America"), ("All samples", None), ("L1 any use disorder", "L1 any use disorder"),
             ("L2 moderate-to-severe or dependence (primary outcome)", "L2 moderate-to-severe or dependence (primary)"),
             ("L3 severe use disorder", "L3 severe use disorder"),
             ("Southeast Asia", None), ("L2 moderate-to-severe or dependence", "L2, Southeast Asia"),
             ("Europe", None), ("L2 dependence (SDS, LDQ)", "L2, Europe"),
             ("L2 by sample type", None), ("Online consumers", "L2, online consumers"),
             ("Community users", "L2, community users"), ("Other samples (conscripts, hospital staff)", "other")]
    for label, key in order:
        if key == "other":
            o = [r for r in rows("primary.csv", PAPER / "analysis" / "data") if r["level"] == "L2" and r["sample_type"] == "other"]
            L.append(f"| {label} | {len(o)} | {sum(int(float(r['n'])) for r in o)} | not pooled (k < 3); {' and '.join(sorted(fm(r['pct']) for r in o))} | | |")
            continue
        L.append(f"| **{label}** | | | | | |" if key is None else line(label, pooled[key]))
    L += ["| **L2 by case definition** | | | | | |", line("DSM-5 symptom checklists only", sens["1"]),
          "", "Binomial–normal generalized linear mixed models with a logit link. The Southeast Asia model did not "
          "converge in metafor and was fitted with lme4 (Wald CI; prediction interval from τ), which gives no I². DSM-5 symptom checklists: "
          "five US surveys and the Thai SUDST; no diagnostic interview reported Level 2. CI, confidence interval; PI, prediction interval. "
          "Sensitivity analyses: Tables S1 and S2.", ""]
    return L


def table3() -> list[str]:
    m = {r["term"]: r for r in rows("multilevel_prespecified.csv")}
    reg = rows("subgroup_tests.csv")[0]
    tr = rows("posthoc_frequency_trend.csv")[0]
    sh = rows("posthoc_frequency_shape.csv")[0]
    sea, eur = m["region3Southeast Asia"], m["region3Europe"]
    sc = {r["term"]: r for r in rows("multilevel_instrument.csv") if r["model"].startswith("+ dependence scale")}
    nd = {r["term"]: r for r in rows("multilevel_instrument.csv") if r["model"].startswith("+ any instrument")}
    dsm = {r["term"]: r for r in rows("multilevel_instrument.csv") if r["model"].startswith("estimates based")}
    pv = lambda r: "< 0.001" if float(r["p"]) < 0.001 else (f"{float(r['p']):.3f}" if float(r["p"]) < 0.1 else f"{float(r['p']):.2f}")  # noqa: E731
    L = ["**Table 3.** Moderators of prevalence and post hoc within-study contrasts.", "",
         "| Analysis | Contrast | OR (95% CI) | p |", "|---|---|---|---|",
         f"| Pre-specified multilevel model, all estimates (13 samples) | Regular use required vs not | {orci(m['regularyes'])} | {float(m['regularyes']['p']):.3f} |",
         f"| | Southeast Asia vs North America | {orci(sea)} | {float(sea['p']):.2f} |",
         f"| | Europe vs North America | {orci(eur)} | {float(eur['p']):.2f} |",
         f"| Post hoc: same model with type of instrument | Regular use required vs not, adjusted for dependence scale | {orci(sc['regularyes'])} | {pv(sc['regularyes'])} |",
         f"| | Dependence scale (KDS, SDS, LDQ) vs other instruments | {orci(sc['scaleyes'])} | {pv(sc['scaleyes'])} |",
         f"| | Regular use required vs not, adjusted for any instrument not based on DSM criteria | {orci(nd['regularyes'])} | {pv(nd['regularyes'])} |",
         f"| | Regular use required vs not, estimates based on DSM criteria only (7 samples) | {orci(dsm['regularyes'])} | {pv(dsm['regularyes'])} |",
         f"| Region, L2 only (GLMM, k = 12) | Southeast Asia vs North America | "
         f"{orci(reg, 'OR_SEA_vs_NA', 'OR_SEA_lo', 'OR_SEA_hi')} | {float(reg['p']):.2f} (omnibus) |",
         f"| Post hoc: dosing frequency, Hill et al. (2024), n = {int(float(tr['n'])):,} | per additional daily dose (1–6); "
         f"any use disorder {sh['pct_1_3']}% at 1–3 vs {sh['pct_5_6']}% at 5–6 doses a day | "
         f"{tr['OR_per_dose']} ({tr['lo']}–{tr['hi']}) | < 0.001 |"]
    from math import erfc, log, sqrt

    def sexp(r):   # Wald test of the log odds ratio, from the four counts
        a, b, c, d = (float(r["cases_male"]), float(r["n_male"]) - float(r["cases_male"]), float(r["cases_female"]), float(r["n_female"]) - float(r["cases_female"]))
        p = erfc(abs(log(a * d / (b * c))) / sqrt(1 / a + 1 / b + 1 / c + 1 / d) / sqrt(2))
        return "< 0.001" if p < 0.001 else f"{p:.3f}"
    for r in rows("posthoc_sex.csv"):
        L.append(f"| Post hoc: sex, {STUDY.get(r['sample_id'], r['sample_id'])} | men vs women, any use disorder "
                 f"({fm(r['pct_male'])}% vs {fm(r['pct_female'])}%) | {orci(r)} | {sexp(r)} |")
    L += ["", "OR, odds ratio; CI, confidence interval. The multilevel model nests estimates within samples (binomial GLMM, lme4, Wald CI) and also contains the level (L1, "
          "L2, L3); the odds ratios of the levels are not shown, because the levels are nested counts of the same people. Regular use "
          "required: the sample was restricted to people using kratom at least weekly or daily, or for a minimum period "
          "(Table 1).", ""]
    return L


def prev(x: str) -> str:
    """"28.6 (18.7-41)" -> "28.6 (18.7–41.0)"."""
    a, b, c = (float(v) for v in x.replace("(", "").replace(")", "").replace("-", " ").split())
    return f"{a:.1f} ({b:.1f}–{c:.1f})"


def table4() -> list[str]:
    L = ["**Table 4.** GRADE summary of findings (event rates; rules fixed before rating, Supplementary File S1).", "",
         "| Outcome | k | % (95% CI) | Risk of bias | Inconsistency (PI width, points) | Imprecision | Indirectness | Certainty |",
         "|---|---|---|---|---|---|---|---|"]
    lv = {"not serious": "0", "serious": "−1", "very serious": "−2"}
    name = {"L2 moderate-to-severe or dependence (primary)": "L2, all samples (primary)", "L1 any use disorder": "L1, all samples", "L3 severe use disorder": "L3, all samples"}
    assert all(r["publication_bias"] == "not detected" for r in rows("grade.csv"))
    for r in rows("grade.csv"):
        inc, width = r["inconsistency"].split(" (PI width ")
        L.append(f"| {name.get(r['outcome'], r['outcome'])} | {r['k']} | {prev(r['prevalence'])} | {lv[r['risk_of_bias']]} | "
                 f"{lv[inc]} ({width.split(' ')[0]}) | {lv[r['imprecision']]} | {lv[r['indirectness']]} | **{r['certainty']}** |")
    L += ["", "L1, any use disorder; L2, moderate-to-severe use disorder or dependence; L3, severe use disorder; PI, prediction interval. "
          "Numbers are levels of certainty taken off, starting from high: −1 for a serious and −2 for a very serious concern. Publication bias "
          "was not detected for any outcome. Indirectness: most participants came from samples recruited through advocacy or vendor "
          "channels or restricted to regular use.", ""]
    return L


def table_s1() -> list[str]:
    pooled = {r["analysis"]: r for r in rows("pooled.csv")}
    L = ["**Table S1.** Sensitivity analyses of the primary outcome (L2).", "",
         "| Analysis | k | n | % (95% CI) | 95% PI | I², % |", "|---|---|---|---|---|---|",
         line("Primary analysis", pooled["L2 moderate-to-severe or dependence (primary)"])]
    for r in rows("sensitivity.csv"):
        num, name = r["analysis"].split(" ", 1)
        name = {"9": "inverse-variance model (REML, Hartung–Knapp)", "1": "DSM-5 symptom checklists only (five US surveys and the SUDST; no interview reported L2)",
                "5": "Excluding patients treated for other substance use and psychiatric patients (no such sample; identical)"}.get(num, name)
        L.append(line(f"{num}. {name[0].upper() + name[1:]}".replace(">=", "≥"), r))
    return L + [""]


def tables_s2_s5() -> list[str]:
    na = lambda x: x in ("", "NA")  # noqa: E731
    f = lambda x: f"{float(x):.2f}" if abs(float(x)) < 100 else f"{float(x):,.0f}"  # noqa: E731
    o = lambda r: "" if na(r["OR"]) else f"{f(r['OR'])} ({f(r['lo'])}–{f(r['hi'])})"  # noqa: E731
    p = lambda r: "" if na(r["p"]) else ("< 0.001" if float(r["p"]) < 0.001 else f"{float(r['p']):.3f}")  # noqa: E731
    L = ["**Table S2.** Robustness of the levels (post hoc, D7 and D8).", "",
         "| Analysis | k | n | % (95% CI) | 95% PI |", "|---|---|---|---|---|"]
    for r in rows("sensitivity_levels.csv"):
        L.append(f"| {r['analysis']} | {r['k']} | {int(float(r['n'])):,} | {ci(r)} | {pi(r)} |")
    L += ["", "Singh et al. (2019) is known only from its abstract, which gives a share of 99% of 150 people (148 or 149).", "",
          "**Table S3.** Exploratory moderators of Level 2, one at a time (pre-specified in protocol §15b).", "",
          "| Moderator | k | OR (95% CI) | p | Note |", "|---|---|---|---|---|"]
    L += [f"| {r['moderator']} | {r['k']} | {o(r)} | {p(r)} | {r['note'] if not na(r['note']) else ''} |" for r in rows("moderators_exploratory.csv")]
    L += ["", "Binomial–normal GLMM with one moderator. No correction for multiple comparisons. Community samples, traditional leaf, "
          "current use, regular use and dependence scales coincide in largely the same samples. Small-study effects: logit prevalence on 1/√n "
          f"(inverse-variance model, Hartung–Knapp), slope {float(rows('meta_bias.csv')[0]['estimate']):.2f}, p = {float(rows('meta_bias.csv')[0]['p']):.2f}.", "",
          "**Table S4.** Multilevel model: check with a normal model and cluster-robust inference, and type of instrument.", "",
          "| Model | Term | OR (95% CI) | p |", "|---|---|---|---|"]
    T = {"intrcpt": None, "(Intercept)": None, "level3L2": None, "level3L3": None, "region3Southeast Asia": "Southeast Asia vs North America",
         "region3Europe": "Europe vs North America", "regularyes": "Regular use required vs not", "scaleyes": "Dependence scale vs other instruments",
         "non_dsmyes": "Instrument not based on DSM criteria vs based on them"}
    L += [f"| Registered terms, `rma.mv` on logits, CR2 | {T[r['term']]} | {o(r)} | {p(r)} |" for r in rows("multilevel_rma_mv.csv") if T[r["term"]]]
    L += [f"| {r['model'][0].upper() + r['model'][1:]} | {T[r['term']]} | {o(r)} | {p(r)} |" for r in rows("multilevel_instrument.csv") if T[r["term"]]]
    L += ["", "All models also contain the level. The rows with an instrument term and the model for estimates based on DSM criteria are post hoc (D8).", "",
          "**Table S5.** Influence diagnostics of the inverse-variance model of Level 2.", "",
          "| Sample | Weight, % | Studentized residual | Cook's distance |", "|---|---|---|---|"]
    L += [f"| {r['sample']} | {r['weight']} | {r['rstudent']} | {r['cook_d']} |" for r in rows("influence.csv")]
    return L + ["", "No sample met the criteria of `influence.rma.uni` for an influential case.", ""]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    samples = rows("samples.csv", PAPER / "forms")
    est = {(r["sample_id"], r["level"]): r for r in rows("primary.csv", PAPER / "analysis" / "data")}
    L = ["# Tables (generated by make_tables.py; do not edit by hand)", ""]
    L += table1(samples, est) + table2() + table3() + table4() + table_s1() + tables_s2_s5()
    (HERE / "tables.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
