<!-- SPDX-License-Identifier: CC0-1.0 -->
<!-- This file is dedicated to the public domain under CC0 1.0. -->

# forest-model-ledger: gap markers for the six undecided directions

CC0. Map of where to search. Not a test, not a score, not a prediction.

```text
status       MARKERS, dated 2026-12-28. PROPOSED until a second family reads them
asked by     JinnZ2, 2026-12-28: a marker on every undecided direction, so it is clear where to search
source       holdout/HOLDOUT_C.md (scored 2026-11-22, corrected 2026-11-24): 6 of 6 directions INDETERMINATE
             47 held-back studies, 2262 rows (after 2018) against 155 anchor studies, 3707 rows (to 2018)
not touched  predictions.json, the seals, the scores, any holdout file
spent        that holdout is used up. Nothing here re-opens it, and no result on those 47 studies is blind again
shape        RESEARCH_RENDER.md section 3 (field form), so tools/gap_index.py can list each marker
```

Three states, kept apart:

```text
UNDECIDED         measured; the 80% interval includes zero        <- all six markers
NO EFFECT FOUND   measured, and shown to be smaller than a stated size   <- none of the six; no size was ever stated
NOT MEASURED      no column, or nobody ran it                     <- written VOID or NOT RECORDED in a marker
```

Tags: OBSERVED = read in a named source or counted here; DERIVED = follows
from those; PROPOSED = untested. SAME DATA = a published result on this same
202-study dataset, holdout included: it is a lead, never independent support.

Exposure note: the paper behind the dataset (Jiang et al. 2024,
doi:10.1111/ele.14364) was not read in Phases A to C. It was read for this
file. A session that will seal a future prediction should not read the SAME
DATA lines first.

## Shared gaps: one fill, several markers

| gap | what is missing | markers it touches | what filling it does | first place |
|---|---|---|---|---|
| **S1 new studies** | studies after the dataset's search date, 2 November 2021 | 1 2 3 4 5 6 | the only way left to SCORE any of them; by size it is in reach for 1, 5, 6 | PubMed: 293 records since then; the 184-study list in Zuma et al. 2025 |
| **S2 fuller fit** | one fit with setting, duration, origin and control type together, run on each side of 2018 separately | 1 2 3 4 5 6 | EXPLAINS, scores nothing; needs no new data | `Open_code.R` in the same data record (listed in HOLDOUT_A.md, never fetched) |
| **S3 pot methods** | soil volume, watering, sterilisation method, inoculum share, storage | 1 2 4, and lab spread under all | separates lab from biology | supplement of Zuma et al. 2025 (sterilisation, inoculum, storage; not volume or watering) |
| **S4 species traits** | fungal type, litter lignin, years since introduction | 5 6 | replaces a stand-in label with the thing itself | FungalRoot (joined once, PR 335), TRY, First Records |
| **S5 unread column** | conditioning time: it IS in the file, as `Phase1.m.ori`, and no fit has read it | 3 | adds the duration the published fit found to matter | `holdout/anchor_studies.csv` |
| **S6 model parts** | a pathogen pool; a lignin effect that is not built in | 5 6, and the sign limit in 1 | lets the model make a real prediction there | `model/base.py`; new branch |

**The single gap that would close the most: S1, new studies.** [DERIVED]
All six need it to be scored, because the holdout is spent. By size it could
decide three: 1 (aridity), 5 (woody, read as fungal type) and, only just, 6
(origin). It would not decide 2 (rainfall) at the size on record, nor 3
(duration) or 4 (pot against field): those two need experiments built
differently, not more of the same.

```text
expected by now   about 35 Self-Sterilized and 75 Self-Other studies            [DERIVED, a rate and not a count]
                  = 5 years at the 2017-2021 medians of 7 and 15 a year (HOLDOUT_NEXT_DESIGN.md section 3)
against needed    1: 14   5 by fungal type: about 16   6: 31   2: 60   3: 432 or more   4: 6236 or more
```

How many studies each needs, if the pre-2018 size were true [DERIVED, the
formula of HOLDOUT_NEXT_DESIGN.md section 2; the two split columns are its
own numbers; the pooled column is the same arithmetic on the sealed
intervals]:

| marker | all rows | Self-Other | Self-Sterilized | had, all rows |
|---|---|---|---|---|
| 1 aridity | 30 | 68 | 14 | 47 |
| 2 rainfall | 129 | 261 | 60 | 47 |
| 3 duration | 1436 | 432 | 937 | 47 |
| 4 pot against field | 21400 | 6236 | not checkable | 47 |
| 5 woody against non-woody | 101 | 192 | 66 | 47 |
| 6 non-native against native | 79 | 166 | 31 | 47 |

The next sealed test is set to be split by control type (rule R2 there), so
the split columns are the ones to plan with. The assumption "the pre-2018 size is
true" already failed for 1, 2 and 6.

## OPEN QUESTIONS

### 1. EMPIRICAL — Aridity: does feedback get more positive where it is drier? (B1 AI)
**Gap:** the slope is clear before 2018 and gone after it, and nobody has separated climate from the change in methods.
**Knowledge state:** `UNKNOWN_ATM (measured, undecided: the two sides disagree)`
**Tested:** rr against the aridity index (low = dry). Anchor -0.2378 [-0.3342, -0.1271], 155 studies. Holdout +0.0407 [-0.0091, +0.0820], 47 studies. [OBSERVED]
**Why undecided:** MIXED RESULTS, not too few studies. Method mix moved with the date.
- 30 studies would have been enough at the anchor size; there were 47. [DERIVED]
- Ruled out as the cause, one at a time: one big site, climate range, control type (exploratory, PR 335 and PR 334). [OBSERVED]
- Still open: field rows went 0.040 to 0.203 and experiments over 6 months 0.077 to 0.342 between the sides. No fit has held those fixed. [OBSERVED]
- Watering in the pots: no column. VOID. The index describes the study site; what the pot plant felt is not in the file. [OBSERVED]
- SAME DATA: with origin and settings in the fit, feedback is more positive with aridity on all 202 studies together (Jiang et al. 2024). Same sign as the anchor. It was not split by date, so it cannot say whether the later studies agree. [OBSERVED]

**Research question:** with setting, duration, origin and control type held in one fit, does the post-2018 side still show no slope?
**Disciplines:** Soil ecology, meta-analysis, plant ecology
**Data sources:**
- EXISTING RECORD: same data record, Open_code.R (doi:10.5061/dryad.n2z34tn35)
- EXISTING RECORD: Zuma et al. 2025 supplement (doi:10.1080/17429145.2025.2529228) for pot methods
- EXISTING RECORD: drought experiments that set water on purpose: de Vries et al. 2023 review; Hassan et al. 2022 meta-analysis (doi not checked here), which reads the other way under short drought

**Method:** 1 run the fuller fit on each side separately, labelled exploratory. 2 add watering from the papers, VOID where unstated. 3 seal a new prediction inside Self-Sterilized on post-2021 studies.
**Expected deliverable:** two slopes with methods held fixed, then one sealed score.
**Falsifier:** on at least 14 new Self-Sterilized studies (68 Self-Other), an 80% interval that excludes zero decides the direction either way; one that includes zero and excludes -0.24 says the pre-2018 size does not carry.
**What it opens:** if it holds, whether the climate acts through the soil brought in or the water given. If not, what changed in the experiments around 2018.
**Status:** OPEN. Start with S2, then S1.

### 2. EMPIRICAL — Rainfall: the same question on yearly precipitation (B1 MAP)
**Gap:** rainfall is read as a second stand-in for dryness, with a weaker signal and too few studies to read it.
**Knowledge state:** `UNKNOWN_ATM (measured, undecided: the two sides disagree and too few studies)`
**Tested:** rr per 1000 mm. Anchor -0.1164 [-0.2236, -0.0118], 155 studies. Holdout +0.0373 [-0.0053, +0.0569], 47 studies. [OBSERVED]
**Why undecided:** MIXED RESULTS and TOO FEW STUDIES: 129 needed, 47 there. [DERIVED]
- Everything under marker 1 applies: same flip, same three causes ruled out, same method shift. [OBSERVED]
- NOT INDEPENDENT of marker 1: both come from the same site location. Closing 1 mostly closes 2. [DERIVED]
- SAME DATA: feedback more negative with more rainfall on all 202 studies (Jiang et al. 2024). Same sign as the anchor. [OBSERVED]

**Research question:** does rainfall say anything that the aridity index does not?
**Disciplines:** Soil ecology, climatology, meta-analysis
**Data sources:**
- EXISTING RECORD: marker 1 sources, same rows
- EXISTING RECORD: WorldClim 2.0 and Global Aridity Index v3, the two climate sources the dataset used

