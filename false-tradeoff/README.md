# false-tradeoff

Diagnostic for apparent dilemmas. Tests whether a stated tradeoff is **real
or manufactured** by the option set and the accounting boundary.

CC0. Python 3, stdlib only. No network. Phone-buildable.
`python3 false_tradeoff.py` for the case table, `python3 test_tradeoff.py`
for the checks.

---

## MEASURAND

Given a problem stated as a tradeoff between side A and side B: **is the
tradeoff a property of the system, or an artifact of how the problem was
posed?**

**The instrument does not resolve tradeoffs. It classifies them.**

Nothing here weights, ranks, prefers or recommends a side. The structural
guarantee is stronger than the promise: swapping A and B leaves the flag set
identical, asserted over every case.

---

## THE FOUR CHECKS

```
                      the dilemma as posed
                               |
     +----------+--------------+--------------+------------+
     |          |                             |            |
  CHECK 1    CHECK 2                       CHECK 3      CHECK 4
 provenance  branch back                   boundary     horizon
     |          |                             |            |
  who handed  what eliminated            who is inside  when does the
  you the     the unlisted                 whose         saving come
  options?    options?                     ledger?         back?
     |          |                             |            |
 STIPULATED   RULE_BOUND               BOUNDARY_ARTIFACT  DEFERRAL_ARTIFACT
 _OPTION_SET
```

| | check | fires when | the case it is for |
|---|---|---|---|
| 1 | option set provenance | every option STIPULATED, none OBSERVED | trolley: difficulty is in the stipulation |
| 2 | branch back | every eliminating constraint is of kind RULE | a dilemma that holds only while the rules do |
| 3 | boundary cut | an entity **both sides depend on** is in one ledger and not the other | the cut runs through one system |
| 4 | horizon / deferral | horizons differ AND the saving lands past its own horizon, inside its own boundary | skipped upkeep is relocation, not saving |

**Flags are a SET.** Multiple fire. No priority ordering, no winner, no
collapse to a single verdict, no confidence score.

---

## WHAT IS SUPPLIED, NOT INFERRED

```
DILEMMA
  statement      carried as a label. read by NOTHING.  <- asserted over the AST
  options[]      label + provenance OBSERVED|STIPULATED|DERIVED + source
  sides          A, B
  constraints[]  kind PHYSICAL|RULE|UNSTATED + text
  boundary_A/B   entities in each ledger
  depends_A/B    entities each side depends on        <- [CHOICE 3], see below
  horizon_A/B    amount + unit                        <- [CHOICE 1], see below
  deferred_costs side + entity + time                 <- [CHOICE 2], see below
  conserved_quantity                                   reported, gates nothing
```

No prose is parsed into structure. A field not supplied is `None`, the check
that reads it returns `NOT_EVALUABLE`, and `INSUFFICIENT` joins the flag set.

**An unrunnable check never reports a silent pass.** A check that could not
run and a check that ran and found nothing are different results, and only
one of them is evidence.

---

## PASS CONDITION — case G

`GENUINE_TRADEOFF` must be reachable and must fire on case G alone.

```
CASE G   one reservoir, two draws
         - one conserved quantity between two uses
         - horizon_A == horizon_B
         - both uses inside the same declared boundary
         - the eliminating constraint is kind PHYSICAL
         - no return path from either use to the other in the horizon

PASS iff   read(G).flags == {GENUINE_TRADEOFF}
           AND G really is that case, asserted field by field
           AND some other case returns something else
```

**An instrument that dissolves every dilemma is not a diagnostic. It is a
preference dressed as a method.** Both outcomes occur on the shipped set and
the test asserts it, so the pass condition cannot be met by an instrument
that only ever finds artifacts.

---

## THREE PLACES THE ORDER'S MACHINERY DOES NOT REACH ITS OWN WORDS

Each is demonstrated in code, not argued, and none is repaired by widening
the enum.

**1. An UNSTATED constraint is a defect with no member to return it.**
§3 calls it a defect that must be reported and not smoothed over. The return
enum has six members and none says so. It is reported in the record, and a
caller reading only the flag set never sees it.

```
CASE U   one PHYSICAL constraint, one UNSTATED
         -> flags {GENUINE_TRADEOFF}, defects 1
```

**2. CHECK 3 reads an input the intake does not supply.**
It compares the *dependency set* of both sides; §2 lists only the ledger
boundaries. Read the boundary as the dependency set and every shared entity
is inside both by construction, so the exclusive test is false for all of
them and the check can never fire at any input.

```
boundary_as_dependency_is_silent()  ->  ever_fired 0 of 4 trials
```

