# All-Optical Switching Beyond the Continuous Film: Assessment and Deep-Research Update

*December 31, 2026*

## Executive summary

The October 2026 constraint chain tested three candidate limits in the UC San Diego beam-shaping study (Khalid et al., *Nature Communications*, 15 September 2026) and concluded that the thickness ceiling was perceptual, the per-grain stochastic switching limit was real but an engineerable ratio, and the inverse-Faraday-effect (IFE) amplifier route ran into a material fork and one unmeasured barrier. A deep sweep of the 2025–2026 literature, in English and in Japanese, Chinese, French, German, Korean and Russian, does not overturn any verdict. It sharpens them and supplies the numbers that the chain lacked.

The most consequential updates:

- The material fork can now be priced from published values, not just labelled. Co/Pt multilayers have an anisotropy constant of about 0.5–1.0 MJ/m³ ([Communications Physics, 2022](https://www.nature.com/articles/s42005-022-01119-3); [Gilbert-damping study, 2018](https://arxiv.org/pdf/1807.04977v1)), while granular FePt recording media have 4.5 MJ/m³, room-temperature anisotropy fields of 10–11 T, coercivities of about 5 T and 8–10 nm grains ([Weller, *J. Vac. Sci. Technol. B*, 2016](https://pubs.aip.org/avs/jvb/article/34/6/060801/103138/Review-Article-FePt-heat-assisted-magnetic)). At equal footprint, a few-repetition Co/Pt "grain" sits at a thermal barrier of roughly 10–25 kT, far below the 60 kT retention criterion ([Weller & Moser, 1999](https://research.ibm.com/publications/thermal-effect-limits-in-ultrahigh-density-magnetic-recording)), while a FePt grain sits at 300–700 kT. Stacking Co/Pt to recover stability re-creates the stripe-domain film of the N≥10 samples — the geometry that restores stability is the geometry that reopens the continuous-film constraint. At the 4 nm grain size targeted for 4 Tb/in², even FePt falls to roughly 35–55 kT, below the retention criterion, which is why exchange-coupled composite designs are being pursued ([Weller, 2016](https://pubs.aip.org/avs/jvb/article/34/6/060801/103138/Review-Article-FePt-heat-assisted-magnetic); [FePt/FeRh bilayer study, 2026](https://arxiv.org/html/2604.27370)).
- The stochastic switching limit has a new, experimentally verified control variable: domain texture. *Nature Materials* (3 March 2026) reports stochastic nucleation of nanotextured domains in Pt/Co/Pt governed by light helicity and the local magnetic environment, with subsequent pulses giving deterministic, homogeneous switching ([Nature Materials, 2026](https://pubmed.ncbi.nlm.nih.gov/41775901/)). Earlier X-ray free-electron-laser work on granular FePt found that the 10–20% of grains that refuse to switch have the same size and shape as those that do — the refusal traces to near-field coupling between neighbours, not to the grain population ([Granitzka et al., 2017](https://escholarship.org/content/qt7559p8zx/qt7559p8zx_noSplash_cbdc13ecb7e7b7e936a59405f6096774.pdf)). Both results say the "noise" term is optical and structural, hence engineerable — the ratio reading holds and gets stronger.
- The amplifier route moved from model to measurement. A 2025 *Nano Letters* paper from the Max Born Institute demonstrated single-pulse, subwavelength-localized all-optical switching in a GdTbCo film on plasmonic gold nanobars, with a minimum switched width of 240 nm imaged by magnetic force microscopy ([Nano Letters, 2025](https://pubmed.ncbi.nlm.nih.gov/40098562/); [FV Berlin press release](https://www.fv-berlin.de/infos-fuer/medien-und-oeffentlichkeit/news/ultraschnelles-plasmonenverstaerktes-schalten-der-magnetisierung-auf-der-nanoskala)). Nanodisc arrays on TbCo raised the optically generated magnetization by about an order of magnitude ([Parchenko et al., 2025](https://ui.adsabs.harvard.edu/abs/2025AdPhR...600083P/abstract)). A Beihang University group obtained a twofold fluence reduction from a photonic-crystal cavity ([Phys. Rev. Applied, 2025](https://journals.aps.org/prapplied/abstract/10.1103/nhjx-73gx)). The gaps to a recordable bit are now explicit: 240 nm is about thirty grain diameters, and the measured or modelled effective fields (0.3–1 T class) are still about tenfold short of FePt's 10–11 T.
- Device-level building blocks appeared. "On-chip all-optical switching of magnetization in integrated photonics" (*Nature Nanotechnology*, 14 September 2026 — one day before the UCSD paper) shows waveguide-delivered femtosecond switching of a sub-micrometer Co/Gd Hall cross with up to 90% contrast, deterministic toggle under pulse trains, and stochastic behaviour once the device is enlarged ([Nature Nanotechnology, 2026](https://www.nature.com/articles/s41565-026-02281-3)). Single-shot reversal was detected by tunnel magnetoresistance in a CoFeB/MgO magnetic tunnel junction ([arXiv, October 2025](https://arxiv.org/abs/2510.25102)). No energy per bit, latency or endurance figure accompanies any of these.
- The reference frame moved. The 2025 IEEE review by Strungaru and co-authors names the HAMR limitation as "backswitching" — switching probability falling as grains shrink under a limited write field — and argues that exchange-driven all-optical switching escapes it ([IEEE Trans. Magn., 2025](https://ieeexplore.ieee.org/document/10843725)). The December 2026 *MRS Bulletin* review of deterministic all-optical switching concludes that device-level energy advantage over spin-transfer and spin-orbit torque memories remains undemonstrated ([MRS Bulletin, 2026](https://link.springer.com/article/10.1557/s43577-026-01253-1)). Meanwhile HAMR is shipping: 3 TB/platter drives began shipping in January 2026, 4 TB/platter is ramping with the two largest cloud providers, and 5 TB/platter is scheduled for late 2027 ([Blocks & Files, 2026](https://www.blocksandfiles.com/disk/2026/07/30/seagate-hamring-customers-generating-more-and-more-/tb/5281058); [Data Center Disk, 2026](http://datacenterdisk.com/news/seagate-32tb-hamr-drives-2026)).
- The S2 recursion — the unmeasured energy barrier per bit at grain scale — now decomposes into four separately measurable quantities, and the equilibrium barrier itself is no longer the mystery. What remains unmeasured is dynamical: the effective field a single grain experiences during a structured-light pulse, the per-grain switching-probability distribution, the absorbed energy per bit, and antenna endurance.

The non-English sweep found the heaviest physics in Japanese labs (RIKEN antiferromagnetic domain writing by light-induced momentum, 2026; Kyoto oxide switching, 2023; Tohoku x-ray helicity reversal and MTJ reversal, both 2025), a Chinese cavity-enhancement experiment plus a 2024 *Acta Physica Sinica* review, a French ANR-funded doctoral project starting October 2026 that targets exactly the annular-beam-plus-plasmonics question the chain identified, a German plasmonic local-switching demonstration and altermagnet work, a Russian program on compensated-garnet optomagnonics, and no dedicated Korean-language literature, with Korean groups contributing through ferrimagnetic spintronics and optical spin-orbit torque instead.

---

## 1. What was reviewed and how

The review covers eight local artifacts in the Simulators repository: the *category-weld* terms `optical_switching_speed` and `deterministic_switching`; the *presented-binary* case `aos-thickness-ceiling`; the *constraint-assembly* cases `aos-vector-beam`, `granular-reptation` and `ife-amplifier-scaling`; the *uninstrumented* case `024aoswritelatency`; and the *scope-bound-shapes* script `aos_topology_scope.py`. The deep research ran from 15 September 2026 (the UCSD paper) through 31 December 2026, covering the primary literature, 2026 reviews, industry disclosures, and native-language sources in Japanese, Chinese, French, German, Korean and Russian.

Citation trails were checked on 31 December 2026 through the Semantic Scholar API. The UCSD paper has zero recorded citations. The Nature Nanotechnology on-chip paper has seven, including a 2026 multiphysics simulation follow-up ([arXiv 2608.22969](https://arxiv.org/abs/2608.22969)). The March 2026 Nature Materials nucleation paper has nine, including a 2026 *APL Materials* time-resolved magnetic force microscopy study and 2026 skyrmion-writing work ([Semantic Scholar citation record](https://api.semanticscholar.org/graph/v1/paper/DOI:10.1038/s41563-026-02515-8/citations)).

---

## 2. The chain as it stood: artifact-by-artifact assessment

### 2.1 `optical_switching_speed` weld — verdict holds

The weld split the "optical switching speed" claim into five components spanning a factor of ten, and the 1,000× speed-up remained prospective and unmeasured. Nothing in the new literature supplies a measured write latency. The on-chip demonstration reports contrast and device geometry but no speed number ([Nature Nanotechnology, 2026](https://www.nature.com/articles/s41565-026-02281-3)). The 2026 *MRS Bulletin* review explicitly asks that pulse duration be distinguished from reversal and stabilization times when metrics are reported ([MRS Bulletin, 2026](https://link.springer.com/article/10.1557/s43577-026-01253-1)). The popular claim still circulates in that form in English and in Japanese coverage ([ScienceDaily, 2026](https://www.sciencedaily.com/releases/2026/10/261025073046.htm); [XenoSpectrum, 2026](https://xenospectrum.com/shaped-light-magnetic-memory/)).

### 2.2 `aos-thickness-ceiling` presented-binary audit — verdict holds

The binary audit found that the documentation behind the "thickness ceiling" presentation covered 46% of the checks and that the constraint broke on first direct push. Nothing retrieved contradicts that. The constraint is a property of exchange-coupled continuous films; the granular recordable medium is outside its scope, consistent with the original Lambert line of work ([Lambert et al., arXiv 2014](https://arxiv.org/ftp/arxiv/papers/1403/1403.0784.pdf)).

### 2.3 `aos-vector-beam` constraint assembly — verdict holds, open item stays resolved by scope

The assembly moved the stripe-domain constraint into per-grain stochastic switching. The 2026 literature reinforces the scope reading: the *MRS Bulletin* review attributes domain patterns to beam geometry, pulse history, thermal diffusion and material pathway rather than to a single universal law ([MRS Bulletin, 2026](https://link.springer.com/article/10.1557/s43577-026-01253-1)), and the Nature Materials texture study shows the same film can display stochastic nucleation from one history and deterministic switching from another ([Nature Materials, 2026](https://pubmed.ncbi.nlm.nih.gov/41775901/)).

### 2.4 `deterministic_switching` weld — verdict holds and gains a third divergence axis

The weld recorded five components spanning a factor of two, with divergences on ensemble-versus-grain measurement, on pulses used as confidence, and on the constraint being a ratio rather than a threshold. All three stand. New evidence: the *MRS Bulletin* review concludes that switching is better described probabilistically than by a sharp threshold, and that pulse counts are not comparable across reported experiments ([MRS Bulletin, 2026](https://link.springer.com/article/10.1557/s43577-026-01253-1)); granular FePt showed 10–20% of grains unswitched under conditions well above the ensemble switching threshold ([Granitzka et al., 2017](https://escholarship.org/content/qt7559p8zx/qt7559p8zx_noSplash_cbdc13ecb7e7b7e936a59405f6096774.pdf)); the FePt accumulation experiments report saturation only after 15–120 pulses ([John et al., 2017](https://www.nature.com/articles/s41598-017-04167-w)). The new axis is texture: where a domain feature sits relative to the beam decides how the bias term acts.

### 2.5 `granular-reptation` assembly — verdict holds

Three rejected alternatives were grounded: single-pulse magnetic circular dichroism, single-pulse IFE on FePt, and pure thermal switching. The 2026 evidence keeps all three rejected. Magnetic circular dichroism alone cannot give single-shot writing because it acts only through a small absorption asymmetry (about ±2.5%, a 30–40 K electron-temperature difference), while only the IFE in that model can reach deterministic single-step writing ([John et al., 2017](https://www.nature.com/articles/s41598-017-04167-w); [Ellis et al., 2016](https://arxiv.org/pdf/1605.00835)).

### 2.6 `ife-amplifier-scaling` assembly — verdict holds; the soft term is now partly populated

The assembly relied on six components including one consumable (antenna durability) and one soft (unmeasured retention barrier), and flagged itself as relying on a soft term. Section 3 supplies the barrier numbers from published Ku and grain sizes, converting the soft term into an order-of-magnitude wall with a stated uncertainty. Antenna durability remains soft: no cyclic endurance measurement of a plasmonic all-optical antenna exists in the retrieved literature, and the only comparable body of data comes from HAMR near-field transducers ([Trinh et al., 2020](https://yslamac.es/wp-content/uploads/trinh2020.pdf)).

### 2.7 `024aoswritelatency` uninstrumented case — verdict holds

No new instrument measures the write latency excluded by modality, budget boundary and scalar demand. The uninstrumented status is unchanged.

### 2.8 `aos_topology_scope` — verdict holds

`compare()` returned UNDECLARED_OVERLAP between the 2026 continuous Pt/Co sample and granular FePt HAMR media. The new literature sharpens the point: the *Nature Nanotechnology* on-chip device is a Co/Gd Hall cross, i.e. a ferrimagnet far from the granular ferromagnet topology, and the *MRS Bulletin* review treats ferromagnetic multilayers, granular FePt and ferrimagnetic heterostructures as separate pathway classes ([MRS Bulletin, 2026](https://link.springer.com/article/10.1557/s43577-026-01253-1)).

---

## 3. Deep research findings

### 3.1 The frame: HAMR's quadrilemma, and a moving target

The clearest statement of why all-optical switching is even on the table comes from Strungaru and co-authors: heat-assisted recording is limited by "backswitching," which cuts switching probability more severely as grain size falls because the write field is limited; all-optical switching is exchange-driven, field-free, and removes the inductive head field from the problem ([IEEE Trans. Magn., 2025](https://ieeexplore.ieee.org/document/10843725)). The same review identifies the open engineering tasks as deterministic (rather than toggle) switching and materials design that guarantees a large enough effective field.

The moving target is industrial HAMR. Seagate's Mozaic 3+ (3 TB/platter, 10-platter 32 TB drives) began shipping in January 2026 ([Data Center Disk, 2026](http://datacenterdisk.com/news/seagate-32tb-hamr-drives-2026)); Mozaic 4+ (4 TB/platter) is ramping with the two largest cloud providers and is expected to carry half of HAMR exabytes by the end of calendar 2026; Mozaic 5+ (5 TB/platter) qualification shipments are scheduled for late 2027, and HAMR reached roughly 40% of Seagate's nearline exabyte run rate exiting fiscal 2026 ([Blocks & Files, 2026](https://www.blocksandfiles.com/disk/2026/07/30/seagate-hamring-customers-generating-more-and-more-/tb/5281058); [Seagate HAMR page](https://www.seagate.com/innovation/hamr/)).

The media numbers that HAMR works against are the same numbers any optical recording scheme inherits. Granular FePt averages 8–10 nm grain diameter with about 18% size distribution, Ku ≈ 4.5 MJ/m³ (about 25% below the 6.6 MJ/m³ single-crystal value), room-temperature anisotropy field 10–11 T, coercivity around 5 T, Curie temperature 750 K, and a 4 Tb/in² roadmap target that requires 4–5 nm grains; 1.4 Tb/in² has been demonstrated ([Weller, *J. Vac. Sci. Technol. B*, 2016](https://pubs.aip.org/avs/jvb/article/34/6/060801/103138/Review-Article-FePt-heat-assisted-magnetic)).

### 3.2 The barrier at grain scale: the S2 recursion priced

The thermal stability criterion for ten-year retention is \(K_uV/k_BT \gtrsim 60\) ([Weller & Moser, 1999](https://research.ibm.com/publications/thermal-effect-limits-in-ultrahigh-density-magnetic-recording)). Using published anisotropy constants and the cited grain sizes gives the following order-of-magnitude barriers (spherical or 8 nm-tall cylindrical grain, \(K_u = 4.5\) MJ/m³ for granular FePt and 0.52–1.0 MJ/m³ for Co/Pt):

- FePt, 8.4 nm grain, 8 nm tall: 300–500 kT; spherical: about 340 kT.
- FePt, 4 nm grain (the 4 Tb/in² target): 35–55 kT — below the retention criterion, which is why exchange-coupled composite media and FePt/FeRh bilayers appear in the literature ([Weller, 2016](https://pubs.aip.org/avs/jvb/article/34/6/060801/103138/Review-Article-FePt-heat-assisted-magnetic); [arXiv 2604.27370, 2026](https://arxiv.org/html/2604.27370)).
- Co/Pt, one Pt(0.7)/Co(0.6) bilayer confined to an 8.4 nm footprint: about 10–20 kT — superparamagnetic. Counting only the Co volume gives 4–8 kT.
- Co/Pt stacked ten times at the same footprint: 90–170 kT by volume, but the stack is exchange-coupled through 0.7 nm Pt spacers and behaves as one film. That is exactly the N≥10 regime in which Khalid et al. observe partial, stripe-domain switching rather than uniform reversal ([Khalid et al., 2026](https://www.nature.com/articles/s41467-026-77572-3)).

The fork is therefore closed for a single-layer granular ferromagnet: the low-anisotropy material only becomes thermally stable by stacking into a continuous-film geometry, and the high-anisotropy material requires about ten times the field. Two escapes have evidence. The first is exchange-coupled composites, which lengthen the stability-versus-field curve and underpin the 20+ Tb/in² predictions ([Weller, 2016](https://pubs.aip.org/avs/jvb/article/34/6/060801/103138/Review-Article-FePt-heat-assisted-magnetic)). The second is spin-valve architectures in which angular momentum, not an IFE field, reverses a ferromagnetic free layer — deterministic single-pulse switching was shown in ferromagnetic spin valves ([Nature Materials, 2023](https://www.nature.com/articles/s41563-023-01499-z)) and state-selective single-pulse writing by fluence or duration was shown in Gd-free ferrimagnetic spin valves ([Advanced Functional Materials, 2025](https://acrjournals.onlinelibrary.wiley.com/doi/full/10.1002/adfm.202505423)); the physics descends from non-local spin-angular-momentum transfer ([Nature Communications, 2020](https://link.springer.com/article/10.1038/s41467-020-17676-6)).

One caveat belongs in the record. The exchange-driven large-field argument of Strungaru et al. applies to the exchange-coupled switching mechanism of ferrimagnets, not to an IFE field acting on a single-sublattice ferromagnet. For FePt the effective-field constraint is the one measured or modelled at 0.3–1 T without amplification.

### 3.3 Stochastic nucleation: texture and near-field coupling as control variables

The 3 March 2026 *Nature Materials* paper studied Pt/Co/Pt films by magnetic force microscopy and found stochastic nucleation of complex nanotextured domains from an initially monodomain state, with nucleation governed by light helicity and by the local magnetic environment; subsequent pulses then produce deterministic, homogeneous switching; domain growth depends on texture complexity, in contrast with temperature-gradient-driven expansion ([Nature Materials, 2026](https://pubmed.ncbi.nlm.nih.gov/41775901/)). This is the first direct evidence that the helicity-biased term is a property of the domain texture — a structural variable that can in principle be engineered.

The XFEL small-angle scattering study adds the complementary fact for granular media. In a supported FePt film with 10 nm grains, 11 mJ/cm² switched roughly 80% of the magnetization and 20% did not; in a freestanding film with 13 nm particles, 8 mJ/cm² left about 10% unswitched. Switching and non-switching particles had identical scattering line shapes, excluding size or shape dependence; the inhomogeneity was attributed to near-field modification of the laser field by neighbouring particles, enhanced along the polarization direction and reduced perpendicular to it ([Granitzka et al., 2017](https://escholarship.org/content/qt7559p8zx/qt7559p8zx_noSplash_cbdc13ecb7e7b7e936a59405f6096774.pdf)).

In the reptation language the two results populate different terms: the texture sets the bias, the near-field coupling sets the grain-to-grain variance. Both are geometric and optical, hence designable. This is the strongest available support for the earlier "real but a ratio" verdict on the stochastic constraint.

### 3.4 Amplifiers: plasmonics, cavities, epsilon-near-zero, waveguides

The 2025 *Nano Letters* paper fabricated plasmonic gold nanobars on a GdTbCo film and observed helicity-independent, deterministic toggling localized at the nanobar edges after a single 1030 nm ultrashort pulse, with a minimum switched width of 240 nm, imaged by magnetic force microscopy; on- and off-resonant excitation of nanodiscs produced different switching patterns ([Nano Letters, 2025](https://pubmed.ncbi.nlm.nih.gov/40098562/)). GdTbCo is a rare-earth–transition-metal ferrimagnet, a class that switches single-pulse already; the result demonstrates localization, not amplification on a ferromagnetic FePt-class medium.

Parchenko and co-authors placed Au nanodiscs of 30–100 nm radius on a Tb24Co76 film with 50 nm gaps and 45–55% coverage, and measured an optically generated magnetization about an order of magnitude stronger than in the bare film, at 0.5 mJ/cm² and 1030 nm; they cite prior predictions of plasmonic effective fields on the order of one tesla without measuring the field ([Parchenko et al., 2025](https://ui.adsabs.harvard.edu/abs/2025AdPhR...600083P/abstract); [arXiv 2307.03326](https://arxiv.org/pdf/2307.03326)).

The modelled case remains the strongest: Au nanodisks of 65 nm radius on 6 nm Co/Pt give a modelled 30× intensity enhancement, a 90 nm hot spot, 69.4% single-pulse switching probability, and above 90% when electron temperature stays below 2000 K with a 3000 G out-of-plane field ([Cheng et al., 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10621044/)).

Three other amplifier routes appeared:

- Photonic-crystal cavity: a phase-matched cavity between photonic crystals and a multilayer ferrimagnetic film reduced the pump fluence by a factor of two and absorbed more than 87% of an 800 nm pump ([Phys. Rev. Applied, 2025](https://journals.aps.org/prapplied/abstract/10.1103/nhjx-73gx)).
- Epsilon-near-zero: in cobalt-doped yttrium iron garnet pumped at mid-infrared phonon resonances, domain switching was spectrally strongest at the epsilon-near-zero points rather than at the absorption maximum, with the mechanism predominantly thermal anisotropy quenching ([arXiv 2511.04819, 2025](https://arxiv.org/abs/2511.04819)).
- Waveguide delivery: the Eindhoven device guides femtosecond pulses along silicon nitride waveguides to a Co/Gd Hall cross; single-pulse switching occurs, deterministic toggle requires pulse trains, contrast reaches 90% at 500 nm width, and larger crosses become stochastic with spatially non-uniform absorption confirmed by finite-element simulation ([Nature Nanotechnology, 2026](https://www.nature.com/articles/s41565-026-02281-3)). The 2026 follow-up simulation for the same architecture reports that calibrated pulses toggle 0.859 of the film across a 2.4× fluence window, that absorbed optical power is blind to magnetization to first order, and that readout requires polarimetry because a −11.77° geometric pedestal hides the 8.24° rotation ([arXiv 2608.22969](https://arxiv.org/abs/2608.22969)).

The arithmetic of the amplifier branch after this evidence: 240 nm is about thirty times an 8–10 nm grain; 30× intensity enhancement applied to the 0.3 T IFE field gives about 9–10 T, exactly the FePt anisotropy field, at which point the damage and durability questions become limiting. No experiment has yet combined sub-100 nm localization with FePt-class media; this remains the load-bearing gap.

### 3.5 Pulse engineering: dual-pulse, preheating, wavelength

The December 2026 *MRS Bulletin* review tabulates the state of pulse engineering ([MRS Bulletin, 2026](https://link.springer.com/article/10.1557/s43577-026-01253-1)):

- A 90 fs linearly polarized pulse followed by a 0.5–3 ps circularly polarized pulse gave complete reversal in four pulse pairs in Pt/Co/Pt, versus tens of single pulses.
- In a later configuration, one pulse pair produced more than 80% helicity-selected reversal over a 15-μm-diameter area when the circularly polarized pulse arrived at about 5 ps; efficiency fell rapidly outside that window and the helicity-dependent contribution was inferred to act within 200 fs.
- Sufficient linear-polarization preheating cut the minimum circularly polarized switching fluence to 1.77 mJ/cm², about 80% below threshold, provided the magnetization had fallen to about 60% of saturation when the second pulse arrived.
- In Co/Pt the switching efficiency rises by about 8.6-fold between 0.5 and 1.1 μm and approaches 100% above 1.2 μm, but accumulated over multiple pulses; in granular FePt magnetic circular dichroism rises from about 2% to 5–6% over 800–1500 nm while switching efficiency drops, because isolated grains cannot amplify a small bias by domain-wall motion.
- Chromium doping enhanced and manganese doping suppressed switching in FePt even though both raised magnetic circular dichroism.

New 2026 pulse-shaping results continue the trend: in a Tb/Co synthetic ferrimagnet, two linearly polarized 500 fs pulses with adjustable 0–150 ps delay convert a switched ring into a homogeneously reversed spot, interpreted as thermally driven precessional switching with anisotropy quenched as \(K_u(M)/K_u(0) = [M(t)/M(0)]^3\) ([arXiv 2607.00648](https://arxiv.org/pdf/2607.00648)); a GdFe double-pulse study was published as an Editors' Suggestion ([Phys. Rev. B, 2025](https://journals.aps.org/prb/abstract/10.1103/h8j7-4f2z)).

Pulse engineering thus buys bias and efficiency in thin films; it has not been shown to give per-grain determinism in a granular medium, and the wavelength evidence states explicitly that isolated grains lose the domain-wall amplifier.

### 3.6 Beyond the ferromagnet: new switching operators

- Antiferromagnetic domains via photon momentum: in ferrotoroidic LiNiPO4, reversing the propagation direction of light switches time-reversed antiferromagnetic domains, non-volatile, deterministic and repeatable, with arbitrary polarization, through an inverse optical magnetoelectric coupling between photon linear momentum and the magnetic toroidal moment (RIKEN Center for Emergent Matter Science with Tokyo, Dresden and Augsburg; published 15 May 2026) ([Nature Materials, 2026](https://link.springer.com/article/10.1038/s41563-026-02608-4)).
- Antiferromagnet switching by plasmonic heating ([arXiv 2604.22148](https://arxiv.org/pdf/2604.22148)) and optically driven thermal switching of NiO and CoO domains ([arXiv 2604.05806](https://arxiv.org/html/2604.05806)).
- Coherent surface spin response in the altermagnet RuO2 lasting about 200 fs under circularly polarized pulses (Greifswald group) ([arXiv 2603.29641](https://arxiv.org/abs/2603.29641)).
- Two-dimensional van der Waals ferromagnet Fe3GeTe2: 540 nm photo-doping modifies magnetocrystalline anisotropy, giving helicity-dependent suppression of remanence with multiple levels, at 30 K (National Tsing Hua University, Taiwan) ([Nature Communications, 2026](https://www.nature.com/articles/s41467-026-77178-9)).
- Resonant x-ray switching: single femtosecond hard x-ray pulses of circular polarization deterministically reverse a Pt/Co/Pt multilayer, resonantly at the Pt L3 edge, attributed to x-ray magnetic circular dichroism of Pt ([arXiv 2511.03965, 2025](https://arxiv.org/abs/2511.03965)).
- Spin-transfer inverse Faraday effect: IFE-generated spin polarization in an Au layer drives magnons in an adjacent yttrium iron garnet ([arXiv 2610.41061, 2026](https://arxiv.org/abs/2610.41061)).
- Structured-light writing in adjacent systems: real-space Chern textures written in topological insulator films ([arXiv 2612.30524, 21 December 2026](https://arxiv.org/pdf/2612.30524)) and Dzyaloshinskii–Moriya Néel-type skyrmion writing ([arXiv 2611.20878, 2026](https://arxiv.org/abs/2611.20878)).

Each of these changes which quantity is being conserved: helicity gives way to linear momentum, to photon energy at a core resonance, to spin current, or to anisotropy modulation. The invariance class of the earlier chain — the retention-versus-field trade at grain scale — is untouched by any of them so far, but the LiNiPO4 result in particular removes helicity from the switching operator entirely.

### 3.7 Integration and readout

Two device organizational forms now exist in demonstration: integrated photonics with electrical readout (waveguide-fed Hall cross) ([Nature Nanotechnology, 2026](https://www.nature.com/articles/s41565-026-02281-3); [arXiv 2608.22969](https://arxiv.org/abs/2608.22969)), and laser writing into a magnetic tunnel junction read by tunnel magnetoresistance (CoFeB/MgO, single-shot parallel-to-antiparallel reversal for Ru cap thickness ≥ 2 nm, mechanism unresolved) ([arXiv 2510.25102, 2025](https://arxiv.org/abs/2510.25102)). Ferrimagnetic tunnel junctions are being developed for high-speed memories ([Progress in Natural Science: Materials International, 2026](https://doi.org/10.1016/j.pnsc.2026.08.004)). Neither form reports absorbed energy per bit, endurance, or write latency, which is exactly the list the *MRS Bulletin* review says the field must supply to demonstrate an advantage over spin-transfer and spin-orbit torque memories ([MRS Bulletin, 2026](https://link.springer.com/article/10.1557/s43577-026-01253-1)).

---

## 4. Non-English research landscape

### 4.1 Japanese

- RIKEN CEMS antiferromagnetic domain writing in LiNiPO4 by reversing light propagation direction — the most conceptually distinct result found, and Japanese-led ([Nature Materials, 2026](https://link.springer.com/article/10.1038/s41563-026-02608-4)).
- Kyoto University Institute for Chemical Research with University of Hyogo and JASRI: all-optical switching in a 30 nm NiCo2O4 film, the first in a rare-earth-free oxide, using 200 fs, 1030 nm pulses, 1,000 or more pulses and 380 K, producing a ring-shaped switched region ([Kyoto University ICR release, 2023](https://www.kuicr.kyoto-u.ac.jp/sites/topics/230123-2/)).
- Tohoku-led x-ray helicity reversal of Pt/Co/Pt via Pt L3 XMCD ([arXiv 2511.03965, 2025](https://arxiv.org/abs/2511.03965)) and Tohoku-led single-shot CoFeB/MgO tunnel junction reversal read by TMR ([arXiv 2510.25102, 2025](https://arxiv.org/abs/2510.25102)).
- NIMS (Takahashi group) is the source of the granular FePt accumulation studies already in the reference set ([Takahashi et al., arXiv 2016](https://arxiv.org/pdf/1604.03488); [NIMS microstructure work](https://www.nims.go.jp/mmu/att/B7.pdf)).
- Japanese-language coverage of the UCSD study is popular-science level and repeats the 1,000× framing ([XenoSpectrum, 2026](https://xenospectrum.com/shaped-light-magnetic-memory/)).

The Japanese contribution is experiment-heavy and tied to large facilities (SACLA, JASRI, synchrotron); its distinctive physics is x-ray and photon-momentum switching rather than optical amplifier engineering.

### 4.2 Chinese

- 成昭华 (Cheng Zhaohua, Institute of Physics, Chinese Academy of Sciences, State Key Laboratory of Magnetism, with Songshan Lake Materials Laboratory) reviewed ultrafast spin dynamics from femtosecond to attosecond magnetism in *Acta Physica Sinica* (物理学报), covering ultrafast demagnetization, all-optical switching, ultrafast spin currents, terahertz emission and attosecond magnetism; the stated open problems are the mechanism of ultrafast demagnetization, the relation between magnetic damping and demagnetization time, and anisotropic ultrafast demagnetization ([物理学报, 2024](https://wulixb.iphy.ac.cn/article/doi/10.7498/aps.73.20240646)).
- Beihang University (State Key Laboratory of Spintronics; Jiang, Zhang, Li, Xu, Lin, Zhan, Zhao): photonic-crystal-enhanced all-optical switching with twofold fluence reduction and more than 87% pump absorption at 800 nm ([Phys. Rev. Applied, 2025](https://journals.aps.org/prapplied/abstract/10.1103/nhjx-73gx)).
- An earlier Chinese-language review covers thermally induced all-optical reversal ([材料导报, 2019](http://www.mater-rep.com/CN/abstract/abstract1877.shtml)).

The Chinese-language review literature tracks the same mechanistic open questions as the English literature; the original experimental contribution found is the cavity-enhancement route.

### 4.3 French

- Institut Jean Lamour, Université de Lorraine / CNRS is the Mangin group; S. Mangin is a co-author of the UCSD paper and the lineage runs back to the Science 2014 demonstration of all-optical control in ferromagnetic thin films and nanostructures ([Lambert et al., 2014](https://arxiv.org/ftp/arxiv/papers/1403/1403.0784.pdf)).
- An ANR-titled doctoral project starting 15 October 2026 (Clement Henri; director Stéphane Mangin; Université de Lorraine in cotutelle with the University of the Basque Country; with CIC nanoGUNE) is titled "Manipulation optique de domaines magnétiques par faisceaux laser annulaires et nanophotonique plasmonique." Its abstract states the aim to study the relation between all-optical switching, domain-wall motion and the optical-tweezer effect from annular beams, then to explore how plasmonic nanophotonics amplifies optical fields and thermal gradients locally ([theses.fr project record](https://www.theses.fr/s443399)).
- Past French theses in the lineage include single laser pulse switching in RE-based multilayers without Gd (Yi Peng, 2023, directors Hehn and Mangin) ([theses.fr](https://www.theses.fr/2023LORR0297); [HAL](https://theses.hal.science/tel-04540597v1/dc)), a study of the behaviour and mechanism of all-optical switching (Tianxun Huang, 2023) ([HAL](https://hal.univ-lorraine.fr/tel-04205005/file/DDOC_T_2023_0054_HUANG.pdf)), and domain-wall propagation combining current and all-optical switching (2019) ([theses.fr](https://theses.fr/2019SACLS096)).

The French program is the closest live effort to the next question the chain identified: annular structured beams crossed with plasmonic local amplification, on domain-wall physics.

### 4.4 German

- Max Born Institute, Berlin: plasmonic gold nanobars on GdTbCo with single-pulse, 240 nm-localized, deterministic helicity-independent switching, imaged by magnetic force microscopy ([Nano Letters, 2025](https://pubmed.ncbi.nlm.nih.gov/40098562/); [FV Berlin press release](https://www.fv-berlin.de/infos-fuer/medien-und-oeffentlichkeit/news/ultraschnelles-plasmonenverstaerktes-schalten-der-magnetisierung-auf-der-nanoskala)).
- Greifswald (Münzenberg group): analysis of the inverse Faraday effect's role in helicity-dependent switching ([arXiv 2401.18010](https://arxiv.org/html/2401.18010); [J. Appl. Phys. 2025](https://d-nb.info/1380562244/34)) and 2026 altermagnet coherent control in RuO2 ([arXiv 2603.29641](https://arxiv.org/abs/2603.29641)).

### 4.5 Korean

No dedicated Korean-language literature on all-optical switching was found through open web indexes; Korean-language queries returned the English and international papers. Korean groups contribute in adjacent, internationally published work: a *Nature Materials* review of ferrimagnetic spintronics by Se Kwon Kim and Kyung-Jin Lee (KAIST/Korea University) with collaborators ([Nature Materials, 2022](https://pubmed.ncbi.nlm.nih.gov/34949868/)), and optical spin-orbit torque in heavy-metal/ferromagnet heterostructures by Choi et al. (SKKU, IBS, KIST, Korea University, POSTECH) ([Nature Communications, 2020](https://pubmed.ncbi.nlm.nih.gov/32198358/)).

### 4.6 Russian

- Russian Science Foundation project 23-62-10024, led by V. I. Belotelov at Lomonosov Moscow State University (2023–), on optomagnonics of compensated ferrite-garnet films and nanostructures, with MSU and Vernadsky Crimean Federal University; the abstract names switching between equilibrium magnetization states with femtosecond laser pulses as relevant to recording technologies ([RSCF project record](https://www.rscf.ru/project/23-62-10024/)).
- Gribova, Ignatyeva, Gusev, Zvezdin and Belotelov modelled IFE-driven switching in near-compensated rare-earth iron garnets and found a threshold governed by the position on the phase diagram and the pulse helicity, describing a non-thermal, non-absorptive pathway for optomagnonic logic and memory (6 February 2026) ([arXiv 2602.06844](https://arxiv.org/abs/2602.06844)).
- The older Russian-language review "Сверхбыстрый оптомагнетизм" appeared in *Uspekhi Fizicheskikh Nauk* in 2015 ([UFN](https://ufn.ru/ru/articles/2015/10/j/)), and Belotelov's group also contributed the chirped photonic-crystal layer-selective switching proposal ([Scientific Reports, 2021](https://www.nature.com/articles/s41598-021-81887-0)) and co-authorship of the 2025 epsilon-near-zero work ([arXiv 2511.04819](https://arxiv.org/abs/2511.04819)).

### 4.7 What non-English sources add

The French record exposes a funded doctoral position on exactly the structured-beam and plasmonic question that the English literature has only touched through conference-level work. The Japanese releases give institutional detail and negative results (accumulation required, 380 K needed in the oxide case) that English abstracts compress. The Russian program makes explicit a design doctrine that English papers leave implicit: compensated garnets chosen for the position of their compensation point, aiming at non-absorbing switching. The Chinese review states the mechanistic open questions of the field in its own words. The coverage limits: Chinese full-text databases (CNKI, Wanfang) and Japanese J-STAGE full texts were not reachable through the open web index, so counts of non-English papers are lower bounds.

---

## 5. Updated constraint map

The recursion now has a settled middle layer and two open outer layers.

- Optical delivery: no longer a constraint. Structured light and plasmonics localize single-pulse switching to 240 nm in a ferrimagnet ([Nano Letters, 2025](https://pubmed.ncbi.nlm.nih.gov/40098562/)); the gap to an 8–10 nm grain is a factor of about thirty, obtainable in principle from tighter plasmonic or near-field confinement.
- Topology: resolved by scope. Continuous exchange-coupled films have the stripe-domain law; granular media do not inherit it ([Khalid et al., 2026](https://www.nature.com/articles/s41467-026-77572-3); [Lambert et al., 2014](https://arxiv.org/ftp/arxiv/papers/1403/1403.0784.pdf)).
- Stochastic per-grain switching: real, but a ratio with two now-identified designable terms — texture (bias) and near-field inter-particle coupling (variance) ([Nature Materials, 2026](https://pubmed.ncbi.nlm.nih.gov/41775901/); [Granitzka et al., 2017](https://escholarship.org/content/qt7559p8zx/qt7559p8zx_noSplash_cbdc13ecb7e7b7e936a59405f6096774.pdf)).
- Material fork: a wall. Co/Pt gives the 0.3–1 T field and loses stability at grain scale; FePt keeps stability and demands 10–11 T; the volume needed to restore Co/Pt stability is the volume that reconstitutes the continuous-film problem.
- Device layer: now visible and unmeasured. On-chip delivery and MTJ readout exist; energy per bit, latency, endurance and readout fidelity do not ([MRS Bulletin, 2026](https://link.springer.com/article/10.1557/s43577-026-01253-1); [arXiv 2608.22969](https://arxiv.org/abs/2608.22969)).

In the negative-space form: the question "does all-optical switching scale to the grain?" now decomposes into four separately falsifiable measurements — field seen by one grain, per-grain probability distribution, absorbed energy per bit, and antenna endurance. None of the four has been reported at grain scale for a single structured-light pulse, and each is an instrument problem rather than a physics conjecture.

---

## 6. How to further this: proposed measurements and modeling

1. Grain-resolved switching statistics under structured or plasmonic pulses. Candidate instruments: X-ray photoemission electron microscopy with magnetic contrast (element-specific, 20–50 nm), XFEL small-angle scattering (already demonstrated on granular FePt), time-resolved magnetic force microscopy (2026 capability), and scanning near-field magneto-optical probes. Deliverable: the switching-probability curve for a single pulse against fluence for an 8–10 nm granular medium, with the spatial map of the optical field calibrated.
2. The effective field at the grain. Either measure the plasmonic or IFE field directly (polarization-sensitive pump-probe local field sensing) or infer it from switching statistics against a known applied field.
3. Absorbed energy per bit, calibrated. Report absorption, spot profile, switched volume and total incident energy, so the denominator is comparable with HAMR and spin-torque memories, as the *MRS Bulletin* review requests ([MRS Bulletin, 2026](https://link.springer.com/article/10.1557/s43577-026-01253-1)).
4. Antenna endurance. Cycling of plasmonic nanostructures at recording fluence, following the HAMR near-field-transducer precedent ([Trinh et al., 2020](https://yslamac.es/wp-content/uploads/trinh2020.pdf)).
5. Theory question open to modelling: whether non-local spin-angular-momentum transfer into a high-anisotropy grain bypasses the 10 T constraint that an IFE field cannot. This is an atomistic spin-dynamics question with an existing literature base ([Nature Materials, 2023](https://www.nature.com/articles/s41563-023-01499-z); [Advanced Functional Materials, 2025](https://acrjournals.onlinelibrary.wiley.com/doi/full/10.1002/adfm.202505423)).
6. Repository instruments that would carry the new results: a weld term for "switching probability" (with the grain-versus-ensemble divergence and the probability-distribution component); a constraint-assembly case for the grain-barrier fork using the KuV numbers above and the stacking loop; and a scope binding for "texture" as a bias operator.

---

## 7. Limitations of this review

All numbers are literature-derived; the barrier values are order-of-magnitude estimates from published anisotropy constants and stated grain geometries, without size-distribution corrections or transient reduction of anisotropy during heating. Several publisher pages returned only abstracts, so numbers from those works rest on the abstracts and on the 2026 *MRS Bulletin* review's summaries. Citation counts are from Semantic Scholar on 31 December 2026 and may lag. Non-English coverage is limited to what the open web index reaches; Chinese and Japanese full-text databases were not searched. No claim in this report should be read as a measurement that was not made in the cited source.
