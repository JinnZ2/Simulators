<!-- SPDX-License-Identifier: CC0-1.0 -->
<!-- The notes in this file are dedicated to the public domain under CC0 1.0. The sources keep their own licences, named below. -->

# forest-model-ledger: what the listed supplements hold

Notes for the gap markers in OPEN_QUESTIONS.md. Read 2026-12-28. Not a test,
not a score. Values are the sources' own [OBSERVED] unless tagged.

```text
source                              opened?          read depth                                licence        in this repo
Zuma 2025, Information 1 (.docx)    OPENED           whole file                                CC BY 4.0      notes only
Zuma 2025, Information 2 (.xlsx)    OPENED           all 184 rows, all 22 columns              CC BY 4.0      45 rows, supplements/
Forero 2019, Table 1 (.docx)        OPENED           whole file                                CC BY          notes only
Forero 2019, raw data (.csv)        OPENED IN PART   data key whole; first 100 or so rows      CC BY 4.0      link only
Beals 2020, Data Sheet 1 (.xlsx)    OPENED IN PART   column key; 8 rows whole; names of others CC BY          link only
Jiang 2024 data record, README      OPENED           whole file (column key)                   CC0            notes only
Jiang 2024 data record, Open_code.R NOT READ         see below                                 CC0            nothing
First Records v4.0                  PAGE ONLY        record page; no data file opened          CC BY 4.0      nothing
Heinze 2016                         ABSTRACT ONLY    paper sits behind the publisher           not checked    nothing
TRY plant traits                    NOT READ         access needs an account and a request     not checked    nothing
```

"Link only" where the licence would allow a copy: the file could be read on
screen here but not saved byte for byte, and a retyped copy of thousands of
rows is not the source.

## 1 Zuma et al. 2025: pot methods, study by study

Paper doi:10.1080/17429145.2025.2529228. Files read from the author's own
deposit, doi:10.17632/s8n5w724mf.1 (CC BY 4.0, February 2025). The journal's
copy sits under CC BY-NC 4.0 and may differ: its spreadsheet is listed at 56 KB, the
deposit's at 50.9 KB. The two were not compared.

```text
holds        184 two-phase greenhouse studies, published 2002 to 2024. One row each
columns      title, year, authors, plant types, soil origin, sieve size, sterilisation method,
             temperature or dose, minutes, inoculum, its storage (kind, days, temperature,
             moist or dry), live to sterile ratio, contents, response to sterilising, nutrients
does NOT     pot volume or soil mass; watering; experiment length; DOI; climate or coordinates;
hold         fungal type; any effect size
```

**What it fills.** Sterilisation and inoculum share for S3. It does not fill the two
pot facts markers 1 and 4 need most, watering and soil volume: those are still
VOID and have to be read from each paper.

**What it gives S1.** 45 of the 184 are dated 2022 to 2024, after the dataset's
search ended: 27 autoclave, 14 gamma, 4 steam; 14 give no ratio; 17 state a
sterile against live comparison. [OBSERVED, counted] They are in
[`supplements/zuma2025_studies_2022_on.csv`](supplements/zuma2025_studies_2022_on.csv).
By title alone, 10 bear on marker 5, 6 on marker 6, 3 each on 1, 2 and 3,
1 on 4. [DERIVED, a guess from titles; the papers were not opened]

**Held back on purpose.** The source also says which way each study's sterile
comparison came out. Those are outcomes of studies a future sealed prediction may be scored on,
so they are not copied. This session has seen them; the session that
seals next should not open that column.

**Flaws seen in the source.** [OBSERVED]
- Row 66 carries the authors of row 88 on a microplastics title: first author not usable.
- Row 75's ratio reads "01:10:00", a spreadsheet clock reading of a ratio.
- The screening note excludes 190 of 376 papers and keeps 184; 376 less 190 is 186. The paper says 192, which fits.
- The search ran to April 2024, so 2024 is part of a year.

## 2 Forero et al. 2019: the same plants in pots and in the field

