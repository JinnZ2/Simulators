# field/ — voice log for OBSERVED field rows

CC0. Co-authored (owner + Claude, recorder). Status: **PROPOSED form, not yet checked by the owner.**
Drafted 2026-12-16 because the ledger holds 0 OBSERVED rows (README "State"; `AB_SYNTHETIC_ONLY`).
`tools/check_ledger.py` does not read this folder. A row here enters no component until the owner checks it
and a later order wires it in.

## Shape

```text
owner speaks on site (voice, hands busy, home days)
   |  raw words, as the app transcribed them; fillers removed, nothing else changed
   v
recorder fills the row ----> fields it cannot fill from her words = VOID (never dropped, never guessed)
   |  asks ONE open question only when channel or conditions are VOID; never a menu
   v
field/rows/FR_NNN.md   reading (hers, verbatim)  ||  TRANSLATION (recorder's, DERIVED, replaces nothing)
   |
   v
maps_to: ledger component / pool / branch it could test  -->  owner checks  -->  status candidate -> checked
```

## What she says (one breath; any order; skip any part)

```text
1  where          a private place tag she chooses ("maple 2", "kale patch", "north pines")
2  how I read it  eyes / hand in soil (texture, feel, smell, sound, vibration) / body signal / ears / nose
3  conditions     temperature, frost, snow, wet or dry, how the season is running
4  the reading    what is there, in her words
5  the edge       where it changes, or the spot it differs from (distance, other patch)
6  her word on cause, if any, with its strength ("probably")
```

Nothing here is a question she must answer. Parts 1-3 make the row usable: a reading without its channel and
conditions cannot be calibrated. If one of them is missing, the recorder asks one open question for that part,
then stops.

## Row fields (every field present; unfilled = VOID)

```text
row_id            FR_NNN
recorded_by       recorder + surface; "co-authored; the reading is the owner's"
source            voice | text; transcript as captured; what was removed (fillers only)
when              timestamp of the recording (from the app, not asked)
place_tag         her tag. Real place: WITHHELD from public files, held by the owner
channel           the sense(s) she used, in her words
conditions        her words; outside records (NWS station) only as a separate DERIVED line
observer_regime   PASSIVE (looked) | PERTURBATION (hand in soil, dug, cut) | REACTIVITY (animals answered her)
                  recorder fills from her words; L5 components carry the meaning
reading           list of her quotes
contrast          comparison spot or edge, her words | VOID
her_cause_word    verbatim, with its strength | VOID
translation       recorder's DERIVED reading, labelled, beside the quotes
maps_to           list of {target, kind: state | threshold | boundary flux | presence | space}
scope             what it is / what it is not (one site, one observer, one time unless stated)
next_reading      the calibration step it suggests | VOID
provenance        OBSERVED (owner, channel stated)
status            candidate (owner has not checked) | checked (owner said the row is right) | withdrawn
```

## Column map: what a reading can fill

Targets are ids already in this ledger. "no column" = the ledger has nothing to receive it yet; the row keeps it
and the gap is recorded, not forced into the nearest column.

```text
she reads                              ledger target                                  kind
soil wet / dry / frozen (hand)         W pool, L0_WATER_BUDGET; W_dry in               state; threshold
                                       L4_FIRE_FUEL_MOISTURE
snow, rain, frost since last reading   precipitation boundary of L0_WATER_BUDGET       boundary flux
needle / leaf litter depth, type       Lt (tree litter), Lg (fast litter);             state; threshold
                                       fuel_th in L4_FIRE_FUEL_MOISTURE
grass / clover / forb green, extent    G pool, L2_GRASS_GROWTH; L3_LIGHT_CEILING       state
maple / pine condition                 T pool, L2_TREE_GROWTH                          state
mushrooms, mycelium, network edge      F pool, L2_FUNGAL_POOL; L3_TREE_FUNGUS_EXCHANGE presence
a green or growth EDGE at a distance   AB_WELL_MIXED ("no space")                      space: a direct test
animals, tracks, worms, insects        BR_FAUNA; animal_in / animal_out VOID terms in  presence; boundary flux
                                       L0_BOUNDARY_AUDIT
nut / seed crop across trees           BR_ISING_MASTING                                presence
char, burn scar                        L4_FIRE_* components                            presence
hand on soil disturbs it               L5_OBS_PERTURBATION                             observer regime
animals respond to her                 L5_OBS_REACTIVITY                               observer regime
soil depth, texture, smell, sound      no column (L0_STOICHIOMETRY placeholder is      kept in row; gap
                                       C:N:P, not texture)
body signal read as weather            no column (an instrument, L5)                   kept in row; gap
```

Units: the model's pools are arbitrary units, hand-set (`AB_HAND_SET_PARAMS`). A field row is not converted
into those units. It enters as a direction, a presence, an edge, or a threshold crossed; any number she gives
stays in her units.

## Rules

```text
her words first      quotes verbatim; the recorder's reading sits beside them, labelled TRANSLATION
no menus             one open question at a time, only for a VOID channel or VOID conditions
no moral reading     her words are read in their technical / field sense; a word that could read otherwise is asked
place withheld       public files carry the tag only
void, never dropped  a part she did not say is VOID
scope both sides     what the row is, and what it is not, on one scale
first row changes    once a row is checked, AB_SYNTHETIC_ONLY's statement no longer holds; that edit is its own order
```