**Method:** 1 put both climate columns in one fit on the anchor side. 2 if rainfall adds nothing, fold this marker into 1.
**Expected deliverable:** keep or merge, with the number that decided it.
**Falsifier:** rainfall's interval includes zero once aridity is in the fit: merge into marker 1.
**What it opens:** one fewer direction to power in the next sealed test.
**Status:** OPEN. Waits on marker 1.

### 3. METHODOLOGICAL — Duration: does feedback grow with the length of the experiment? (B2)
**Gap:** the change per month is far smaller than the spread between studies, and the fit reads only one of the two clocks.
**Knowledge state:** `UNKNOWN_ATM (measured, undecided: wrong comparison for the size of the change)`
**Tested:** size of rr, sign dropped, per month of the growing phase. Anchor +0.0019 [-0.0040, +0.0076], 154 studies. Holdout -0.0006 [-0.0068, +0.0027], 47 studies. [OBSERVED]
**Why undecided:** COMPARED ACROSS STUDIES, where a WITHIN-STUDY series is needed.
- 1436 studies needed at the anchor size. More of the same will not do it. [DERIVED]
- Only 13 of 155 anchor studies vary the duration inside the study. Median 2.25 months; 11 studies run past 12. [OBSERVED, counted from anchor_studies.csv]
- The other clock, how long the soil was conditioned first, was never read. It is in the file: `Phase1.m.ori` holds a number for all 2591 greenhouse-conditioned anchor rows (74 studies) and the word Field for the other 1116. [OBSERVED] That the number is months is a reading of its values. [DERIVED]
- SAME DATA: longer conditioning made feedback more negative; growing-phase length had no significant influence (Jiang et al. 2024). "No significant influence" is not "no effect found". [OBSERVED]

**Research question:** in one soil and one species, harvested at several times, does the effect move, and on which clock?
**Disciplines:** Soil ecology, microbial ecology, experimental design
**Data sources:**
- EXISTING RECORD: holdout/anchor_studies.csv, column Phase1.m.ori
- EXISTING RECORD: Liu et al. 2024, three conditioning lengths by four plant ages, open data (doi:10.5061/dryad.41ns1rnq6)
- EXISTING RECORD: Ke, Zee and Fukami 2021, conditioning over more than 20 years in dunes, open data (doi:10.5061/dryad.tmpg4f4zd)
- EXISTING RECORD: Dostal 2025 on conditioning history (doi:10.1002/ecy.70205)

**Method:** 1 read the conditioning column on the anchor side, exploratory. 2 collect only studies with two or more time points. 3 compare inside each study, then across.
**Expected deliverable:** a table of within-study time series with both clocks.
**Falsifier:** within-study slopes whose 80% interval excludes zero decide it. To claim NO EFFECT, state the smallest monthly change that matters first; none is on record: VOID.
**What it opens:** which clock belongs in the model's lag, and whether a pot study can stand for a forest stand.
**Status:** OPEN. S5 is free and first.

### 4. EMPIRICAL — Pot against field: does the setting change the feedback? (B3)
**Gap:** almost no study grew the same plants in both, and the two things a pot changes push in opposite directions.
**Knowledge state:** `UNKNOWN_ATM (measured, undecided: too few paired studies, one column missing)`
**Tested:** greenhouse minus field. Anchor -0.0104 [-0.1289, +0.1155]; holdout -0.0379 [-0.1307, +0.0152]. [OBSERVED]
**Why undecided:** NO PAIRED CONTROL and a MISSING COLUMN.
- Anchor: 141 studies have greenhouse rows, 17 field, 3 both; 148 of 3707 rows are field. Holdout: 40, 9, 2. [OBSERVED anchor; DERIVED holdout, from the yearly table in HOLDOUT_NEXT_DESIGN.md]
- Self-Sterilized anchor rows are all greenhouse, so that half cannot be read at all: NOT MEASURED. [OBSERVED]
- In the model, removing neighbours pushes one way (+0.0007) and a small soil volume the other (-0.0015). A sum near zero hides both. [OBSERVED, HOLDOUT_B.md]
- Neighbours have a column (`Phase2.grow`). Soil volume has none: VOID. [OBSERVED]
- SAME DATA: the published fit reads field more negative than greenhouse (Jiang et al. 2024), so greenhouse minus field is positive there and slightly negative here. Different fit, same rows. S2 would show why. [OBSERVED]

