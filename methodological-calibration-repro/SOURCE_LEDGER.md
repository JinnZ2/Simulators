# Source ledger for the empirical arms

Status: every value under empirical/ is a Kimi transcription, not checked against the PDFs.

OBSERVED: the transcription is K1d_TABLES_Kimi-K3.txt, sha256 feb4ad9fba6ebc5c8bf1b635e4316ee085f1f72300bb226ab45f360683327df1. It is at JinnZ2/JinnZ2 commit d406f88, under audit/work-orders/2026-12-02/. Claude relayed it, and it is Kimi K3 (K3 Max)'s reply as pasted by the repo owner, 2026-12-02 15:11 CST.

Read statuses as Kimi reported them in K1d Table A (OBSERVED as relayed; Perplexity did not check them):
- Foken 2008, Ecological Applications 18(6):1351-1367: READ IN FULL (PDF). Used in EMP-MG001-E01, E02, E03.
- Wilson et al. 2002, Agric. For. Meteorol. 113:223-243: READ IN FULL as a text render, but the per-site tables are image-only. Used in EMP-MG001-E02, E04 and EMP-MG003-E01. The per-site rows are BLOCKED (EMP-MG001-E05).
- Treadway & McCloskey 1987: READ IN FULL (PDF). No citation-chain records were transcribed, so EMP-MG002-E01 is BLOCKED (NOT_ACQUIRED).
- Sargent WP48: READ IN FULL (OCR). Dunn 2005 and Vansina 1985: read. None of the three is used here.
- Bartlett 1932 and Allport & Postman 1947: UNREAD. Not used.

PROPOSED: the candidate list in E01 and E03 (COMPONENT_MEASUREMENT_ERROR, UNMEASURED_STORAGE_OR_SINK, LANDSCAPE_SCALE_TRANSPORT) is declared by this fixture. It is not transcribed from a source, and the inventory is OPEN_ENDED.
PROPOSED: EMP-MG001-E02-b rests on an assumption I declared myself: random error in (Rn - G - S) equals the 20% upper bound for net radiation in Table 1. It is a conditional case, not a claim about the sites.
VOID: what the "+-" values in Wilson mean (SE or SD); whether Foken Table 1 errors are random or systematic; the upper bound of Wilson's r2; the closure definition of Aubinet et al. 2000.