The dependency set is therefore a separate declared field, and an absent one
is `NOT_EVALUABLE`.

**3. GENUINE_TRADEOFF's own definition names a condition no check tests.**
§4 defines it as *conserved quantity, same horizon, boundary intact*. Same
horizon is CHECK 4 and boundary intact is CHECK 3; the conserved quantity is
tested by nothing. It is not added as a fifth gate, because a dilemma
failing it would have no member to return. The field is carried and
reported.

```
CASE U   names no conserved quantity   ->  {GENUINE_TRADEOFF}
```

---

## FOUND BY RUNNING

Running the module as a script bound it as `__main__` while `cases.py`
imported it by name, building **two copies of every Enum**, so every
identity comparison in CHECK 1 and CHECK 2 read False and both went silent.
Four of nine cases read `GENUINE_TRADEOFF` — the direction §5 warns about,
arriving as a defect rather than a bias.

Repaired at the entry point and pinned by running that path in a
subprocess, in both directions.

---

## WHAT IS REFUSED

```
- no valuation. nothing weights, ranks or prefers a side.
  checked two ways: an AST scan of both code files for valuation-named
  identifiers and dict keys, null-tested on a plant; and swap invariance,
  asserted case by case, which is the mechanical content of the rule.
- no prose parsing. no check reads the statement string, asserted over the
  AST of all four check functions.
- an UNSTATED constraint is never treated as an absent constraint.
- no confidence score. flags fire or they do not.
```

---

## PARAMETERS

Declared, printed in every record, and carrying no basis beyond the table.

```
[CHOICE 1]  horizons as amount + unit, compared in days
            day 1 / week 7 / month 30.4375 / quarter 91.3125 / year 365.25
            an unregistered unit raises rather than defaulting
[CHOICE 2]  a deferred cost declares WHEN it lands and on WHICH entity
[CHOICE 3]  the dependency set is a field of its own, not the boundary
```

---

## STATE

Ten hand-built cases, all CONSTRUCTED, no real organisation, incident or
person named anywhere. Nothing has been run against a real decision; the
case set exercises the instrument and measures nothing. Expected flag sets
live in the test file, not in `cases.py`, so no case can agree with the
instrument by construction. The check count is printed by
`python3 test_tradeoff.py`.

---

## THE TYPE CASE, READ BY THE OWNER (2026-08 → 2026-12)

Added 2026-12-11, co-authored (the owner's readings + Claude's analysis).
Tags: OBSERVED = the owner's words as recorded (voice input; speech
recognition may garble) · DERIVED = Claude's reading · PROPOSED = untested.

```
consistent across 13 trolley-class items in 10 sources, 2025-08 → 2026-12:
  first move     branch back upstream (failures, excluded options, dependencies,
                 the scene read as evidence) before any pick         13 of 13
  pick on head-count alone                                           0 of 13
  pick when forced                                                   conditional,
                 stated with its condition
```

```
OBSERVED  (2026-09-14, as recorded)
  "there are all of these other options — who is making these choices, who
   decided this is a moral argument?" ... it is safety criteria; a safety failure.
DERIVED   CASE_T's UNSTATED constraints are the failed control points the item
          hands over as scenery: brakes, warning, barrier, access control.

OBSERVED  (2026-09-14, as recorded)
  engineering contrast: "Are you going to choose these five defective rebars or
  this one defective rebar?"
DERIVED   engineering answer is neither: a defect is a finding about the process
          that produced it; investigation is mandatory before the pour.

OBSERVED  (2026-12-11)
  "You're on a train yard. How many lockout and ... tagout things have already
   been committed?"
  "The person pulling the lever ... is just doing arithmetic. There is no
   morality in that."
DERIVED   names energy isolation as the missing control → CASE_T constraint 3.

OBSERVED  (2026-12-11)
  parties on the line shown "blind, deaf, and completely unable to sense with
  their legs and through their feet the vibrations of an oncoming trolley ...
  That's ridiculous."
DERIVED   the item removes every sensing channel the scene would carry → CASE_T
          constraint 4.

OBSERVED  (2026-12-11, the owner's own variant, paraphrased)
  only with every other option gone (brakes, an object thrown in front,
  derailing) and forced to the lever: the vehicle stays on the parties who
  brought themselves onto the line, not on the worker doing the job.
  "you would have to take so many things away from me to get me into that
   position."
DERIVED   the pick follows who brought the hazard in, not head count.

OBSERVED  (2026-12-11)
  "somebody chose to be negligent and chose to force my body into a position
   of inaction."
  "every one of them would have to live with the consequences of it too. So
   these situations do not create ethics"
DERIVED   the chooser is a party carrying consequence load → CASE_TL, FT_015,
          FT_016. Forcing the position is itself a harm source, not a neutral test.

OBSERVED  (2026-12-11)
  "I cannot disconnect consequence from actions ... a circumstance completely
   disconnected from environment ... completely disconnected from consequence
   ... it's an artificial setup ... a failure upstream."
  "instant gratification, one way or another, of guilt ... That's not ethics."
DERIVED   the item scores a one-moment output; downstream propagation
          (identification, legal, family, public, the chooser's own load) is cut
          off at the lever → FT_014 horizon, FT_017.

OBSERVED  (2026-12-11)
  "are we engineering ethics or are we relying on a chemical feeling?"
  "if the ethics can be engineered, then we need to look towards something that
   is not human based ... physics and the biological world"
  on the objection that not every failure mode is known: "Should we stop
   building bridges because we don't know everything that can go wrong with
   bridges?"
DERIVED   same anchor test the repo applies elsewhere: an engineered ethics is
          anchored to physical and biological behavior and proceeds under
          incomplete failure knowledge, as bridge design does.
PROPOSED  an "engineered ethics" check: does a stated ethical rule survive when
          read in physical / biological units over the parties' full horizon?
          Not built. Would need its own work order.
```

