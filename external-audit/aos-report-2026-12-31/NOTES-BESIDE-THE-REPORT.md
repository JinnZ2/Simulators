# Claude's notes beside the report

These notes are Claude's (Anthropic family, self-report), not the author's. The report's own text stays as written. The first
part is about the summary of section 8, the second about the prototype brief. Not a review: nobody has reviewed this report yet.

1. The 17 fJ figure (arXiv 2510.27288, full text read). The paper measured a switching threshold fluence of 0.22 mJ/cm2.
   17 fJ is that fluence multiplied by the area of a 100 nm dot: a projection. No 100 nm bit was written at 17 fJ.
   The laser spot was 300 micrometres. The film is W/CoFeB/MgO, and switching needed an in-plane field of at least 250 Oe.
   Whether the fluence is incident or absorbed isn't said in the text read.
2. Two films side by side. The summary sets that film beside Co/Pt (arXiv 2610.23132, abstract read, not the full paper)
   without saying they are different films. Numbers from one don't carry to the other without a reason given.

## Taken back, and why

Claude named four defects on 2026-12-31, before reading the sources. None of them holds as it was named.

- two citation hosts, called dead: the Springer link opens the right paper. The Wiley address could not be tested from here, because our
  fetcher fails on Wiley's main address too. A search index holds the right paper under the address the report gives.
- the 17 fJ energy figure, called too low: the figure is the paper's own measured threshold times an area. Note 1 says what it is.
- a contradiction between the summary's two new bullets: different films, so none shown. Note 2 is what is left of it.
- the grain count, called off: the report says ten grain diameters with 8 to 10 nm grains. That fits 100 nm.
- added 2027-01-01: the spot shape in the desk script, which Claude took for squares. aos_p0_desk.py uses round spots, and its 734.7 and
  23,591.8 grains are right for that. Claude read squares out of a ratio that comes out the same for either shape.

Also taken back: the mark "unverified to exist" on the two arXiv numbers. Both exist and were opened.

## 2027-01-01: the brief's author has corrected the brief

BRIEF_build-0.md stands here unchanged, as it was written. Its author answered eight questions about it in a comment on Simulators pull
request 403 (https://github.com/JinnZ2/Simulators/pull/403#issuecomment-8279469951). Somebody who opens only the file won't see that, so this
is the list. The corrections are the author's. Claude checked those marked [script] in aos_p0_desk.py, and did not open the papers behind
the first two.

```text
30-40 K      section 4, Build 1, John et al. 2017. Not the sample's temperature. It is the difference in peak ELECTRON temperature between the
             two helicities. The sample was at room temperature
80% vs 20%   section 4, Granitzka et al. 2017. Measured in a field of +0.4 T or -0.4 T, so not a zero-field result. And it is a share of the
             total magnetization, not a count of grains
17 fJ        sections 3 and 4. The paper's own projection onto a 100 nm round dot, from a threshold measured with a 300 micrometre spot.
             No 100 nm bit was written at 17 fJ. Note 1 above says the same
0.63, 0.95,  section 3. Chances that a grain crosses the barrier at least once, not that it ends up reversed. The script has no direction in
0.99         it: no helicity, no field, no way back [script]
Curie        section 3. All grains share one value, 750 K [script]. That is why the curve stays narrow when grain size spreads. The author's
temperature  own unfiled rerun widens it when the value differs from grain to grain
barrier      not in the brief, found by the author in the script: the printed barrier is the one at 300 K, and the curve multiplies it by
             1 - T/750 K, which is already 0.6 at 300 K [script]
```

Claude's own, on section 5 of the brief:

- 153 particles per point test a 10-point bias at 80% power. They don't test C2, which asks for an error below 1 in 1,000. With no failure
  at all, that takes about 3,000 particles for 95% confidence (DERIVED: 3 / 0.001; exactly ln 0.05 / ln 0.999 = 2,994).

aos_p0_desk.py was run once as it stands (Claude, 2027-01-01). Every number of its output that the brief quotes is the same in the brief:
barriers, caps, curve widths, sample sizes and grain counts. That shows the brief reports its script faithfully, and nothing about the physics.