Paper doi:10.3389/fenvs.2019.00184. Raw data for two of the five sites:
doi:10.26078/52k0-jr94 (Utah State University, CC BY 4.0, 278 kB, columns: pot or
plot, first plant assigned and actual, its growth, second plant, self or other, its
biomass in grams, site, field or greenhouse). Winthrop: doi:10.15142/T3XM19.
Berlin: doi:10.5061/dryad.r7c23. Potsdam: on request to its author.

```text
site          pot volume    live soil  pot run, months      field run, months    pots / plots  field plants
Berlin        1.4 or 3.1 L  23%        4                    0.5 of the same 4    80 / 160      same pots, moved outside
Cedar Creek   1 L           10%        6 then 6             24 then 24           2282 / 2066   sown plots 0.75 x 0.35 m
Jena          1 L           10%        8 then 3             24 then 24           239 / 345     sown plots 0.75 x 0.35 m
Potsdam       0.41 L        100%       2.3                  2.5                  90 / 89       3 of each species a plot
Winthrop      1 L           5%         3 then 3             48 then 32           216 / 315     sown plots 1.5 x 1.5 m
```

**What it fills.** Pot volume for five paired sites: the first values for the
column marker 4 lacks.

**What it changes.** The pairs are not matched on time. At Cedar Creek, Jena and Winthrop
the field run is 3 to 16 times the pot run (first phase 4, 3 and 16 times; second 4, 8 and about 11). [DERIVED] So setting and duration
move together there, and "pot against field" cannot be read apart from "short against
long". Only Potsdam matches (2.3 against 2.5 months). Berlin's field arm is pots
moved outside for the last two weeks, so soil volume stayed the same.

**Water.** Field plots were watered in the first year at Cedar Creek (weekly) and
Jena (twice weekly). Greenhouse watering is not stated: VOID.

**Flaws seen in the source.** [OBSERVED]
- The growth form column of its species table is wrong in places: *Andropogon gerardii* (a grass) is a "Legume", *Amorpha canescens* (a legume) is "C3". Do not join on it.
- Two climate values for one site: Cedar Creek rain 788 mm in the text and 753 mm in the table; Jena 9.5 and 8.6 degrees C.

## 3 Beals et al. 2020: competition, stress and setting

Paper doi:10.3389/fevo.2020.00191 (CC BY); the spreadsheet is on its page.

```text
holds        one row a record: citation, DOI, field or greenhouse, coordinates, kind of feedback
             test, competition or stress treatment, how and where the soil was conditioned, weeks
             of growth, species, family, life form, means, spread and N in all four cells
does NOT     pot volume; watering except where water was the treatment
hold
```

**What it fills.** Marker 4: growth with and without neighbours, inside one study, with setting
recorded. Marker 3: weeks of growth. It carries DOIs, so overlap with the 202 can
be checked by name.
**Still VOID.** Which of its 7 field papers also ran pots. The rows were not all read.

## 4 The dataset's own record (Jiang et al. 2024)

doi:10.5061/dryad.n2z34tn35, mirrored at zenodo.org/records/10403125. The README names
every column. It settles one reading that was only inferred: `Phase1.m.ori` is
the conditioning time **in months**, or the word Field.

**Open_code.R stays NOT READ.** 33 kB, CC0, md5 c1ddef33827401be7eca4e66b1fd8fe6. Four ways tried on
2026-12-28: one reader was refused by the mirror (HTTP 403), a second hit its own rate limit twice, the
browser downloaded the file but could not show it, and Dryad asks for a
login to download. Anyone with a browser can open it.

## 5 First Records v4.0

doi:10.5281/zenodo.18759840, CC BY 4.0, February 2026. Taxon, location, invasion
status, year first recorded and, new in this version, a confidence level for each
record. Mostly by country. Main file 16.0 MB. Not opened: how many of the 202
studies' non-native species it covers is VOID.

## 6 Heinze et al. 2016 (abstract)

doi:10.1007/s00442-016-3591-8. Three grasses, pots and field at the same time on the
same field soils. Feedback differed between pot and field in almost every
comparison; in the field all three grew best on soil from the mixed community. It is
the Potsdam site in Forero et al. 2019, so it is not a second witness beside that
paper. [DERIVED, from Forero's citations] It and Schittko et al. 2016 (Berlin) are
already among the 155 anchor studies. [OBSERVED, by name]

CC0 for these notes.