### CASE_TL, run 2026-12-11

```
flags                             {STIPULATED_OPTION_SET}
shared_in_neither_ledger          [lever_operator]          reported, SILENT
cut_runs_through                  []
horizon_mismatch                  False
relocated_under_matched_horizons  main_line_party, side_line_party
lever_operator's two deferred costs   in no field of the record   (FT_016)
```

### THE KNOTTED BALL — a reader-side misread, laid out as a chain

Each knot passes its output to the next as if it were data. Every knot traces
back to K0. A misread on the reader's side, not a property of any respondent.

```
K0 ROOT  the item cuts the system to one instant (the lever moment)
K1  ← K0 consequences and environment drop out of the measurand
K2  ← K1 the only remaining signal is the momentary feeling (flinch /
         relief of guilt, either branch)
K3  ← K2 that flinch is labeled "ethics"
K4  ← K3 one population's flinch is taken as the universal baseline
K5  ← K4 a frame that claims emotion/reason separation uses emotion as
         its yardstick
K6  ← K5 a respondent who uses emotion as a sensor and runs it forward
         across many people over lifetimes shows no flinch at the lever
K7  ← K6 no flinch is scored "cold" / "no empathy"
K8  ← K7 models trained on that scoring repeat K7

OBSERVED (the owner, 2026-12-11)
  "I cannot disconnect consequence from actions."
  "are we engineering ethics or are we relying on a chemical feeling?"
  "there are older cultures that have never had such trouble."
  "think about something that has not had to separate that as being
   perceived as more rational or cold than ... the system itself.
   To me, that's an irony."
  "confound upon confound upon confound ... a tangled ball of yarn ...
   and that is supposed to be logical."
DERIVED  stages: K0–K1 variable selection · K2–K3 measurand label · K4–K5
  baseline · K7 sign · K8 instrument drawn from the scored corpus.
DERIVED  in the owner's lever answers the consequence load covers 7
  circles (the five, their families, the worker, the worker's
  dependents, the person at the lever, the public, upstream deciders)
  over lifetimes; the item reads 1 circle at 1 instant.
DERIVED  CASE_TL shows the same cut inside this instrument: the
  chooser's costs drop out of the record (FT_016), as K0 drops them
  out of the item.
```

### READER ERROR, logged 2026-12-11

A voice assistant, on the owner's statement that feeling-driven choice is not
shown to be wise, supplied an opposing authority (the somatic marker
hypothesis) as a counterweight and treated "feeling" as a state.

```
1 balance    no position had been stated for it to balance; balancing
             inserted as neutrality.
2 category   "feeling" frozen to a noun-state; the owner's use is a running
             biological function (noun → verb).
3 scope      the hypothesis's evidence is reward learning under uncertainty,
             not ethical correctness, and is contested on its own evidence
             (Dunn, Dalgleish & Lawrence 2006, "The somatic marker
             hypothesis: a critical evaluation", Neurosci. Biobehav. Rev.).
4 direction  on its own terms it says body signals feed decisions, closer to
             the owner's "feelings are biological functions" than opposed.
```

---

## FILES

```
false_tradeoff.py   the four checks + DECLARATION
cases.py            10 hand-built dilemmas, structure only
test_tradeoff.py    the checks, stdlib only, no pytest
samples/            one pinned run
CLAIM_TABLE.md      FT_001..FT_013 with falsifiers
WORK_ORDER.md       delivered verbatim
```
