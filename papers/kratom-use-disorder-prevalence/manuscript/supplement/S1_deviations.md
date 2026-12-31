**Supplementary File S1.** Changes after registration (D1–D8) and clarifications (C1–C2), as recorded in `deviations.md`

R1 is the author, the only reviewer. S01–S14 are the samples (Supplementary File S6), ST01–ST15 the studies during extraction, R and W numbers the records of the main search and of Web of Science.

Every change after registration is dated, justified and reported in the registration and in the paper (protocol §4).

**D1. Registration files not attached (2026-11-22)**

- **Protocol (§2):** the OSF registration carries the frozen protocol and the registration package.
- **What happened:** the registration (https://osf.io/6d7n3, registered 2026-11-21 at 15:02:37 UTC, public) was submitted with both file fields empty: OSF no longer creates projects (since 2026-11-16), files have to be uploaded into the form's file fields, and they were not. OSF does not allow files to be added after submission.
- **What the registration does hold:** all 61 text fields. Checked through the OSF API (`registration/verify_osf.py` → `registration/osf_check.json`): 59 of 60 fields in `registration/osf.md` match verbatim; in "Query strings" OSF removed the text `<term>` inside angle brackets (as in the sports-betting registration); the exact strings are in the protocol and `search/runs/2026-11-21/search_log.json`.
- **The package:** built from the tag `kratom-prereg-v1.0` (commit 6fbbde0) before the registration. SHA-256: `Rekhert_kratom_protocol_v1.0.pdf` aefc3816324918df7589404c895482f654518cc852e55414ff20e80dfb6eb631; `kratom-prereg-v1.0.zip` 61348e6a87bbd13bc8ad5f673c4a69ff016b9fafcaf7a64978011646d1216295; `llm_screener_prompt.md` 9cdeef328dfda32953e55e2326434b8711c21aa0280a420bee4ddbe5c72a80a9; `extraction_codebook.md` e8ab5b503f2743bc6a872acbebae8dd564585c4949ea5f25a59c9a68e3c69bbf. The same files are released unchanged with the data (GitHub, Zenodo) at submission.
- **Effect on the review:** none on the methods; the order registration → final search (15:04:44 UTC) → screening is kept.

**D2. AI passes interrupted and resumed (2026-11-21/22)**

- The two AI passes started on 2026-11-21 stopped after 441 (Opus) and 448 (Sonnet) records when the desktop application restarted; 9 and 16 calls had failed to start (Windows status 0xC0000142) and are retried on resume. The runner resumes from the label file (records already labelled are not sent again), with the same prompt, models and seeded order; concurrency 3 instead of 4. No record has two labels (checked).

**C1. Levels table completed before extraction (clarification, 2026-11-22)**

Protocol §13: the levels table is completed for every instrument found in the included studies before extraction, from development and validation papers; logged as a clarification, not a change of rule. Instruments in the 14 included reports: DSM-5 checklists, KDS, SDS, LDQ, the Thai SUDST and ASSIST (`forms/instrument_thresholds.csv`).
- **KDS:** the score system of Saingam et al. (2014; 16 items, 0–48) — bands 0–13 low or mild, 14–34 moderate, 35–48 high or severe — as applied and cited in two included reports (R0060; R2129, which prints the moderate band as 13–34). The development paper is not open access; its abstract gives the same cut-offs ("Two cutoffs were suggested: 34/35 for distinguishing moderate from high dependence and 13/14 for low from moderate", Saingam et al., 2014, 10.1080/08897077.2014.924464; checked 2026-11-22). The lowest band includes a score of 0 and is not a case; **L2-scale = moderate or high band (≥ 14)**. The high band is not L3, which stays DSM-5 severe only.
- **SDS:** no cut-off validated in people who use kratom was found; the authors' fixed cut-off is used and coded L2-scale (R1294: share scoring ≥ 6).
- **LDQ:** no validated kratom bands were found; L2-scale = the authors' medium or moderate band or higher; a count for the high band alone is not levelled (listed only).
- **SUDST** (Saengduenchai et al., 2023, 10.31584/jhsmr.2023932): 11 yes/no items, one per DSM-5 criterion; 2–3 low, 4–5 moderate, ≥ 6 high. Treated as a DSM-5 criteria checklist: L1 ≥ 2, L2 ≥ 4, L3 ≥ 6.
- **ASSIST:** as registered (high risk ≥ 27 = L2-screen; moderate 4–26 recorded, not pooled).

**D3. Closed full texts requested from authors (2026-11-22)**

- **Protocol (§11b):** open-access full texts only; authors are not contacted.
- **Change (R1's decision, 2026-11-22):** only 80 of 235 reports sought were open access, and the closed ones include the largest US study of kratom use disorder and the core Malaysian and Thai studies (31 of the 44 records R1 had labelled include at title and abstract). R1 requests copies of 15 closed reports from their authors (e-mail or ResearchGate full-text requests) and downloads by hand 5 open copies that the scripts could not reach (`fulltext/REQUESTS.md`).
- **Rules fixed before any copy arrives:** copies received by 2026-12-06 go through the same full-text procedure (the frozen AI proposal prompt, R1's decision, extraction and verification); the rest stay "reports not retrieved". Reports obtained this way are flagged (`source = author copy`) and tested in a sensitivity analysis (excluding them). The search, the screening decisions and the analysis plan do not change.
- **What was done (2026-11-23):** R1 downloaded 7 reports by hand (author-posted or repository copies found through Google Scholar and ResearchGate, and one repository thesis); 4 were eligible (R1255, R3639, R2844, R0243). R1 then decided not to e-mail authors, so no requests were sent and the cut-off of 2026-12-06 no longer applies. The 4 reports are flagged `manual_pdf` in `fulltext/retrieval_log.csv`; sensitivity analysis without them is reported.
- **Extraction corrections by R1 (2026-11-23):** ST13 (R2844) severe KDS band set to not_levelled, because mild and moderate were reported together and the share at KDS ≥ 14 cannot be built (C1); ST14 (R0243) leaf users set as the whole sample.
- **Analysis note:** with a 0% (ST14, ASSIST high risk 0/80) and a 100% sample (ST15, LDQ moderate or severe 293/293), `rma.glmm` did not converge for the Southeast Asia subgroup; the same binomial–normal model was fitted with `lme4::glmer` (bobyqa), as written in `analysis/analysis.R`.

**C2. GRADE rules (clarification, 2026-11-23)**

Protocol §17 names the domains; the thresholds were fixed in `analysis/grade.py` before rating: start high; downgrade one level for risk of bias (more than half of the samples "no" on JBI 2, 6 or 9), inconsistency (prediction interval wider than 20 percentage points; two levels if wider than 50), imprecision (CI half-width above 5 points), indirectness (more than half of the participants from advocacy- or vendor-recruited samples or samples selected for regular use) and publication bias (small-study association p < 0.10). Results: `analysis/results/grade.csv`.

**D4. Post hoc analyses (2026-11-23)**

Not in the protocol, labelled post hoc in the paper (`analysis/posthoc.R`): (1) within-study frequency gradient — any use disorder by daily dosing frequency in the largest sample (S11, Hill et al. 2024; logistic regression on 1–6 doses per day); (2) sex — odds ratio (male vs female) for any use disorder in the two samples that report it, not pooled (k < 3); (3) comparison with published pooled prevalences of cannabis use disorder among people who use cannabis (Leung et al., 2020; Dawson et al., 2024), descriptive only.

**D5. Web of Science and Wiley access added (2026-12-30/31)**

- **Protocol (§9, §11b):** Web of Science, PsycINFO and Embase were named as not accessible; open-access full texts only.
- **Change:** R1 gained access to Web of Science Core Collection and Wiley Online Library through the national subscription of Turan University. On 2026-12-30 Web of Science was searched with the kratom terms of the protocol, all editions, no limits (`search/runs/2026-12-30-wos/search_log.json`): 1,611 records, of which 1,355 were duplicates (1,354 matched records of the main search, one was repeated within the export) and 256 were new. The rules for duplicates, non-study records and concept B are those of `search/dedup.py` (`search/wos_update.py`). PsycINFO and Embase were not searched.
- **Screening:** 133 records entered screening: 124 new ones and 9 that the rules had removed in November because no abstract was available. Seventeen November records excluded without an abstract were read again with the abstract of Web of Science. The same two models with the frozen prompt labelled all 150 (labels sealed with SHA-256); at least one pass kept 23. R1 decided these 23 from a list with the proposal and its reason (`screening/decisions/wos_R1_2026-12-30.md`), confirmed in a message instead of the file: 4 duplicates of known records, 6 excluded by title, 13 reports sought, 2 read and not eligible, 11 not obtained. None of the 26 November records was kept.
- **Full texts:** three reports of the November search were obtained from Wiley (R2465, R2964, R3076) and one on the website of the United Nations Office on Drugs and Crime (R4247). None is eligible: three have no dependence measure for kratom, and in the fourth participants were selected for kratom addiction. The proposals were drafted by the assistant session from the full text, not with the frozen full-text prompt.
- **Effect:** no new study; results unchanged. The raw export is not shared (licence of the database).

**D6. Severity counts of one sample corrected (2026-12-31)**

- **What happened:** the converter of PubMed Central files dropped tables stored outside the article body. The text of Garcia-Romeu et al. (2020; S10, n = 2,798) therefore had no Table 2, and the extraction used the abstract: 56 people with moderate or severe disorder, no separate count for severe disorder. The draft said that the severity counts were probably in a table missing from the text, and this was not followed up when the values were verified.
- **How it was found:** a check of all 38 PubMed Central texts against the source files (2026-12-23) and an independent review of the manuscript (2026-12-30). Tables were missing from 16 texts; S10 is the only sample whose data change, and no exclusion changes.
- **Correction:** Table 2 gives no disorder 2,454, mild 276, moderate 51, severe 17, which add up to 2,798. Level 2 is now 68 of 2,798 (2.4%) instead of 56 (2.0%), and Level 3 is 17 of 2,798 (0.6%), missing before. The abstract and the table of the article disagree; the table is used because its categories add up to the sample.
- **Effect:** severe disorder, all samples, 5.1% (2.7–9.3; k = 5) → 3.4% (1.4–7.9; k = 6); North America 6.5% (4.2–10.0; k = 4) → 4.2% (1.7–9.9; k = 5); its certainty changes from low to very low (prediction interval wider than 20 percentage points, C2). Primary outcome 29.1% (6.9–69.4) → 29.4% (7.1–69.5). Any use disorder is unchanged. The first public version of the data and the preprint (November 2026) carry the earlier values.

**D7. An eligible study known only from its abstract (2026-12-31)**

- Singh et al. (2019, 10.2174/2405461503666180420120649; record R3180), a study of the benchmark set, reports in its abstract that almost all (99%) of 150 regular users in Malaysia met criteria for a use disorder related to kratom in the Mini International Neuropsychiatric Interview. The full text was not obtained, so by the protocol it is a report not retrieved. Because the result is extreme, it is named in the paper, and pooled prevalence of any use disorder is also given with it (148 or 149 of 150; `analysis/additional.R`). The demographics in the abstract are close to those of S12 (Leong Bin Abdullah et al., 2019), so the two reports may describe the same people; S12 is not in the pooled analyses.

**D8. Analyses added after the first version (2026-12-31)**

- **Pre-specified but left out of the first version, now run** (`analysis/additional.R`): exploratory moderators of Level 2 one at a time (§15b), the check of the multilevel model with `rma.mv` and cluster-robust inference (§15b), influence diagnostics (§15c), and logit prevalence against its standard error (§16). Two moderators had data for fewer than ten samples (share with non-prescribed opioid use; kratom-industry funding), one did not vary (JBI item 2) and one had a single sample in a category (JBI item 9). The comparison of case definitions announced and reported within studies (§16) was not done, because no study protocols were available.
- **Post hoc:** type of instrument added to the registered multilevel model in two codings, and the same model for estimates based on DSM criteria only; Hartung–Knapp intervals for the levels in North America; North America without the sample restricted to regular users and without the two largest samples; the companion report of S06 (238 of 357); S07 as classified by its author (4 of 10); S13 restricted to people who had used kratom in the past 3 months (0 of 9); shape of the frequency gradient in S11.
