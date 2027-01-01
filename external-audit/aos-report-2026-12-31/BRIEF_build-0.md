# Grain-scale all-optical switching: prototype needs and the minimal build to prove

Desk prototype and build brief, 31 December 2026. Companion to the deep-research report and to `aos_p0_desk.py` (Build 0, runs in about a minute, no data files).

## 1. The claim on trial

The research chain narrowed the question to four unmeasured quantities: the effective write field at one grain, the per-grain switching-probability curve, the absorbed energy per bit, and antenna endurance. A prototype does not need to answer the whole storage question. It needs to answer one proposition:

> **C1.** At 300 K and zero applied field, one structured femtosecond pulse (or a short pulse train) reverses the remanence of a defined granular-FePt cell whose footprint is a stated small number of 8–10 nm grains, and the per-grain switching probability at that fluence can be stated with a confidence interval and a calibrated absorbed energy per bit.

and its stronger form:

> **C2.** A single pulse addresses one grain with probability of error below 10^-3 while every neighbouring grain stays below 10^-3.

C1 is the claim the literature has not established; C2 is the claim a memory needs. C2 can be false while C1 is true, and that outcome would still be worth publishing: it would say the cell, not the grain, is the unit.

Falsifiers, stated now so the experiment cannot drift:

- F1: at zero field and 300 K, granular FePt shows no remanent single-shot reversal at any fluence below damage. The material fork wins; the antenna must deliver 10 T or nothing.
- F2: reversal occurs but per-grain probability stays strictly between 0 and 1 at every fluence that does not damage the medium. The ratio reading is confirmed; single-pulse deterministic grain write is falsified for this stack.
- F3: the antenna or the medium fails (melts, oxidises, anneals) before the switching window opens. The route ends at the endurance wall.
- F4: neighbouring grains switch at the same fluence as the addressed grain (crosstalk). "Bit" is undefined at that pitch.

## 2. What the prototype must return

- A switching-probability curve P(F), with the number of grains counted at each point and the statistical method stated. Ensemble P over a patch is acceptable as an intermediate result only if the grain count under the patch is reported (Build 0 below gives that count for each footprint).
- The optical map: the absorbed energy-density distribution over the patch, measured or modelled, not the incident fluence alone. Build 0 shows the ensemble transition width is set by the spread of absorbed energy among grains.
- Absorbed energy per switched grain and per bit, with the measurement that justifies "absorbed".
- Endurance: number of pulses before the antenna or medium changes; and a crosstalk test at defined pitch.
- Optionally the effective field at the grain, inferred from the fluence dependence against a known applied field.

Definitions used in this brief: "deterministic" means P ≥ 1 − 10^-3 at the chosen fluence with the lower bound of the confidence interval above 0.999; "ratio" means max P over the damage-free window lies inside (0.01, 0.99); "bit" means one addressable cell whose pitch is stated.

## 3. What the desk prototype already settles (Build 0)

`aos_p0_desk.py` is a deliberately simple single-barrier model: a Stoner–Wohlfarth grain, thermally activated over one barrier during the hot window of the pulse, P = 1 − exp[−A exp(−Δ_eff)], with A = t_hot/τ0 the number of switch attempts inside the hot window, Δ_eff = Δ0 (1 − T_peak/T_C), Δ0 = Ku V / kT, log-normal grain diameters (σ_D/D = 0.18), and a log-normal absorption factor per grain. It is not a prediction of all-optical switching; it is a sizing tool. Its outputs, computed this session:

- Barriers at 300 K, Ku = 4.5 MJ/m³ (granular FePt values: 8–10 nm grains, σ_D/D ≈ 18%, Tc ≈ 750 K, Ku ≈ 4.5 MJ/m³, single crystal 6.6 MJ/m³; [Weller, JVST B 2016](https://pubs.aip.org/avs/jvb/article/34/6/060801/103138/Review-Article-FePt-heat-assisted-magnetic)): 4 nm → 36 kT (53 kT at Ku 6.6); 6 nm → 123 kT (180); 8.4 nm → 337 kT (495); 10 nm → 569 kT (834). The 60 kT retention criterion is [Weller & Moser, 1999](https://research.ibm.com/publications/thermal-effect-limits-in-ultrahigh-density-magnetic-recording). A diameter spread of 18% gives a barrier spread of 54% if V ∝ D³.
- Attempt budget is the first hard number. A single pulse with one attempt (A = 1, i.e., a hot window of about 1 ps with τ0 ≈ 1 ps, the order expected for a 200–300 fs pulse in a metal film) caps the switching probability at 1 − e^−1 = 0.63 even with the barrier fully collapsed. A = 3 caps it at 0.95. Reaching P = 0.99 requires A ≥ 4.6; at A = 10 the residual barrier must be ≤ 0.78 kT; at A = 100 it must be ≤ 3.1 kT.
- Reading: a deterministic single-pulse write at 8.4 nm grain size cannot rest on thermal activation alone with a 200 fs pulse unless the barrier is essentially driven to zero (T_peak ≈ Tc) or the hot window holds several attempts. This is consistent with what the literature shows: deterministic toggle in the on-chip device required pulse trains ([Nature Nanotechnology, 2026](https://www.nature.com/articles/s41565-026-02281-3)), and granular FePt saturates only after 15–120 pulses ([John et al., 2017](https://www.nature.com/articles/s41598-017-04167-w)). The two design levers are therefore the hot-window duration (pulse duration and cooling, heat-sink design) and the absorbed-energy uniformity. A single fs experiment must measure both.
- Ensemble transition width. With the intrinsic 18% size spread alone (no absorption spread), the switching curve is nearly a step (F90/F10 = 1.02–1.03 in the model) because the grains wait until the barrier is nearly gone near Tc, where the initial Δ0 spread no longer matters. The width is set by the spread of absorbed peak temperature across grains, σ_lnA: at A = 10, F90/F10 = 1.14 for σ_lnA = 0.05, 1.47 for 0.15, 2.16 for 0.30. For comparison, the 2026 simulation of waveguide-driven switching reports a toggle plateau only 0.859 wide across a 2.4× fluence window ([arXiv 2608.22969](https://arxiv.org/abs/2608.22969)). The prototype's most valuable diagnostic is the absorbed-energy map, not the mean fluence.
- Sample sizes. To resolve a texture bias of 2, 5, 10, 20 percentage points in per-grain probability at one fluence (one-sided α = 0.05, power 80%, p0 = 0.5) needs about 3,863, 617, 153 and 37 grains per arm respectively. Anything that reads a single grain at a time, or a sparse particle field, needs ≥ 153 particles per point for a 10-point effect; a synchrotron field of view of 10⁴ grains gives ample statistics at one fluence but not at many.
- Footprints in grain counts (hex packing, 61.6 nm² per grain): a 10 nm cell is about 1.3 grains; 20 nm about 5; 100 nm about 128; 240 nm about 735; 500 nm about 3,200; 1.36 µm about 23,600. So the demonstrated 240 nm plasmonic switching spot ([Nano Letters, 2025](https://pubmed.ncbi.nlm.nih.gov/40098562/)) is a 700-grain ensemble average, and the UCSD 1.36 µm spot is a 24,000-grain ensemble average. Neither is a grain-scale proof, and both should be described that way.
- Energy sanity check. The one published energy-per-bit figure found, 17 fJ per 100 nm bit in a preprint ([arXiv 2510.27288](https://arxiv.org/abs/2510.27288)), equals 0.17 mJ/cm² if incident on a 100 nm square. That is below the 0.5–11 mJ/cm² class of published single-pulse thresholds (0.5 mJ/cm² with nanodiscs, [Parchenko et al., 2025](https://ui.adsabs.harvard.edu/abs/2025AdPhR...600083P/abstract); 1.77 mJ/cm² in [MRS Bulletin, 2026](https://link.springer.com/article/10.1557/s43577-026-01253-1); 8–11 mJ/cm² in the XFEL granular FePt work, [Granitzka et al., 2017](https://escholarship.org/content/qt7559p8zx/qt7559p8zx_noSplash_cbdc13ecb7e7b7e936a59405f6096774.pdf)). Either the bit is written differently (pulse-train edge, pre-heated medium), or the number is a different quantity. Build 2 must define its energy number explicitly or it will repeat this ambiguity.

## 4. The minimal build

The shortest path is not a new microscope. Three rigs already exist and the prototype borrows them: a single-particle femtosecond excitation test bed under photoemission electron microscopy, which has already produced a negative result; plasmonic nanoantenna arrays on ferrimagnet films, which already localize switching to 240 nm; and HAMR-grade granular FePt media, whose numbers are public. The build is ordered so that each stage is cheaper than the next and each can stop the project.

### Build 1 — single-shot, zero-field, room-temperature granular FePt with a diffraction-limited spot

The cheapest falsifier, and the only stage that needs nothing but a laser lab with magneto-optics.

Needs: a granular FePt film (8–10 nm grains, 10 nm thick, perpendicular, capped); a femtosecond source around 1030 nm (Yb:KGW amplifier, 200–300 fs, 10–100 kHz, single-shot gating by pulse picker) or 800 nm if that is what the host lab has; helicity control (quarter-wave plate) and an energy monitor; a 50×–100× objective; a polar magneto-optical Kerr microscope for readout; an out-of-plane or in-plane field coil for the control run only; a photodiode on the beamline to prove that exactly one pulse arrived.

Procedure: saturate the film; apply one pulse at zero field and 300 K; read the remanent Kerr image; repeat across fluence and helicity; confirm that the switched spot is remanent after minutes and not a transient demagnetized patch.

Pass: a single pulse at zero field and 300 K produces a remanent switched spot, with a threshold fluence and a helicity or polarity dependence, or the branch ends (F1). The spot is about 1 µm, so this is an ensemble of ~20,000 grains; no grain-scale claim follows.

This is not known to be in the record: the closest granular FePt results are multishot helicity-dependent switching after 15–120 pulses with MCD change of ±2.5% at 30–40 K ([John et al., 2017](https://www.nature.com/articles/s41598-017-04167-w)) and partial switching statistics under an XFEL pulse train, 80% vs 20% of grains at 8–11 mJ/cm² ([Granitzka et al., 2017](https://escholarship.org/content/qt7559p8zx/qt7559p8zx_noSplash_cbdc13ecb7e7b7e936a59405f6096774.pdf)).

### Build 2 — one antenna, one pulse, one patch (the minimal proof unit)

This is the smallest build that can return C1 for a localized spot, with energy calibration, endurance and crosstalk.

Needs: the Build 1 fibre plus a plasmonic antenna array written on the granular FePt by electron-beam lithography and lift-off (gold nanobars or nanodiscs, 30–100 nm, array pitch 0.5–10 µm; geometries and layer stacks follow [Sidiropoulos et al., 2025](https://pubmed.ncbi.nlm.nih.gov/40098562/) and [Parchenko et al., 2025](https://ui.adsabs.harvard.edu/abs/2025AdPhR...600083P/abstract)); a magnetic force microscope for remanent readout of each antenna patch (before/after), because a single antenna patch is below the Kerr resolution; optional cross-check by Kerr on arrays; a transmission/absorption measurement on a sister film to convert incident to absorbed energy.

Procedure: deliver one pulse per antenna at each fluence; read the switched patch at each antenna; count the fraction of antennas whose patch reversed (this is the ensemble P(F)); image a few patches at higher resolution to measure the patch diameter; run endurance (10² to 10⁶ pulses on one antenna at threshold); run a crosstalk test with antenna pairs at 1×, 2× and 4× the patch diameter, writing one and reading whether the neighbour switched; thermal test: pulse pairs at fixed spacing to measure heat accumulation.

Pass: zero-field, 300 K, single-pulse reversal of the patch with P_patch(F) reaching ≥ 0.99 inside the damage-free window; the patch diameter stated; absorbed energy per switched patch and per grain divided by patch grain count; the antenna survives the endurance test at the fluence that writes; crosstalk below 1% at the chosen pitch.

Does not prove: per-grain probability inside the patch. The patch is ~100–250 nm, 130–740 grains. It also does not test a grain-cell pitch.

Anticipated failure mode to design against: damage before switching. Single-particle work on isolated 8–20 nm Co particles under single femtosecond pulses found no deterministic or stochastic reversal up to intensities where films switch, and at higher fluences a photochemical reaction with the protective layer changed the magnetic properties irreversibly ([Savchenko et al., 2020](https://arxiv.org/abs/2007.04011)). Encapsulation, a low-fluence antenna-enhanced window, and annealing-control of the medium (light at high fluence permanently raises the coercive field of Co/Pt multilayers, [Soldatov et al., 2026](https://arxiv.org/abs/2610.23132)) are the things the sample design must handle.

### Build 3 — the single-grain test bed (the decisive C2 proof)

Needs: isolated L₁₀ FePt nanoparticles 8 nm across (monodisperse, highly coercive synthesis exists, from SiO₂-nanoreactor routes; [Chemistry of Materials, 2006](https://pubs.acs.org/doi/10.1021/cm0616634)) dispersed sparsely on a membrane, each coupled to one antenna; either (a) low cost: AC-field-modulated MFM, which has resolved the field-dependent magnetization of individual ~10 nm iron-oxide particles ([Scientific Reports, 2016](https://www.nature.com/articles/srep22467)), or (b) higher resolution: X-ray photoemission electron microscopy with magnetic contrast, the same architecture that produced the Co single-particle result ([Savchenko et al., 2020](https://arxiv.org/abs/2007.04011)). Variable temperature is optional; the claim is at 300 K.

Procedure: locate individual particles; record their direction; deliver one pulse to a registered antenna; re-image the same particles; repeat over fluence for at least several hundred particles per fluence; compare against neighbours with no antenna.

Pass: a per-grain P(F) with the sample sizes from Build 0; either a fluence where addressed grains reach the deterministic bound and neighbours stay below it (C2 holds), or P stays interior across the window (F2, ratio confirmed and C2 falsified for granular FePt).

What this still does not prove: a manufacturable device. It does establish the per-grain physics that every later build depends on.

### Build 4 — on-chip integration (do only if Build 3 succeeds)

The integrated generator exists: silicon nitride waveguide delivery to a sub-micrometer Co/Gd Hall cross with 90% contrast, deterministic toggle under pulse trains, stochastic when the cross is enlarged ([Nature Nanotechnology, 2026](https://www.nature.com/articles/s41565-026-02281-3)); tunnel-junction readout of single-shot switching exists ([arXiv 2510.25102](https://arxiv.org/abs/2510.25102)); a 17 fJ per 100 nm bit claim exists as a preprint ([arXiv 2510.27288](https://arxiv.org/abs/2510.27288)). A Build 4 programme on a patterned diffractive or plasmonic structure in front of a Hall cross, or on FePt-like high-anisotropy films in MTJ stacks, would test the readout and the cell pitch. It is not the minimal proof because its bit is 100 nm, about ten grain diameters, and its medium is a low-anisotropy ferrimagnet, not the granular medium the claim is about. A device-level demonstration on that platform would establish integration, readout and energy accounting, not the grain-scale claim. Treat it as an integration path that follows the proof, not as the proof.

## 5. What "prove" looks like in numbers

For C1 (Build 2): P_patch(F) over ≥ 10 antennas per fluence point, reaching ≥ 0.99 inside the damage-free window; patch diameter and absorbed-energy map stated; endurance ≥ 10⁵ pulses at threshold; crosstalk below 1% at twice the patch diameter. The absorbed energy per bit is the total absorbed energy per patch divided by the number of switched grains, with the measurement that justifies the absorption fraction.

For C2 (Build 3): per-grain P(F) over ≥ 153 particles per fluence point (to resolve a 10-point bias at 80% power), and either P ≥ 0.999 with the lower confidence bound above it, or the reported interior maximum. Room-temperature, zero-field, with the neighbour-grain error rate at a stated pitch.

For "the claim is false" (the publishable negative): the same data showing P(F) stays in (0.01, 0.99) below damage, at 300 K and zero field. That result would confirm the ratio reading and redirect effort to cells, pulse trains and heat-sink design.

## 6. Kill-early gates

1. Build 1: does single-shot, zero-field, room-temperature reversal exist in granular FePt at all? If not, no amount of antenna engineering changes the material answer.
2. Window test: threshold fluence versus damage fluence of the antenna and the medium. If damage comes first, the route is closed (F3).
3. Crosstalk: at what pitch do neighbouring grains switch or lose retention? If pitch is larger than the patch, the "bit" area is set by heat, not by the antenna.
4. Accumulation: pulse pairs at realistic spacings (1–100 µs) to see whether heat accumulates and raises the baseline temperature; HAMR media use heat-sink layers for this and AOS has no published equivalent test.
5. Encapsulation: the Savchenko damage result must be excluded on the granular film and on particles before any positive result is trusted.

## 7. Cost and who has the pieces

No new physics instrument is required for Builds 1–2. The kit is a shared femtosecond laser and magneto-optics laboratory, one electron-beam lithography run (outsourced if needed), an MFM session, and recording-media films. Build 3 is either an AC-MFM session with a nanoparticle synthesis (chemistry collaboration) or synchrotron beamtime at a PEEM beamline; neither is exotic, both are calendar-bound rather than capital-bound. Build times: Build 0 is done; Build 1 is a few weeks inside a host lab; Build 2 is a few months of sample iterations; Build 3 is six to eighteen months including beamtime; Build 4 is a device programme.

The laboratories that already hold individual pieces, from the cited literature: Max-Born-Institut Berlin (1030 nm plasmonic switching), PSI/Swiss Light Source (single-particle PEEM), Radboud (ultrafast nanomagnetism, FELIX phonon route, and the EUV domain-wall imaging with Göttingen), Greifswald (FePt pulse switching), Politecnico di Milano (light-written anisotropy), QST Takasaki (CoFeB artificial ferrimagnets), Beihang and TU/e (cavity enhancement; theory). None of them has published the combination proposed here.

## 8. What a positive build would not settle

Bit pitch and heat-sink design at 1–10 ns between pulses; endurance at 10⁹+ cycles; integration with a read head or CMOS; wall-plug efficiency of the laser against HAMR's; whether the "1,000× faster" figure survives the move from pulse duration to device cycle time; and manufacture at wafer scale. A prototype that returns C1 or C2 answers the physics question the chain identified; it does not produce a memory. The MRS Bulletin review's warning stands until energy per bit and endurance are measured ([MRS Bulletin, 2026](https://link.springer.com/article/10.1557/s43577-026-01253-1)).

## 9. Artifacts of this session

- `aos_p0_desk.py` — Build 0 desk prototype, standalone, runs in under a minute; prints barrier table, attempt budget, ensemble curves, sample sizes, grain counts per footprint.
- This brief.
- Not yet done: repository artifacts (a constraint-assembly case for the grain-barrier fork and the prototype gates, a weld term for switching probability, a scope binding for texture) are proposed but not written; the report and brief are not yet posted for review.

## Sources

- [Weller, J. Vac. Sci. Technol. B 34, 060801 (2016)](https://pubs.aip.org/avs/jvb/article/34/6/060801/103138/Review-Article-FePt-heat-assisted-magnetic) — granular FePt numbers.
- [Weller & Moser, 1999](https://research.ibm.com/publications/thermal-effect-limits-in-ultrahigh-density-magnetic-recording) — 60 kT retention criterion.
- [Granitzka et al., 2017](https://escholarship.org/content/qt7559p8zx/qt7559p8zx_noSplash_cbdc13ecb7e7b7e936a59405f6096774.pdf) — XFEL granular FePt switching statistics.
- [John et al., Scientific Reports 2017](https://www.nature.com/articles/s41598-017-04167-w) — FePt nanoparticle medium, femtosecond pulses.
- [Sidiropoulos et al., Nano Letters 2025](https://pubmed.ncbi.nlm.nih.gov/40098562/) — plasmonic nanobar switching, 240 nm.
- [Parchenko et al., Adv. Photonics Res. 2025](https://ui.adsabs.harvard.edu/abs/2025AdPhR...600083P/abstract) — Au nanodiscs, 0.5 mJ/cm².
- [Nature Nanotechnology 2026](https://www.nature.com/articles/s41565-026-02281-3) — on-chip waveguide switching, 90% contrast, stochastic enlarged.
- [arXiv 2608.22969](https://arxiv.org/abs/2608.22969) — simulation, toggle plateau 0.859 over 2.4× fluence window.
- [arXiv 2510.27288](https://arxiv.org/abs/2510.27288) — 17 fJ per 100 nm bit preprint.
- [Savchenko et al., PRB 102, 205418 (2020)](https://arxiv.org/abs/2007.04011) — single-particle fs-pulse XPEEM, negative and photochemical damage.
- [Li et al., Scientific Reports 2016](https://www.nature.com/articles/srep22467) — AC-field-modulated MFM of individual 10 nm particles.
- [Chem. Mater. 2006](https://pubs.acs.org/doi/10.1021/cm0616634) — monodisperse L₁₀ FePt nanoparticles.
- [Soldatov et al., 2026](https://arxiv.org/abs/2610.23132) — high-fluence hardening of Co/Pt.
- [MRS Bulletin 2026](https://link.springer.com/article/10.1557/s43577-026-01253-1) — review, no device-level energy advantage shown.