**Research question:** for one species and one soil, does moving from pot to field change the effect once neighbours and soil volume are held?
**Disciplines:** Plant ecology, experimental design, soil ecology
**Data sources:**
- EXISTING RECORD: Forero et al. 2019, five studies and 36 species measured in both (doi:10.3389/fenvs.2019.00184); found no correlation, pot values larger. Part of it is already in the holdout
- EXISTING RECORD: Heinze et al. 2016, pot against field (doi:10.1007/s00442-016-3591-8); not opened here
- EXISTING RECORD: Beals et al. 2020, 29 field studies from 7 papers, data in its supplement (doi:10.3389/fevo.2020.00191)
- YOUR OWN DATA: pot volume, read from each paper's methods section

**Method:** 1 list every study with both settings. 2 fill pot volume and neighbours, VOID where unstated. 3 compare inside each pair only.
**Expected deliverable:** a paired table, species by setting, with volume and neighbours.
**Falsifier:** paired differences whose 80% interval excludes zero decide it. If the sign follows neighbours or volume instead, the question splits in two and this marker closes.
**What it opens:** whether pot results may be used for a forest at all. It bears on every other marker: 0.960 of anchor rows are greenhouse.
**Status:** OPEN. More unpaired studies will not close it (21400 needed).

### 5. EMPIRICAL — Woody against non-woody: is it the wood or the fungus? (B4)
**Gap:** the label "woody" stands in for fungal partner and slow litter, and neither is in the file.
**Knowledge state:** `UNKNOWN_ATM (measured, undecided: near the line, stand-in label)`
**Tested:** woody minus non-woody. Anchor +0.1000 [+0.0202, +0.1815]; holdout +0.0738 [-0.0036, +0.1397]. [OBSERVED]
**Why undecided:** TOO FEW STUDIES by a little, and a STAND-IN LABEL.
- Same sign both sides; the holdout interval crosses zero by 0.0036. 101 studies needed, 47 there. [OBSERVED; DERIVED]
- Exploratory swap to fungal type (ectomycorrhizal minus arbuscular, Self-Other): +0.38 before 2018, +0.12 after, both intervals clear of zero, and still there among woody plants alone (PR 335). Seen after the holdout was open: a lead, not a score. [OBSERVED]
- The model cannot be credited: its positive direction is built in (grass has no fungal partner there), and its own lignin pool moved the reading down. [OBSERVED, HOLDOUT_B.md]
- Litter lignin per species: no column. VOID.
- SAME DATA: ectomycorrhizal trees positive, arbuscular negative (Song et al. 2026). It uses these same rows, so it is not a second witness. [OBSERVED]

**Research question:** on studies outside this dataset, does fungal type carry the difference, and does lignin add anything after it?
**Disciplines:** Mycorrhizal ecology, forest ecology, trait ecology
**Data sources:**
- EXISTING RECORD: FungalRoot (doi:10.15468/a7ujmj); join code in PR 335, 98% of rows matched. Licence CC BY-NC, so no per-species table goes in this repo
- EXISTING RECORD: Bennett et al. 2017, 55 North American tree species (doi:10.1126/science.aai8212); check first whether it is already among the 202
- EXISTING RECORD: TRY plant trait database for litter lignin (doi:10.1111/gcb.14904); access by request

**Method:** 1 seal the fungal-type contrast, Self-Other, at the smaller size (+0.12), setting and duration fixed in the seal. 2 test on post-2021 studies. 3 add lignin.
**Expected deliverable:** one sealed score on fungal type, and a yes or no on lignin.
**Falsifier:** about 16 studies at the +0.12 size, if ectomycorrhizal species are as common in them as in the holdout (9 of 41). An 80% interval that includes zero there takes the lead away.
**What it opens:** the tree and fungus exchange term in the model, which has no field number behind it.
**Status:** OPEN. Closest of the six to a decision.

### 6. EMPIRICAL — Non-native against native: do newcomers do better in their own soil? (R5)
**Gap:** the effect was positive before 2018 and reversed after, the reversal shows under one control type only, and the model has nothing that could cause it.
**Knowledge state:** `UNKNOWN_ATM (measured, undecided: the two sides disagree, no mechanism in the model)`
**Tested:** non-native minus native. Anchor +0.1375 [+0.0438, +0.2389]; holdout -0.1385 [-0.3174, +0.0155]. [OBSERVED]
**Why undecided:** MIXED RESULTS, TOO FEW STUDIES, NO MECHANISM.
- 79 studies needed, 47 there. [DERIVED]
- Split by control (exploratory, PR 334): Self-Other +0.07 then -0.18; Self-Sterilized +0.48 then +0.06. The flip sits in Self-Other. [OBSERVED]
- The model has no pathogen pool, so it never made a prediction here: NOT MEASURED on the model side. [OBSERVED]
- Years since introduction, and whether the soil came from the home or the new range: no column. VOID.
- Where a paper did not state origin, the dataset's authors looked it up; the file does not mark which rows. [OBSERVED]
- Best placed for a paired read: 50 of 155 anchor studies hold both origins. [OBSERVED, counted]
- SAME DATA: non-native positive, native negative (Jiang et al. 2024). Same sign as the anchor. [OBSERVED]

**Research question:** inside studies that hold both origins, does the difference shrink with years since introduction?
**Disciplines:** Invasion ecology, plant pathology, meta-analysis
**Data sources:**
- EXISTING RECORD: First Records database, year each species was first recorded per region (zenodo.org/records/18759840)
- EXISTING RECORD: Diez et al. 2010, New Zealand: feedback more negative the longer ago a species arrived (doi:10.1111/j.1461-0248.2010.01474.x)
- EXISTING RECORD: Speek et al. 2015, 20 species in the Netherlands: no such trend (doi:10.1093/aobpla/plv021). The two disagree
- EXISTING RECORD: Cheng et al. 2025, 57 studies: whole soil life hit natives harder than exotics (doi:10.1007/s11104-024-06922-1); overlap with the 202 not checked

**Method:** 1 compare inside the both-origin studies only. 2 join first-record year by species and region. 3 add a pathogen pool as its own model branch before any model prediction.
**Expected deliverable:** within-study differences against years since introduction.
**Falsifier:** at least 31 new Self-Sterilized studies (166 Self-Other): an 80% interval excluding zero decides it. A difference that tracks years since introduction explains the reversal; one that does not removes that account.
**What it opens:** curiosity branch CB_R5_ORIGIN in HOLDOUT_C.md, and the first enemy term in the model.
**Status:** OPEN. S1 and S4.

## Order to work them [PROPOSED]

```text
1  S5   read the conditioning column                     free, file is in the repo          marker 3
2  S2   fuller fit, each side of 2018 on its own         free, needs the data record        all six, explains only
3  S1   list post-2021 studies, screen, code the columns the long pull                      all six, scores 1 5 6
        while coding, also write down: soil volume, watering, sterilisation, inoculum share,
        fungal type, home or new-range soil, years since introduction, coordinates of what
4  pairs only: both settings (marker 4), two or more time points (marker 3)
```

## What was not done

```text
not run        no fit, no refit, no new score. Counts here come from anchor_studies.csv and from printed tables
not opened     supplements of Zuma 2025, Forero 2019, Beals 2020; TRY; First Records; Open_code.R
read depth     Jiang 2024, Song 2026, Zuma 2025, Beals 2020: methods and results passages
               Forero 2019, Liu 2024, Ke 2021, Dostal 2025, Diez 2010, Speek 2015, Bennett 2017, Cheng 2025,
               de Vries 2023, Hassan 2022: abstract only.  Heinze 2016, TRY: title only
S1 count       293 = PubMed records with "plant-soil feedback(s)" in title or abstract, published from
               2021-11-03, counted 2026-12-28. Any article type, unscreened; how many are usable is VOID
overlap        whether any named study is already among the 202 was not checked except where stated
languages      searched in English only; the dataset's authors also searched in Chinese
```

## Provenance

```text
written        2026-12-28 by a Claude session (Anthropic family) for JinnZ2. Second family: none yet
numbers        HOLDOUT_B.md, HOLDOUT_C.md at 7bec3751 (PR 332)
               EXPLORE_DENOMINATOR_GROUPS.md, EXPLORE_MISSING_COLUMNS.md at 5e55a057 (PR 334, 339; open)
               EXPLORE_NEXT_STEPS.md, HOLDOUT_NEXT_DESIGN.md at 124bff1e (PR 335; closed as a record, unmerged)
observer slots null
```

CC0.
